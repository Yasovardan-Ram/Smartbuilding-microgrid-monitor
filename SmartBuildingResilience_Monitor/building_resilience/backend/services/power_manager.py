from backend.config import DETECTION_DELAY_SECONDS

class PowerManager:
    """Deterministic transfer controller. It never operates physical electrical equipment."""
    def __init__(self, detection_delay=None):
        self.detection_delay = DETECTION_DELAY_SECONDS if detection_delay is None else detection_delay
        self.failure_elapsed = 0.0
        self.transfer_state = 'GRID'
        self.relay_backup_active = False
        self.return_requires_reset = False

    def update(self, dt, main_available, battery_soc):
        if not main_available:
            if self.transfer_state == 'GRID':
                self.transfer_state = 'DETECTION_PENDING'
            self.failure_elapsed += dt
            if self.failure_elapsed >= self.detection_delay and self.transfer_state != 'BACKUP':
                self.transfer_state = 'BACKUP'
                self.relay_backup_active = True
                return 'BACKUP_ACTIVATED'
            if self.transfer_state == 'BACKUP':
                self.relay_backup_active = True
            return None
        self.failure_elapsed = 0.0
        if self.transfer_state == 'DETECTION_PENDING':
            self.transfer_state = 'GRID'
            return None
        if self.transfer_state == 'BACKUP':
            self.transfer_state = 'RESTORE_PENDING'
            self.return_requires_reset = True
            self.relay_backup_active = True
            return 'GRID_RESTORED_PENDING_RESET'
        return None

    def manual_reset(self, main_available):
        if not main_available:
            raise ValueError('Main supply must be restored before manual reset.')
        if self.return_requires_reset or self.transfer_state in ('RESTORE_PENDING', 'BACKUP'):
            self.transfer_state = 'GRID'
            self.relay_backup_active = False
            self.return_requires_reset = False
            self.failure_elapsed = 0.0
            return True
        return False

    @property
    def active_source(self):
        if self.relay_backup_active: return 'BATTERY'
        if self.transfer_state == 'DETECTION_PENDING': return 'TRANSFER PENDING'
        return 'MAIN SUPPLY'
