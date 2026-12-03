import math, random
from datetime import datetime, timezone
from backend.config import TICK_SECONDS, SIMULATION_SEED
from backend.services.power_manager import PowerManager
from backend.services.rule_engine import RuleEngine
from backend.services.seismic_monitor import SeismicMonitor
from backend.hardware.interface import DataSource

class DemoDataSource(DataSource):
    def __init__(self, seed=SIMULATION_SEED, event_store=None):
        self.seed, self.rng, self.events = seed, random.Random(seed), event_store
        self.power = PowerManager()
        self.running = True
        self.mode = 'DEMO'
        self.scenario = 'normal'
        self.elapsed = 0.0
        self.speed = 1.0
        self.main_available = True
        self.sunlight = 0.72
        self.soc = 82.0
        self.voltage = 12.55
        self.load = 145.0
        self.seismic_intensity = 0.30
        self.communication_ok = True
        self.seismic_active = False
        self.seismic_monitor = SeismicMonitor()
        self.base = (0.004, 0.006, 1.0)
        self.roof = (0.006, 0.008, 1.0)
        self.last_risk = 'NORMAL'
        self.last_battery = 'NORMAL'
        self.last_solar_bucket = round(self.sunlight * 10)
        self.last_snapshot = None
        self._emit('SYSTEM_STARTED', 'INFO', 'Demo simulation initialized with reproducible seed 42.')

    def _emit(self, typ, sev, desc, measurements=None, key=None):
        if self.events: self.events.add(typ, sev, desc, measurements, key)

    def set_scenario(self, scenario, intensity=0.30):
        self.scenario = scenario
        self.seismic_intensity = intensity
        if scenario == 'normal':
            self.main_available = True; self.communication_ok = True; self.seismic_active = False
            self.sunlight = 0.72; self.load = 145.0
        elif scenario == 'main_failure':
            self.main_available = False
        elif scenario == 'low_battery':
            self.main_available = False
            self.soc = min(self.soc, 32.0); self.load = 240.0; self.sunlight = 0.05
            self._emit('MAIN_SUPPLY_FAILURE', 'WARNING', 'Low-battery demonstration begins in islanded backup operation.')
        elif scenario == 'solar_variation':
            self.sunlight = 0.10
        elif scenario == 'earthquake':
            self.seismic_active = True; self.seismic_monitor.trigger(self.seismic_intensity, self.elapsed)
        elif scenario == 'communication_failure':
            self.communication_ok = False
        self._emit('SCENARIO_CHANGED', 'INFO', f'Simulation scenario changed to {scenario.replace("_", " ").title()}.', {'scenario': scenario})

    def trigger_main_failure(self):
        self.main_available = False; self.scenario = 'main_failure'
        self._emit('MAIN_SUPPLY_FAILURE', 'WARNING', 'Main electrical supply failure detected by simulation input.')

    def restore_main(self):
        self.main_available = True
        self._emit('MAIN_SUPPLY_RESTORED', 'INFO', 'Main supply is available; manual inspection acknowledgement and reset are required.')

    def reset_power(self):
        changed = self.power.manual_reset(self.main_available)
        if changed: self._emit('MANUAL_POWER_RESET', 'INFO', 'Operator acknowledged inspection and reset transfer controller.')
        return changed

    def trigger_earthquake(self, intensity):
        self.seismic_intensity = intensity; self.seismic_active = True; self.scenario = 'earthquake'
        self.seismic_monitor.trigger(intensity, self.elapsed)
        self._emit('SEISMIC_EVENT', 'WARNING' if intensity < .45 else 'CRITICAL', 'Simulated seismic excitation triggered.', {'intensity_g': intensity})

    def restore_communication(self):
        self.communication_ok = True

    def tick(self, real_dt=TICK_SECONDS):
        if not self.running: return self.snapshot()
        dt = real_dt * self.speed
        self.elapsed += dt
        # Solar profile varies smoothly, with seeded low-amplitude noise.
        if self.scenario == 'solar_variation':
            target = 0.08 + 0.82 * (0.5 + 0.5 * math.sin(self.elapsed / 14.0))
        elif self.scenario == 'low_battery': target = 0.04
        else: target = 0.70 + 0.20 * math.sin(self.elapsed / 35.0)
        self.sunlight += (target - self.sunlight) * min(1.0, dt / 5.0)
        self.sunlight = max(0.0, min(1.0, self.sunlight))
        solar = max(0.0, 520.0 * self.sunlight + self.rng.uniform(-2.0, 2.0))
        solar = round(solar, 1)
        solar_bucket = round(self.sunlight * 10)
        if solar_bucket != self.last_solar_bucket:
            self._emit('SOLAR_GENERATION_CHANGED', 'INFO', 'Solar generation changed with simulated sunlight conditions.', {'solar_power_w': solar, 'sunlight_pct': round(self.sunlight*100,1)})
            self.last_solar_bucket = solar_bucket
        if self.scenario == 'low_battery': self.load = 240.0
        elif self.scenario != 'low_battery': self.load = 145.0 + 8.0 * math.sin(self.elapsed / 9.0)
        event = self.power.update(dt, self.main_available, self.soc)
        if event == 'BACKUP_ACTIVATED': self._emit('BACKUP_ACTIVATED', 'WARNING', 'Backup transfer completed; battery is supplying essential loads.', {'soc_pct': round(self.soc,1)})
        elif event == 'GRID_RESTORED_PENDING_RESET': self._emit('RESTORE_PENDING_RESET', 'WARNING', 'Grid restored; backup remains selected until manual reset.')
        # With grid present, the grid supplies any deficit; storage only charges on PV surplus.
        if self.main_available:
            delta_soc = max(0.0, min(0.035, (solar - self.load) / 12000.0)) * dt
        else:
            delta_soc = max(-0.10, min(0.02, (solar - self.load) / 7000.0)) * dt
        self.soc = max(0.0, min(100.0, self.soc + delta_soc))
        self.voltage = round(11.4 + 1.35 * self.soc / 100.0, 2)
        battery_state = RuleEngine.battery_state(self.soc)
        battery_flow_state = 'CHARGING' if solar > self.load else ('DISCHARGING' if not self.main_available else 'STANDBY')
        if battery_state != self.last_battery:
            sev = 'CRITICAL' if battery_state == 'CRITICAL' else 'WARNING' if battery_state == 'LOW' else 'INFO'
            self._emit('BATTERY_STATE', sev, f'Battery state changed to {battery_state}.', {'soc_pct': round(self.soc,1)})
            self.last_battery = battery_state
        self.base, self.roof = self.seismic_monitor.sample(self.elapsed, self.rng)
        self.seismic_active = self.seismic_monitor.active
        mag = math.sqrt(self.base[0]**2 + self.base[1]**2 + (self.base[2]-1.0)**2)
        risk = RuleEngine.seismic_risk(mag)
        if risk != self.last_risk:
            sev = 'CRITICAL' if risk == 'SEVERE' else 'WARNING' if risk == 'ELEVATED' else 'INFO'
            self._emit('SEISMIC_RISK', sev, f'Structural vibration risk changed to {risk}.', {'magnitude_g': round(mag,4)})
            self.last_risk = risk
        if not self.communication_ok:
            if not getattr(self, '_comm_was_down', False): self._emit('COMMUNICATION_FAILURE','CRITICAL','Telemetry communication lost; readings are unavailable.')
            self._comm_was_down = True
            return self.snapshot()
        if getattr(self, '_comm_was_down', False):
            self._emit('COMMUNICATION_RESTORED','INFO','Telemetry communication restored.')
            self._comm_was_down = False
        self.last_snapshot = self.snapshot(solar=solar, battery_state=battery_state, battery_flow_state=battery_flow_state, magnitude=mag, risk=risk)
        return self.last_snapshot

    def snapshot(self, solar=None, battery_state=None, battery_flow_state=None, magnitude=None, risk=None):
        if not self.communication_ok:
            return {'timestamp':datetime.now(timezone.utc).isoformat(),'mode':'DEMO','source_connected':False,'source_status':'COMMUNICATION LOST',
                    'simulation_running':self.running,'scenario':self.scenario,'system_status':'TELEMETRY UNAVAILABLE','sensor_health':'STALE',
                    'communication_status':'DISCONNECTED'}
        solar = solar if solar is not None else round(520*self.sunlight,1)
        magnitude = magnitude if magnitude is not None else math.sqrt(self.base[0]**2+self.base[1]**2+(self.base[2]-1)**2)
        risk = risk or RuleEngine.seismic_risk(magnitude)
        battery_state = battery_state or RuleEngine.battery_state(self.soc)
        battery_flow_state = battery_flow_state or ('CHARGING' if solar > self.load else ('DISCHARGING' if not self.main_available else 'STANDBY'))
        source = self.power.active_source
        if self.power.relay_backup_active and self.soc <= 0:
            source = 'BATTERY DEPLETED'
        status = 'LOAD NOT SUSTAINABLE' if source == 'BATTERY DEPLETED' else ('BACKUP POWER' if source == 'BATTERY' else ('TRANSFER PENDING' if source == 'TRANSFER PENDING' else 'GRID CONNECTED'))
        if battery_state == 'CRITICAL' and source != 'BATTERY DEPLETED': status = 'CRITICAL BATTERY'
        return {'timestamp':datetime.now(timezone.utc).isoformat(),'mode':'DEMO','source_connected':True,'source_status':'SIMULATED','simulation_running':self.running,
                'scenario':self.scenario,'main_supply_available':self.main_available,'solar_power_w':round(solar,1),'sunlight_pct':round(self.sunlight*100,1),
                'battery_voltage_v':self.voltage,'battery_soc_pct':round(self.soc,1),'battery_state':battery_state,'battery_flow_state':battery_flow_state,'essential_load_w':round(self.load,1),
                'active_power_source':source,'relay_backup_active':self.power.relay_backup_active,'transfer_state':self.power.transfer_state,
                'base_accel_g':dict(zip(('x','y','z'),[round(v,4) for v in self.base])),
                'roof_accel_g':dict(zip(('x','y','z'),[round(v,4) for v in self.roof])), 'vibration_magnitude_g':round(magnitude,4),
                'structural_response':round(math.sqrt(sum(v*v for v in self.roof[:2])+(self.roof[2]-1)**2),4), 'seismic_risk':risk,
                'battery_warning':battery_state if battery_state != 'NORMAL' else None,'system_status':status,'sensor_health':'GOOD',
                'communication_status':'CONNECTED','baseline_response':round(magnitude,4),'mitigated_response':round(magnitude/1.35,4)}

    def start(self): self.running = True
    def pause(self): self.running = False
    def resume(self): self.running = True
    def reset(self):
        self.__init__(seed=self.seed, event_store=self.events)
        self._emit('SIMULATION_RESET','INFO','Simulation reset to deterministic baseline; event history retained.')
