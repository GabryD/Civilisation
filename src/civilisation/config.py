from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCENARIOS_DIR = PROJECT_ROOT / "scenarios"
SCHEMA_PATH = SCENARIOS_DIR / "schema.json"
OUTPUT_DIR = PROJECT_ROOT / "output"
VIDEOS_DIR = OUTPUT_DIR / "videos"

CHUNK_SIZE = 64
SEA_LEVEL = 0.35
TILE_SIZE = 4
