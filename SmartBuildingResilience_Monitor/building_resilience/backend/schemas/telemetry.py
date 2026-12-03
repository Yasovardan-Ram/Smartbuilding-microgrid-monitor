from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, ConfigDict

class Vector3(BaseModel):
    x: float
    y: float
    z: float

class Telemetry(BaseModel):
    timestamp: datetime
    mode: Literal['DEMO', 'HARDWARE']
    source_connected: bool
    source_status: str
    simulation_running: bool
    scenario: str
    main_supply_available: Optional[bool] = None
    solar_power_w: Optional[float] = Field(default=None, ge=0, le=100000)
    sunlight_pct: Optional[float] = Field(default=None, ge=0, le=100)
    battery_voltage_v: Optional[float] = Field(default=None, ge=0, le=1000)
    battery_soc_pct: Optional[float] = Field(default=None, ge=0, le=100)
    battery_state: Optional[str] = None
    battery_flow_state: Optional[str] = None
    essential_load_w: Optional[float] = Field(default=None, ge=0, le=100000)
    active_power_source: Optional[str] = None
    relay_backup_active: Optional[bool] = None
    transfer_state: Optional[str] = None
    base_accel_g: Optional[Vector3] = None
    roof_accel_g: Optional[Vector3] = None
    vibration_magnitude_g: Optional[float] = Field(default=None, ge=0, le=100)
    structural_response: Optional[float] = None
    seismic_risk: Optional[str] = None
    battery_warning: Optional[str] = None
    system_status: str
    sensor_health: str
    communication_status: str
    baseline_response: Optional[float] = None
    mitigated_response: Optional[float] = None

class ScenarioRequest(BaseModel):
    scenario: Literal['normal', 'main_failure', 'low_battery', 'solar_variation', 'earthquake', 'communication_failure']
    intensity: float = Field(default=0.30, ge=0.01, le=2.0)

class SpeedRequest(BaseModel):
    speed: float = Field(ge=0.25, le=10.0)

class ModeRequest(BaseModel):
    mode: Literal['DEMO', 'HARDWARE']

class HardwareConfig(BaseModel):
    port: str = Field(min_length=1, max_length=128)
    baud_rate: int = Field(default=115200, ge=1200, le=921600)
