# Smart Building Resilience & Automated Microgrid Monitoring System

A locally hosted engineering monitoring and simulation application for smart-building power resilience, microgrid management, structural vibration monitoring, and automated event detection.

Built using **Python, FastAPI, SQLite, HTML, CSS, and JavaScript**.

---

## 1. Overview

The Smart Building Resilience & Automated Microgrid Monitoring System is designed to demonstrate how a building can monitor its electrical infrastructure, manage backup power, observe structural vibrations, and respond to abnormal operating conditions.

The application combines microgrid monitoring, battery storage management, seismic monitoring, rule-based event detection, and persistent system logging in a unified dashboard.

The application supports two operating modes:

- **Demo Mode:** A fully simulated environment for testing system behaviour without physical hardware.
- **Hardware Mode:** A separate monitoring environment prepared for future ESP32 and Arduino integration.

All monitoring and decision-making in this version use deterministic, rule-based logic. No artificial intelligence or machine learning is used.

## 2. Key Features

### Microgrid Monitoring
- Main electrical supply monitoring.
- Solar power generation simulation.
- Battery voltage and state-of-charge monitoring.
- Battery charging and discharging behaviour.
- Essential electrical load monitoring.
- Automatic simulated power-source transfer.
- Backup relay-state monitoring.
- Power-flow visualisation.

### Structural Monitoring
- Base acceleration monitoring across X, Y and Z axes.
- Roof acceleration monitoring across X, Y and Z axes.
- Vibration magnitude calculation.
- Simplified structural response simulation.
- Seismic event detection.
- Configurable risk classification.
- Baseline versus mitigated structural comparison.

### Rule-Based Event Detection
- Main supply failure detection.
- Automatic backup transfer.
- Low and critical battery warnings.
- Seismic threshold detection.
- Communication failure detection.
- Manual inspection acknowledgement and power reset.

### Event History
- Persistent SQLite event storage.
- Timestamped event records.
- Severity classification.
- Event filtering and sorting.
- Historical event retrieval.

### Hardware Integration Preparation
- Hardware data-source abstraction.
- USB Serial communication support.
- JSON telemetry protocol.
- Configurable serial port and baud rate.
- Input validation.
- Connection and disconnection monitoring.
- Stale telemetry detection.

## 3. Operating Modes

### Demo Mode

Demo Mode provides a complete simulated environment without requiring external hardware.

Available scenarios:

1. Normal Operation
2. Main Supply Failure
3. Low Battery
4. Solar Generation Variation
5. Earthquake / Seismic Event
6. Communication Failure

The simulation uses controlled, reproducible data generation and maintains relationships between power generation, battery state, electrical loads, and structural measurements.

### Hardware Mode

Hardware Mode is designed for future integration with ESP32 or Arduino-based monitoring systems.

The proposed hardware components include:

- ESP32 / Arduino microcontroller
- MPU6050 accelerometer and gyroscope
- Vibration sensors
- Battery voltage sensors
- Main supply monitoring sensors
- Solar generation monitoring
- Relay-state feedback

When no hardware is connected, the dashboard explicitly displays:

`HARDWARE DISCONNECTED`

Hardware Mode never substitutes simulated measurements for missing hardware telemetry.

## 4. Technology Stack

| Component | Technology |
|---|---|
| Backend | Python |
| API Framework | FastAPI |
| Data Validation | Pydantic |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |
| Charts | Locally bundled / offline-compatible frontend assets |
| Hardware Communication | PySerial |
| Testing | Pytest |

The application runs locally and does not require cloud services for its core functionality.

## 5. Project Architecture

```text
SmartBuildingResilience/
│
├── backend/
│   ├── main.py
│   ├── api/
│   ├── models/
│   ├── schemas/
│   ├── services/
│   │   ├── simulation.py
│   │   ├── rule_engine.py
│   │   ├── power_manager.py
│   │   ├── seismic_monitor.py
│   │   └── event_logger.py
│   ├── hardware/
│   │   ├── interface.py
│   │   ├── serial_manager.py
│   │   └── protocol.py
│   ├── database/
│   └── config.py
│
├── frontend/
│   ├── index.html
│   ├── css/
│   ├── js/
│   └── assets/
│
├── tests/
├── data/
├── requirements.txt
├── run_windows.bat
├── run_linux.sh
├── README.md
└── .gitignore
```

The backend separates simulation, power management, seismic monitoring, event detection, database operations, and hardware communication.

Both operating modes use a shared telemetry structure, allowing the dashboard to display information consistently without depending on its source.

## 6. Installation and Setup

### Prerequisites

- Python 3.10 or newer.
- Windows 10/11 or a modern Linux distribution.
- Internet connection for the initial Python dependency installation, if dependencies are not already available.

The application itself runs locally after installation.

### Windows Installation

**Recommended method:**

1. Download or clone this repository.
2. Extract the downloaded project ZIP file.
3. Open the extracted project folder.
4. Locate `run_windows.bat`.
5. Double-click `run_windows.bat`.
6. Wait for the application server to start.
7. Open your browser and visit:

   **http://127.0.0.1:8000**

