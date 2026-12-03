# Smart Building Resilience & Automated Microgrid Monitoring System

A locally hosted engineering monitoring and simulation application for microgrid resilience, backup power transfer, structural vibration monitoring, rule-based alerts, and persistent event logging. The current release is deterministic and rule-based; it does not contain AI, machine learning, NLP, cloud services, or external runtime dependencies.

> **Safety and scope:** Demo Mode is an illustrative software simulation, not a certified electrical protection controller or validated structural model. Hardware Mode is a telemetry receiver only. It does not send relay commands or control mains wiring. Any real installation requires appropriately rated hardware, independent local protection, electrical engineering review, and sensor calibration.

## Features

- **Overview:** source availability, selected power source, battery SOC, solar generation, essential load, structural risk, communication and recent events.
- **Microgrid:** source/relay state, solar and battery telemetry, power-flow view, battery history, and generation/load history.
- **Structural monitoring:** base and roof three-axis acceleration, vibration magnitude, threshold-based risk, and illustrative baseline/mitigated response comparison.
- **Event history:** persistent SQLite events, newest-first ordering, severity filtering, timestamps, and deduplication for state-transition events.
- **Simulation controls:** start, pause, resume, reset, six scenarios, speed control, seismic intensity, main supply trip/restore, manual transfer reset, and communication restore.
- **Hardware Mode:** explicit disconnected state, optional USB serial ingestion, JSON validation, configurable port/baud rate, and no automatic Demo Mode fallback.
- **Offline frontend:** HTML/CSS/vanilla JavaScript and native canvas charts. No CDN or remote JavaScript library is required.

## Requirements

- Python 3.10 or newer (Python 3.11+ recommended)
- pip
- A modern browser
- Optional: a USB serial device and PySerial (included in requirements)

## Quick start — Windows

Open PowerShell in the extracted project folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

If PowerShell blocks activation, run this once for the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Open **http://127.0.0.1:8000** in your browser. Stop the server with `Ctrl+C`.

## Quick start — Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. Stop with `Ctrl+C`.

The first launch creates `data/events.sqlite3`. This database persists events across restarts. The `data/` folder is excluded from version control by `.gitignore`.

## Running the tests

From the project root with the virtual environment active:

```bash
pytest -q
```

## Operating the application

1. Start the server and open the local URL.
2. The application opens in **Demo Mode**. It begins with a deterministic baseline and a reproducible random seed. You can also run `run_windows.bat` or `./run_linux.sh` to install dependencies and start the local server.
3. Navigate with the left-side sections: Overview, Microgrid, Structural Monitoring, Event History, and Simulation Controls.
4. Choose a scenario in Simulation Controls and press **Apply Scenario**.
5. For a power outage, choose Main supply failure or use **Trip Main**. The controller waits for the configured detection delay (3 simulated seconds by default), then selects battery backup.
6. Use **Restore** to make the grid available again. The battery remains selected until the operator acknowledges inspection with **Manual Reset**.
7. Communication failure intentionally makes telemetry unavailable. Use **Restore Link** to resume updates.
8. Reset Simulation returns the simulated plant to its initial conditions but does not erase the event log.

### Scenario behaviour

| Scenario | Behaviour |
|---|---|
| Normal operation | Grid powers essential loads; solar output varies smoothly and surplus charges the battery. |
| Main supply failure | Grid becomes unavailable; after a 3-second simulated detection delay, backup relay state activates. |
| Low battery | The scenario enters islanded backup operation with low sunlight and increased essential load, producing controlled depletion and LOW/CRITICAL warnings. |
| Solar variation | Sunlight changes smoothly and affects PV generation and battery charging. |
| Earthquake / seismic event | Independent base excitation and simplified roof response are simulated; risk is threshold classified. |
| Communication failure | Telemetry is unavailable/stale until explicitly restored; the UI does not fill in missing readings. |

An earthquake does not cause a power outage. The two scenarios can be activated independently or deliberately combined through the controls.

## Rule thresholds and simulation assumptions

Configured centrally in `backend/config.py` (thresholds and timing can also be overridden with environment variables):

- Battery LOW: SOC at or below 30%.
- Battery CRITICAL: SOC at or below 15%.
- Seismic ELEVATED: vibration magnitude at or above 0.18 g.
- Seismic SEVERE: vibration magnitude at or above 0.45 g.
- Main supply detection delay: 3 seconds.
- Simulation tick: 1 second; reproducible seed: 42; roof response amplification: 1.35×.

Environment overrides include `SIMULATION_TICK_SECONDS`, `POWER_DETECTION_DELAY_SECONDS`, `SIMULATION_SEED`, `LOW_BATTERY_PCT`, `CRITICAL_BATTERY_PCT`, `SEISMIC_ELEVATED_G`, `SEISMIC_SEVERE_G`, and `ROOF_AMPLIFICATION`.

These are demonstration settings, not certified structural safety thresholds, earthquake prediction criteria, or battery protection settings.

