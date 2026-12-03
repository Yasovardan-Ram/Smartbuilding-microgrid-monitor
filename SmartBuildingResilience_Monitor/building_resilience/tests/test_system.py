import tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend.database.store import EventStore
from backend.services.power_manager import PowerManager
from backend.services.rule_engine import RuleEngine
from backend.services.simulation import DemoDataSource
from backend.hardware.interface import HardwareDataSource
from backend.hardware.protocol import HardwareTelemetry

@pytest.fixture
def store(tmp_path): return EventStore(tmp_path/'events.sqlite3')

def test_normal_power_operation():
    pm=PowerManager(detection_delay=3)
    assert pm.update(1,True,80) is None
    assert pm.active_source=='MAIN SUPPLY'
    assert pm.transfer_state=='GRID'

def test_main_failure_detection_delay_and_backup_transfer():
    pm=PowerManager(detection_delay=3)
    assert pm.update(1,False,80) is None
    assert pm.update(1,False,80) is None
    assert pm.update(1,False,80)=='BACKUP_ACTIVATED'
    assert pm.active_source=='BATTERY' and pm.relay_backup_active

def test_restoration_requires_manual_reset():
    pm=PowerManager(1)
    assert pm.update(1,False,80)=='BACKUP_ACTIVATED'
    assert pm.update(1,True,80)=='GRID_RESTORED_PENDING_RESET'
    assert pm.active_source=='BATTERY'
    assert pm.manual_reset(True)
    assert pm.active_source=='MAIN SUPPLY'
    with pytest.raises(ValueError): pm.manual_reset(False)

def test_battery_thresholds():
    assert RuleEngine.battery_state(80)=='NORMAL'
    assert RuleEngine.battery_state(30)=='LOW'
    assert RuleEngine.battery_state(15)=='CRITICAL'

def test_solar_charging_behaviour(store):
    sim=DemoDataSource(event_store=store);sim.soc=50;sim.sunlight=1.0;sim.scenario='normal'
    before=sim.soc
    for _ in range(8): sim.tick(1)
    assert sim.soc>before

def test_seismic_thresholds():
    assert RuleEngine.seismic_risk(.179)=='NORMAL'
    assert RuleEngine.seismic_risk(.18)=='ELEVATED'
    assert RuleEngine.seismic_risk(.45)=='SEVERE'

def test_seismic_event_updates_roof_response(store):
    sim=DemoDataSource(event_store=store);sim.trigger_earthquake(.7)
    t=sim.tick(1)
    assert t['vibration_magnitude_g']>.18
    assert t['roof_accel_g']['x'] != t['base_accel_g']['x']

def test_communication_loss_marks_data_unavailable(store):
    sim=DemoDataSource(event_store=store);sim.set_scenario('communication_failure')
    t=sim.tick(1)
    assert not t['source_connected']
    assert 'solar_power_w' not in t
    sim.restore_communication()
    assert sim.tick(1)['source_connected']

def test_invalid_hardware_sensor_values_rejected():
    with pytest.raises(Exception):
        HardwareTelemetry.model_validate({'type':'telemetry','timestamp':'2026-12-02T12:00:00Z','main_supply_available':True,'solar_power_w':-1,'battery_voltage_v':12,'battery_soc_pct':80,'essential_load_w':30,'relay_backup_active':False,'base_accel_g':{'x':0,'y':0,'z':1},'roof_accel_g':{'x':0,'y':0,'z':1}})

def test_simulation_reset_preserves_events(store):
    sim=DemoDataSource(event_store=store);sim.soc=10;sim.reset()
    assert sim.soc==82
    assert any(e['event_type']=='SIMULATION_RESET' for e in store.list())

def test_event_logging_deduplication(store):
    a=store.add('BATTERY_STATE','WARNING','Low',{'soc':20},'battery-LOW')
    b=store.add('BATTERY_STATE','WARNING','Low',{'soc':19},'battery-LOW')
    assert a==b and len(store.list())==1

def test_hardware_disconnected_is_empty():
    t=HardwareDataSource().snapshot()
    assert t['source_status']=='HARDWARE DISCONNECTED'
    assert 'solar_power_w' not in t

def test_power_scenario_does_not_trigger_seismic(store):
    sim=DemoDataSource(event_store=store);sim.trigger_main_failure();t=sim.tick(1)
    assert t['seismic_risk']=='NORMAL'
    assert t['main_supply_available'] is False

def test_api_endpoints_and_hardware_guard():
    from backend import main
    main.mode='DEMO';main.demo=DemoDataSource(event_store=main.store)
    with TestClient(main.app) as client:
        assert client.get('/api/health').status_code==200
        assert client.get('/api/telemetry').json()['mode']=='DEMO'
        assert client.post('/api/simulation/pause').status_code==200
        assert client.post('/api/simulation/scenario',json={'scenario':'earthquake','intensity':.6}).status_code==200
        assert client.get('/api/events').status_code==200
        assert client.post('/api/mode',json={'mode':'HARDWARE'}).status_code==200
        data=client.get('/api/telemetry').json()
        assert data['source_status']=='HARDWARE DISCONNECTED'
        assert 'solar_power_w' not in data
        assert client.post('/api/simulation/start').status_code==409
        assert client.post('/api/mode',json={'mode':'DEMO'}).status_code==200
        assert client.post('/api/simulation/start').status_code==200
        assert client.post('/api/simulation/resume').status_code==200
        assert client.post('/api/simulation/speed',json={'speed':2.0}).status_code==200
        assert client.post('/api/simulation/scenario',json={'scenario':'main_failure'}).status_code==200
        main.demo.tick(3.0)
        assert client.post('/api/power/restore-main').status_code==200
        main.demo.tick(1.0)
        assert client.post('/api/power/manual-reset').status_code==200
        assert client.post('/api/simulation/scenario',json={'scenario':'communication_failure'}).status_code==200
        assert client.post('/api/communication/restore').status_code==200
        assert client.post('/api/simulation/pause').status_code==200
        assert client.post('/api/simulation/reset').status_code==200


def test_low_battery_scenario_depletes_only_backup_and_is_bounded(store):
    sim=DemoDataSource(event_store=store)
    sim.set_scenario('low_battery')
    assert sim.main_available is False
    for _ in range(4000):
        sim.tick(1)
        if sim.soc <= 0: break
    assert sim.soc >= 0
    assert sim.soc < 32
    assert sim.power.relay_backup_active

def test_hardware_stale_and_waiting_states():
    from datetime import datetime, timezone, timedelta
    source=HardwareDataSource()
    source.connected=True
    assert source.snapshot()['source_status']=='WAITING FOR TELEMETRY'
    source.latest={'timestamp':(datetime.now(timezone.utc)-timedelta(seconds=10)).isoformat()}
    assert source.snapshot()['source_status']=='TELEMETRY STALE'
    assert 'solar_power_w' not in source.snapshot()
