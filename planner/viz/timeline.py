# planner/viz/timeline.py
from __future__ import annotations
import os
import shutil
import subprocess
from typing import Any, List

from .render import render as render_ppm

class TimelineWriter:
    def __init__(self, out_dir: str):
        self.out_dir = out_dir
        os.makedirs(self.out_dir, exist_ok=True)
        self.counter = 0
        self.frames: List[str] = []

    def add_frame(self, plan: Any, env: Any, fields: Any, background: str = "biome"):
        fn = os.path.join(self.out_dir, f"frame_{self.counter:04d}.ppm")
        render_ppm(plan, env, fn, show_influence=True, fields=fields, background=background)
        self.frames.append(fn)
        self.counter += 1

    def finalize(self, out_video: str | None = None, fps: int = 6, make_gif: bool = False):
        if not self.frames:
            return

        # Detect ffmpeg on PATH
        ffmpeg = shutil.which("ffmpeg")
        if out_video is None:
            out_video = os.path.join(self.out_dir, "timeline.gif" if make_gif else "timeline.mp4")

        if ffmpeg:
            # Create a temporary concat list in case we need it
            list_path = os.path.join(self.out_dir, "frames.txt")
            with open(list_path, "w", encoding="utf-8") as f:
                for fn in self.frames:
                    # For safety with special chars
                    f.write(f"file '{os.path.basename(fn)}'\n")

            # ffmpeg prefers sequentially named frames; we already have that.
            # Build command: rely on image2 demuxer and pattern.
            pattern = os.path.join(self.out_dir, "frame_%04d.ppm")
            if make_gif:
                cmd = [
                    ffmpeg,
                    "-y",
                    "-framerate", str(int(fps)),
                    "-i", pattern,
                    "-vf", "palettegen=stats_mode=full",
                    os.path.join(self.out_dir, "palette.png"),
                ]
                try:
                    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except Exception:
                    pass  # fall through to single-pass GIF if palette step fails

                cmd = [
                    ffmpeg,
                    "-y",
                    "-framerate", str(int(fps)),
                    "-i", pattern,
                    "-i", os.path.join(self.out_dir, "palette.png"),
                    "-lavfi", "paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle",
                    "-loop", "0",
                    out_video,
                ]
            else:
                cmd = [
                    ffmpeg,
                    "-y",
                    "-framerate", str(int(fps)),
                    "-i", pattern,
                    "-c:v", "libx264",
                    "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart",
                    out_video,
                ]

            try:
                subprocess.run(cmd, check=True)
                return
            except Exception:
                pass

        helper = os.path.join(self.out_dir, "STITCH_HELP.txt")
        pattern = "frame_%04d.ppm"
        with open(helper, "w", encoding="utf-8") as f:
            f.write("# Frames written as sequential PPMs in this folder.\n")
            f.write("# Install ffmpeg (https://ffmpeg.org/) and run one of the commands below from this directory.\n\n")
            f.write(f"# MP4 (recommended):\n")
            f.write(f'ffmpeg -y -framerate {int(fps)} -i {pattern} -c:v libx264 -pix_fmt yuv420p -movflags +faststart timeline.mp4\n\n')
            f.write(f"# GIF (bigger file, fewer colors):\n")
            f.write(f'ffmpeg -y -framerate {int(fps)} -i {pattern} -vf "palettegen=stats_mode=full" palette.png\n')
            f.write(f'ffmpeg -y -framerate {int(fps)} -i {pattern} -i palette.png -lavfi "paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle" -loop 0 timeline.gif\n\n')
            f.write("# ImageMagick alternative (if installed):\n")
            f.write(f'convert -delay {int(1000/max(1,fps))} -loop 0 frame_*.ppm timeline.gif\n')

        return