The batch file automatically handles the virtual environment, dependency installation, and application startup.

You do not need to manually execute Python commands.

### Linux Installation

Open a terminal inside the project directory and execute:

```bash
chmod +x run_linux.sh
./run_linux.sh
```

Once the server starts, visit:

**http://127.0.0.1:8000**

### Manual Installation (Optional)

If you prefer to configure the environment manually:

```bash
python -m venv .venv
```

Activate the environment.

Windows:

```bash
.venv\Scripts\activate
```

Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the application:

```bash
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

## 7. Using the Dashboard

The application provides five primary sections.

| Section | Purpose |
|---|---|
| Overview | Overall building and system status |
| Microgrid | Electrical supply, solar, battery and load monitoring |
| Structural Monitoring | Acceleration, vibration and seismic analysis |
| Event History | Persistent event records and filtering |
| Simulation Controls | Scenario selection and simulation configuration |

### Testing Power Failure

1. Open Simulation Controls.
2. Select Main Supply Failure.
3. Observe the detection delay.
4. Observe the simulated backup transfer.
5. Check the active power source and relay state.
6. Restore the main supply.
7. Acknowledge inspection and perform the manual reset.

### Testing Seismic Activity

1. Open Simulation Controls.
2. Trigger a seismic event.
3. Adjust the seismic intensity.
4. Navigate to Structural Monitoring.
5. Observe base and roof acceleration.
6. Examine the structural response and risk classification.

### Testing Communication Failure

1. Trigger Communication Failure.
2. Observe the communication status.
3. Check how unavailable or stale measurements are represented.
4. Restore communication using the provided control.

## 8. Structural Monitoring Assumptions

The application uses a simplified structural response model to demonstrate the relationship between base excitation and roof response.

The model is intended for educational simulation and comparison purposes.

Initial demonstration risk thresholds:

| Classification | Acceleration |
|---|---|
| NORMAL | Below 0.18 g |
| ELEVATED | 0.18 g to below 0.45 g |
| SEVERE | 0.45 g and above |

These are configurable demonstration thresholds, not certified structural safety limits.

The system detects simulated vibration conditions. It does not predict earthquakes or establish the structural safety of an actual building.

## 9. Hardware Telemetry Protocol

Hardware communication uses JSON-formatted telemetry messages.

Example:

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
  "base_accel_g": {
    "x": 0.01,
    "y": 0.02,
    "z": 1.0
  },
  "roof_accel_g": {
    "x": 0.02,
    "y": 0.03,
    "z": 1.0
  }
}
```

This represents a proposed software communication protocol, not a validated hardware calibration standard.

Actual hardware integration requires appropriate sensor calibration, electrical isolation, microcontroller firmware, and physical testing.

## 10. Database and Event Logging

SQLite is used for persistent event storage.

The system records important events, including:

- Main supply failure.
- Backup activation.
- Main supply restoration.
- Manual power reset.
- Battery warnings.
- Solar generation changes.
- Seismic activity.
- Structural risk changes.
- Communication failures.
- Communication restoration.
- Simulation resets.

Event history is preserved when the application restarts.

Resetting the simulation does not automatically delete historical event records.

## 11. Testing

Automated tests are provided using Pytest.

Run the test suite:

```bash
python -m pytest -q
```

The tests cover power management, backup transfer, battery behaviour, solar charging, seismic classification, communication handling, hardware validation, event logging, and API functionality.

## 12. API Documentation

The backend exposes REST API endpoints for telemetry, system status, operating modes, simulation controls, scenario triggering, power management, and event history.

Interactive API documentation is available locally at:

**http://127.0.0.1:8000/docs**

## 13. Safety and Limitations

This application is an engineering demonstration and monitoring prototype.

- Simulated electrical behaviour does not represent a certified microgrid controller.
- The structural response model is simplified.
- Seismic thresholds are demonstration values.
- Physical relay switching is not performed by the laptop.
- Real-world electrical protection must be implemented independently on appropriately designed hardware.
- Hardware measurements require calibration and verification.

The application must not be used as a substitute for certified building safety systems, electrical protection equipment, or professional structural assessment.

## 14. Future Development

Potential extensions include:

- ESP32-based real-time sensor integration.
- Physical MPU6050 and vibration sensor monitoring.
- Live solar and battery telemetry.
- Wi-Fi-based hardware communication.
- Additional structural response models.
- Extended historical analysis.
- Hardware-side protection and switching logic.

## 15. Project Objective

The objective of this project is to demonstrate an integrated smart-building resilience monitoring system combining electrical power management, renewable energy utilisation, battery backup, structural vibration monitoring, deterministic event detection, and system-level monitoring.

By integrating these subsystems into a single local application, the project provides a practical foundation for exploring building resilience, microgrid operation, and hardware-based monitoring.

---

**Smart Building Resilience & Automated Microgrid Monitoring System**

*Engineering through monitoring, simulation, and deterministic control.*
