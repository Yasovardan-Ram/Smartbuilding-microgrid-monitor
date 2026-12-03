import math
from backend.config import ROOF_AMPLIFICATION

class SeismicMonitor:
    """Illustrative base-to-roof response model; not a calibrated building model."""
    def __init__(self, amplification=ROOF_AMPLIFICATION):
        self.amplification = amplification
        self.active = False
        self.intensity_g = 0.0
        self.started_at = 0.0

    def trigger(self, intensity_g, elapsed):
        self.intensity_g = float(intensity_g)
        self.started_at = float(elapsed)
        self.active = True

    def sample(self, elapsed, rng):
        if self.active:
            decay = math.exp(-max(0.0, elapsed-self.started_at)/9.0)
            amplitude = self.intensity_g * decay
            phase = elapsed * 8.5
            bx = amplitude * math.sin(phase)
            by = amplitude * 0.72 * math.sin(phase*0.83+0.4)
            bz = 1.0 + amplitude*0.12*math.sin(phase*1.1)
            base = (bx, by, bz)
            roof = (bx*self.amplification, by*self.amplification,
                    1.0+(bz-1.0)*self.amplification)
            if decay < 0.025: self.active = False
            return base, roof
        base = tuple(v+rng.uniform(-.0015,.0015) for v in (.004,.006,1.0))
        roof = tuple(v+rng.uniform(-.002,.002) for v in (.006,.008,1.0))
        return base, roof
