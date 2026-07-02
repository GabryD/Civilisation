# Civilisation AI Simulator

AI-driven civilisation simulation engine with integrated scenario chatbot (Ollama) and automated video export.

## Prerequisites

- Python 3.11+
- [FFmpeg](https://ffmpeg.org/) on PATH (`ffmpeg -version`)
- [Ollama](https://ollama.com/) running locally with a JSON-capable model:

```bash
ollama pull qwen2.5:7b
```

## Setup

```bash
cd Civilisation
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]" 2>nul || pip install -e .
pip install pytest
```

## Run

```bash
python -m civilisation
```

## Workflow

1. Describe a scenario in the chat panel (right side).
2. Review the generated JSON preview.
3. Click **Confirm & Run** to load the scenario and start the simulation.
4. Click **Record Video** to export an MP4 via FFmpeg.

## Project layout

- `scenarios/` — JSON schema and example scenarios
- `src/civilisation/` — simulation engine, renderer, chatbot, video pipeline
- `output/videos/` — recorded MP4 files
- `tests/` — unit tests

## Hardware

Designed for RTX 3070 (8 GB VRAM) + 48 GB RAM. Pause Ollama during GPU-heavy sim recording to avoid VRAM contention.
