import threading, json
from .protocol import HardwareTelemetry

class SerialManager:
    """Optional USB serial reader. It only ingests telemetry; it never sends relay commands."""
    def __init__(self, source):
        self.source, self.serial, self.thread, self.stop_event = source, None, None, threading.Event()

    def connect(self, port, baud_rate=115200):
        try:
            import serial
        except ImportError as exc:
            raise RuntimeError('PySerial is not installed. Install requirements to use USB serial.') from exc
        self.disconnect()
        self.serial = serial.Serial(port, baud_rate, timeout=1)
        self.source.connected = True
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._reader, daemon=True)
        self.thread.start()

    def _reader(self):
        while not self.stop_event.is_set() and self.serial:
            try:
                line = self.serial.readline().decode('utf-8', errors='strict').strip()
                if line:
                    payload = HardwareTelemetry.parse_line(line)
                    payload.update(mode='HARDWARE', source_connected=True, source_status='CONNECTED', simulation_running=False,
                                   scenario='hardware', system_status='LIVE HARDWARE TELEMETRY', sensor_health='VALIDATED',
                                   communication_status='CONNECTED', sunlight_pct=None, battery_state=None,
                                   active_power_source='BATTERY' if payload['relay_backup_active'] else 'MAIN SUPPLY',
                                   transfer_state='HARDWARE REPORTED', vibration_magnitude_g=None, structural_response=None,
                                   seismic_risk=None, battery_warning=None, baseline_response=None, mitigated_response=None)
                    self.source.latest = payload
            except Exception:
                self.source.connected = False
                self.source.latest = None
                break

    def disconnect(self):
        self.stop_event.set()
        if self.serial:
            try: self.serial.close()
            except Exception: pass
        self.serial = None
        self.source.connected = False
        self.source.latest = None
