from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pygame

from civilisation.config import PROJECT_ROOT


class VideoRecorder:
    def __init__(
        self,
        output_path: str | Path,
        width: int,
        height: int,
        fps: int = 30,
        *,
        use_nvenc: bool = True,
    ):
        self.output_path = Path(output_path)
        if not self.output_path.is_absolute():
            self.output_path = PROJECT_ROOT / self.output_path
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.width = width
        self.height = height
        self.fps = fps
        self._process: subprocess.Popen | None = None
        self._use_nvenc = use_nvenc and shutil.which("ffmpeg") is not None
        self.recording = False

    def start(self) -> None:
        if self.recording:
            return
        if shutil.which("ffmpeg") is None:
            raise RuntimeError("FFmpeg not found on PATH")

        codec = "h264_nvenc" if self._use_nvenc else "libx264"
        cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{self.width}x{self.height}",
            "-r", str(self.fps),
            "-i", "pipe:0",
            "-c:v", codec,
            "-pix_fmt", "yuv420p",
            str(self.output_path),
        ]
        self._process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self.recording = True

    def write_frame(self, surface: pygame.Surface) -> None:
        if not self.recording or self._process is None or self._process.stdin is None:
            return
        frame = pygame.surfarray.array3d(surface)
        frame = frame.transpose([1, 0, 2])
        if frame.shape[0] != self.height or frame.shape[1] != self.width:
            scaled = pygame.transform.smoothscale(surface, (self.width, self.height))
            frame = pygame.surfarray.array3d(scaled).transpose([1, 0, 2])
        self._process.stdin.write(frame.tobytes())

    def stop(self) -> Path:
        if not self.recording or self._process is None:
            return self.output_path
        if self._process.stdin:
            self._process.stdin.close()
        self._process.wait()
        self._process = None
        self.recording = False
        return self.output_path
