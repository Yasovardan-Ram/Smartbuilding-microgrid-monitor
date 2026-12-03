from abc import ABC, abstractmethod
from datetime import datetime, timezone

class DataSource(ABC):
    @abstractmethod
    def snapshot(self): ...

class HardwareDataSource(DataSource):
    """Hardware source starts disconnected and never fabricates telemetry or falls back to demo."""
    def __init__(self, stale_after_seconds=5.0):
        self.connected = False
        self.latest = None
        self.stale_after_seconds = stale_after_seconds

    def _unavailable(self, status, system_status, communication):
        return {'timestamp': datetime.now(timezone.utc).isoformat(), 'mode':'HARDWARE',
                'source_connected':False, 'source_status':status, 'simulation_running':False,
                'scenario':'hardware', 'system_status':system_status, 'sensor_health':'STALE' if communication=='STALE' else 'UNAVAILABLE',
                'communication_status':communication}

    def snapshot(self):
        if not self.connected:
            return self._unavailable('HARDWARE DISCONNECTED', 'HARDWARE DISCONNECTED', 'DISCONNECTED')
        if self.latest is None:
            return self._unavailable('WAITING FOR TELEMETRY', 'WAITING FOR TELEMETRY', 'CONNECTED')
        try:
            stamp = datetime.fromisoformat(self.latest['timestamp'].replace('Z', '+00:00'))
            age = (datetime.now(timezone.utc)-stamp.astimezone(timezone.utc)).total_seconds()
        except (ValueError, TypeError, KeyError):
            age = self.stale_after_seconds + 1
        if age > self.stale_after_seconds:
            return self._unavailable('TELEMETRY STALE', 'TELEMETRY STALE', 'STALE')
        return self.latest
