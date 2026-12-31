"""RTX 5060 hardware render profiles and Blender runtime resolution helpers."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

DEFAULT_BLENDER_PATH = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"

RENDER_PROFILES: dict[str, dict[str, Any]] = {
    "preview": {
        "width": 1280,
        "height": 720,
        "fps": 24,
        "engine": "BLENDER_EEVEE",
        "samples": 16,
        "max_vram_gb": 1.8,
        "target_render_sec": "12-25",
    },
    "cinematic": {
        "width": 1920,
        "height": 1080,
        "fps": 24,
        "engine": "BLENDER_EEVEE",
        "samples": 32,
        "max_vram_gb": 2.5,
        "target_render_sec": "25-50",
    },
    "ultra_cycles": {
        "width": 1920,
        "height": 1080,
        "fps": 24,
        "engine": "CYCLES",
        "device": "OPTIX",
        "denoiser": "OPTIX",
        "samples": 32,
        "adaptive_sampling": True,
        "adaptive_threshold": 0.05,
        "use_persistent_data": True,
        "max_vram_gb": 3.8,
        "target_render_sec": "60-120",
    },
}


def get_profile_config(profile: str) -> dict[str, Any]:
    """Return a copy of the hardware config for a supported render profile."""
    if profile not in RENDER_PROFILES:
        valid = ", ".join(RENDER_PROFILES)
        raise ValueError(f"Unsupported render profile '{profile}'. Expected one of: {valid}")
    return dict(RENDER_PROFILES[profile])


def resolve_blender_bin() -> str | None:
    """Resolve local Blender executable path without importing bpy."""
    if "BLENDER_BIN_PATH" in os.environ:
        env_path = os.environ["BLENDER_BIN_PATH"].strip()
        if not env_path:
            return None
        candidate = Path(env_path)
        return str(candidate) if candidate.is_file() else None

    if sys.platform == "win32" and Path(DEFAULT_BLENDER_PATH).is_file():
        return DEFAULT_BLENDER_PATH
    return shutil.which("blender")


def resolve_worker_config() -> tuple[str, str]:
    """Return normalized (BLENDER_WORKER_URL, BLENDER_WORKER_SECRET)."""
    url = os.getenv("BLENDER_WORKER_URL", "").strip().rstrip("/")
    secret = os.getenv("BLENDER_WORKER_SECRET", "").strip()
    return url, secret


def get_cpu_thread_cap() -> int:
    """Cap Blender render threads at <=60% of logical cores (min 2)."""
    cores = os.cpu_count() or 4
    return max(2, cores // 2)


def get_windows_creation_flags() -> int:
    """Return BELOW_NORMAL_PRIORITY_CLASS | CREATE_NO_WINDOW on Windows."""
    if sys.platform == "win32":
        priority = int(getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0x00004000))
        no_window = int(getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000))
        return priority | no_window
    return 0
