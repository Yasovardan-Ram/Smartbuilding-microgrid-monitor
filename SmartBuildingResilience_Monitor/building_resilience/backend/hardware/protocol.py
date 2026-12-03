from datetime import datetime
from pydantic import BaseModel, Field, ValidationError

class HardwareTelemetry(BaseModel):
    type: str = 'telemetry'
    timestamp: datetime
    main_supply_available: bool
    solar_power_w: float = Field(ge=0, le=100000)
    battery_voltage_v: float = Field(ge=0, le=1000)
    battery_soc_pct: float = Field(ge=0, le=100)
    essential_load_w: float = Field(ge=0, le=100000)
    relay_backup_active: bool
    base_accel_g: dict
    roof_accel_g: dict

    @classmethod
    def parse_line(cls, line: str):
        import json
        payload = json.loads(line)
        if payload.get('type') != 'telemetry':
            raise ValueError('Unsupported message type; expected telemetry.')
        for vector_name in ('base_accel_g', 'roof_accel_g'):
            vector = payload.get(vector_name, {})
            if set(vector) != {'x','y','z'} or not all(isinstance(v, (int,float)) for v in vector.values()):
                raise ValueError(f'{vector_name} must contain numeric x, y and z values.')
        return cls.model_validate(payload).model_dump(mode='json')
