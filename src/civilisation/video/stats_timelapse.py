from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.animation as animation
import numpy as np

from civilisation.config import PROJECT_ROOT
from civilisation.engine.batch import run_batch
from civilisation.scenario.loader import load_scenario


class StatsTimelapseExporter:
    """Animated chart from batch simulation results."""

    def __init__(
        self,
        scenario_path: str | Path,
        output_path: str | Path,
        *,
        batch_count: int = 20,
        max_workers: int = 4,
    ):
        self.scenario = load_scenario(scenario_path)
        self.output_path = Path(output_path)
        if not self.output_path.is_absolute():
            self.output_path = PROJECT_ROOT / self.output_path
        self.batch_count = batch_count
        self.max_workers = max_workers

    def export(self) -> Path:
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        results = run_batch(self.scenario, self.batch_count, max_workers=self.max_workers)
        pops = [r["populations"][0] if r["populations"] else 0 for r in results]
        techs = [r["tech_levels"][0] if r["tech_levels"] else 0 for r in results]
        years = [r["final_year"] for r in results]

        fig, ax = plt.subplots(figsize=(10, 6))
        ax.set_xlim(0, self.batch_count)
        ax.set_ylim(0, max(pops) * 1.2 if pops else 100)
        ax.set_xlabel("Simulation run")
        ax.set_ylabel("Final population")
        ax.set_title(f"Batch results: {self.scenario.name}")

        bar_container = ax.bar([], [], color="steelblue", alpha=0.8)
        tech_line, = ax.plot([], [], color="coral", linewidth=2, label="Tech level")

        def init():
            bar_container[0].set_height(0)
            tech_line.set_data([], [])
            return bar_container, tech_line

        def animate(frame):
            n = frame + 1
            x = np.arange(n)
            heights = pops[:n]
            bars = ax.bar(x, heights, color="steelblue", alpha=0.8)
            for b in bar_container:
                b.remove()
            bar_container.clear()
            bar_container.extend(bars)
            tech_line.set_data(x, techs[:n])
            return list(bar_container) + [tech_line]

        anim = animation.FuncAnimation(
            fig, animate, init_func=init,
            frames=self.batch_count, interval=200, blit=False,
        )
        writer = animation.FFMpegWriter(fps=5)
        anim.save(str(self.output_path), writer=writer)
        plt.close(fig)
        return self.output_path
