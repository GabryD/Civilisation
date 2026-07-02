from __future__ import annotations

import random

MALE_NAMES = [
    "Adam", "Karo", "Tomas", "Erik", "Liam", "Noah", "Owen", "Finn", "Leo", "Milo",
    "Arin", "Dane", "Rolf", "Ivan", "Marcus", "Felix", "Hugo", "Jasper", "Kael", "Orin",
]
FEMALE_NAMES = [
    "Eve", "Mira", "Lena", "Sara", "Nora", "Iris", "Luna", "Aria", "Zara", "Elia",
    "Freya", "Hana", "Ina", "Jade", "Kira", "Lyra", "Maya", "Nia", "Rhea", "Tia",
]
SURNAMES = [
    "River", "Stone", "Hill", "Vale", "Wood", "Marsh", "Peak", "Dawn", "Frost", "Ash",
]


def generate_name(sex: str, rng: random.Random) -> str:
    pool = MALE_NAMES if sex == "male" else FEMALE_NAMES
    return rng.choice(pool)


def generate_personality(rng: random.Random) -> dict[str, float]:
    return {
        "curiosity": rng.uniform(0.2, 0.9),
        "aggression": rng.uniform(0.1, 0.8),
        "cooperation": rng.uniform(0.2, 0.9),
        "greed": rng.uniform(0.1, 0.7),
        "bravery": rng.uniform(0.2, 0.9),
        "fertility": rng.uniform(0.3, 0.9),
    }


def blend_trait(a: float, b: float, rng: random.Random, spread: float = 0.15) -> float:
    base = (a + b) / 2.0
    return max(0.0, min(1.0, base + rng.uniform(-spread, spread)))
