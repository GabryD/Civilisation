from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class DiseaseStrain:
    name: str
    infectiousness: float
    mortality: float
    mutation_rate: float = 0.01


@dataclass
class DiseaseState:
    strains: list[DiseaseStrain] = field(default_factory=list)
    settlement_infected: dict[int, int] = field(default_factory=dict)
    global_modifier: float = 1.0
    medicine_level: float = 0.0  # 0 herbs → 1 vaccines

    def ensure_default_strains(self) -> None:
        if not self.strains:
            self.strains = [
                DiseaseStrain("fever", 0.3, 0.1),
                DiseaseStrain("plague", 0.6, 0.35),
                DiseaseStrain("flux", 0.4, 0.15),
            ]
