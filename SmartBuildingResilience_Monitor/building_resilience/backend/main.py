import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from backend.config import TICK_SECONDS
from backend.database.store import EventStore
from backend.services.simulation import DemoDataSource
from backend.hardware.interface import HardwareDataSource
from backend.hardware.serial_manager import SerialManager
from backend.schemas.telemetry import ScenarioRequest, SpeedRequest, ModeRequest, HardwareConfig

ROOT = Path(__file__).resolve().parents[1]
store = EventStore()
demo = DemoDataSource(event_store=store)
hardware = HardwareDataSource()
serial_manager = SerialManager(hardware)
mode = 'DEMO'

async def ticker():
    while True:
        if mode == 'DEMO' and demo.running:
            demo.tick(TICK_SECONDS)
        await asyncio.sleep(TICK_SECONDS)

@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(ticker())
    yield
    task.cancel()
    serial_manager.disconnect()

app = FastAPI(title='Smart Building Resilience & Microgrid Monitor', version='1.0.0', lifespan=lifespan)
app.mount('/static', StaticFiles(directory=ROOT/'frontend'), name='static')

@app.get('/')
def index(): return FileResponse(ROOT/'frontend'/'index.html')

@app.get('/api/health')
def health(): return {'status':'ok','mode':mode,'database':'sqlite','hardware_connected':hardware.connected}

@app.get('/api/telemetry')
def telemetry():
    if mode == 'HARDWARE': return hardware.snapshot()
    return demo.snapshot()

@app.get('/api/status')
def status():
    t = telemetry()
    return {'mode':mode,'system_status':t.get('system_status'),'source_status':t.get('source_status'),
            'simulation_running':demo.running if mode=='DEMO' else False,'scenario':demo.scenario if mode=='DEMO' else 'hardware',
            'communication_status':t.get('communication_status'),'transfer_state':t.get('transfer_state')}

@app.post('/api/mode')
def set_mode(req: ModeRequest):
    global mode
    if req.mode == 'HARDWARE':
        demo.pause(); mode = 'HARDWARE'
        return {'mode':mode,'status':'HARDWARE DISCONNECTED' if not hardware.connected else 'CONNECTED'}
    serial_manager.disconnect(); mode = 'DEMO'; demo.resume()
    store.add('MODE_CHANGED','INFO','Operating mode changed to DEMO.')
    return {'mode':mode,'status':'SIMULATED DATA'}

def require_demo():
    if mode != 'DEMO': raise HTTPException(409, 'Simulation controls are disabled in Hardware Mode.')

@app.post('/api/simulation/start')
def start(): require_demo(); demo.start(); return {'ok':True,'running':True}
@app.post('/api/simulation/pause')
def pause(): require_demo(); demo.pause(); return {'ok':True,'running':False}
@app.post('/api/simulation/resume')
def resume(): require_demo(); demo.resume(); return {'ok':True,'running':True}
@app.post('/api/simulation/reset')
def reset(): require_demo(); demo.reset(); return {'ok':True,'telemetry':demo.snapshot()}
@app.post('/api/simulation/scenario')
def scenario(req: ScenarioRequest):
    require_demo()
    if req.scenario == 'earthquake': demo.trigger_earthquake(req.intensity)
    elif req.scenario == 'main_failure': demo.trigger_main_failure()
    else: demo.set_scenario(req.scenario, req.intensity)
    return {'ok':True,'scenario':demo.scenario}
@app.post('/api/simulation/speed')
def speed(req: SpeedRequest): require_demo(); demo.speed=req.speed; return {'ok':True,'speed':demo.speed}
@app.post('/api/power/restore-main')
def restore_main(): require_demo(); demo.restore_main(); return {'ok':True,'manual_reset_required':True}
@app.post('/api/power/manual-reset')
def manual_reset():
    require_demo()
    try: changed=demo.reset_power()
    except ValueError as exc: raise HTTPException(409,str(exc))
    if not changed: raise HTTPException(409,'No pending power transfer reset is required.')
    return {'ok':True,'transfer_state':demo.power.transfer_state}
@app.post('/api/communication/restore')
def restore_communication(): require_demo(); demo.restore_communication(); return {'ok':True}
@app.post('/api/hardware/connect')
def hardware_connect(req: HardwareConfig):
    global mode
    mode='HARDWARE'; demo.pause()
    try: serial_manager.connect(req.port, req.baud_rate)
    except Exception as exc: hardware.connected=False; raise HTTPException(400,str(exc))
    return {'ok':True,'mode':mode,'status':'CONNECTED'}
@app.post('/api/hardware/disconnect')
def hardware_disconnect(): serial_manager.disconnect(); return {'ok':True,'status':'HARDWARE DISCONNECTED'}
@app.get('/api/events')
def events(limit: int=Query(200,ge=1,le=1000), severity: str|None=None, event_type: str|None=None):
    return {'events':store.list(limit, severity, event_type)}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run('backend.main:app', host='127.0.0.1', port=8000, reload=False)