The demo plant uses a nominal 12 V battery model with bounded SOC and voltage, a sunlight-driven solar output curve, and a representative essential load. Battery SOC changes according to the simulated power balance. The structural demonstration applies a simple 1.35 response multiplier from base excitation to roof response. It is intended to make the relationship visible, not to represent a building-specific finite-element or validated dynamic model. Seed `42` is used for reproducible controlled noise.

## Hardware Mode and serial protocol

Select **HARDWARE** in the mode selector to stop the demo simulation and display the hardware source. With no device connected, the application displays **HARDWARE DISCONNECTED** and telemetry fields remain unavailable. It never automatically substitutes Demo Mode readings.

To connect a serial device, enter the port (for example `COM3` on Windows or `/dev/ttyUSB0` on Linux), select the baud rate, and choose Connect Hardware. The reader accepts one JSON object per line. Example:

```json
{
  "type": "telemetry",
  "timestamp": "2026-12-02T12:00:00Z",
  "main_supply_available": true,
  "solar_power_w": 42.5,
  "battery_voltage_v": 12.6,
  "battery_soc_pct": 84.0,
  "essential_load_w": 35.0,
  "relay_backup_active": false,
  "base_accel_g": {"x": 0.01, "y": 0.02, "z": 1.0},
  "roof_accel_g": {"x": 0.02, "y": 0.03, "z": 1.0}
}
```

Messages are validated for required fields and numerical ranges. The proposed protocol is a software integration contract, not a hardware calibration standard. The serial integration is intentionally receive-only; no commands are sent to a relay or electrical system. For an ESP32 Wi-Fi transport, implement another `DataSource` adapter using the same normalized telemetry contract rather than changing the frontend.

## API reference

The backend exposes JSON endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Application health and mode |
| GET | `/api/telemetry` | Latest telemetry snapshot |
| GET | `/api/status` | Operating mode and system status |
| POST | `/api/mode` | Select `DEMO` or `HARDWARE` |
| POST | `/api/simulation/start` | Start simulation |
| POST | `/api/simulation/pause` | Pause simulation |
| POST | `/api/simulation/resume` | Resume simulation |
| POST | `/api/simulation/reset` | Reset demo state; preserve events |
| POST | `/api/simulation/scenario` | Select scenario and intensity |
| POST | `/api/simulation/speed` | Set speed from 0.25× to 10× |
| POST | `/api/power/restore-main` | Restore simulated grid availability |
| POST | `/api/power/manual-reset` | Acknowledge and return to grid |
| POST | `/api/communication/restore` | Restore simulated communication |
| POST | `/api/hardware/connect` | Connect USB serial telemetry |
| POST | `/api/hardware/disconnect` | Disconnect serial telemetry |
| GET | `/api/events` | Retrieve event history; optional `limit`, `severity`, `event_type` filters |

Interactive API documentation is available at **http://127.0.0.1:8000/docs** while the server is running.

## Project structure

```text
building_resilience/
├── backend/
│   ├── main.py                 # FastAPI application and routes
│   ├── config.py               # Central thresholds and paths
│   ├── database/store.py       # SQLite event persistence
│   ├── schemas/telemetry.py    # Pydantic API schemas
│   ├── services/
│   │   ├── simulation.py       # Deterministic demo source
│   │   ├── power_manager.py    # Transfer state machine
│   │   └── rule_engine.py      # Threshold classification
│   └── hardware/
│       ├── interface.py        # Data-source abstraction and disconnected source
│       ├── protocol.py         # JSON telemetry validation
│       └── serial_manager.py   # Receive-only USB serial reader
├── frontend/
│   ├── index.html
│   ├── css/app.css
│   └── js/app.js
├── tests/test_system.py
├── data/                       # SQLite database created on first run
├── requirements.txt
└── README.md
```

## Current implementation status

**Implemented:** all five dashboard sections; six deterministic scenarios; backend-authoritative simulation controls; delayed backup transfer and manual restoration acknowledgement; battery/seismic rule classification; communication loss and recovery; SQLite event history; disconnected Hardware Mode; receive-only USB serial reader and JSON schema; offline frontend; API routes; automated unit and API tests.

**Not implemented / intentionally out of scope:** actual ESP32 firmware, Wi-Fi telemetry adapter, physical relay actuation, electrical protection, real sensor calibration, validated structural dynamics, and certified safety thresholds. Hardware Mode is prepared for telemetry ingestion but requires a compatible sender and physical device to provide live readings. It distinguishes disconnected, waiting-for-first-frame, and stale-telemetry states; stale values are hidden rather than carried forward as current readings. The dashboard does not claim a hardware connection until one is actually established.

## Troubleshooting

- **`ModuleNotFoundError: backend`:** run commands from the project root (the folder containing `backend/` and `requirements.txt`).
- **Port 8000 already in use:** start with `--port 8001` and open `http://127.0.0.1:8001`.
- **Serial permission denied on Linux:** add the user to the appropriate serial-access group (often `dialout`), then sign out and back in. Check the actual device path first.
- **Hardware shows disconnected:** verify the port, baud rate, USB permissions, and that the device sends newline-terminated JSON telemetry matching the protocol.
- **Dashboard has no values in Hardware Mode:** this is expected until valid physical telemetry is received. Switch explicitly back to Demo Mode to run the simulator.
