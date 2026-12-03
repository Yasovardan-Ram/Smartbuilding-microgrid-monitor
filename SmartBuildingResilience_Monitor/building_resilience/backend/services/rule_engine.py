from backend.config import LOW_BATTERY_PCT, CRITICAL_BATTERY_PCT, SEISMIC_ELEVATED_G, SEISMIC_SEVERE_G

class RuleEngine:
    @staticmethod
    def seismic_risk(magnitude_g: float) -> str:
        if magnitude_g >= SEISMIC_SEVERE_G: return 'SEVERE'
        if magnitude_g >= SEISMIC_ELEVATED_G: return 'ELEVATED'
        return 'NORMAL'

    @staticmethod
    def battery_state(soc: float) -> str:
        if soc <= CRITICAL_BATTERY_PCT: return 'CRITICAL'
        if soc <= LOW_BATTERY_PCT: return 'LOW'
        return 'NORMAL'
