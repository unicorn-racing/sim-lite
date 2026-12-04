import os
import sys

# Rendering needs an OpenGL context; on Linux without a display use EGL (before mujoco is imported).
if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
    os.environ.setdefault("MUJOCO_GL", "egl")
