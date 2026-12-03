import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "events.sqlite3"
TICK_SECONDS = float(os.getenv('SIMULATION_TICK_SECONDS', '1.0'))
DETECTION_DELAY_SECONDS = float(os.getenv('POWER_DETECTION_DELAY_SECONDS', '3.0'))
SIMULATION_SEED = int(os.getenv('SIMULATION_SEED', '42'))
LOW_BATTERY_PCT = float(os.getenv('LOW_BATTERY_PCT', '30.0'))
CRITICAL_BATTERY_PCT = float(os.getenv('CRITICAL_BATTERY_PCT', '15.0'))
SEISMIC_ELEVATED_G = float(os.getenv('SEISMIC_ELEVATED_G', '0.18'))
SEISMIC_SEVERE_G = float(os.getenv('SEISMIC_SEVERE_G', '0.45'))
ROOF_AMPLIFICATION = float(os.getenv('ROOF_AMPLIFICATION', '1.35'))
