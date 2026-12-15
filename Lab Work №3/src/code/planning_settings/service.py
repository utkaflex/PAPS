from dataclasses import dataclass

@dataclass(frozen=True)
class PlanningSettings:
    threshold_minutes: int = 300
    break_minutes: int = 60

def get_settings() -> PlanningSettings:
    return PlanningSettings()
