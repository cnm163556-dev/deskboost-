"""平台与通用小工具."""

from __future__ import annotations

import os
import platform
import subprocess
import sys
from pathlib import Path


def is_windows() -> bool:
    return platform.system() == "Windows"


def is_macos() -> bool:
    return platform.system() == "Darwin"


def is_linux() -> bool:
    return platform.system() == "Linux"


def human_size(size: float | int | None) -> str:
    """把字节数格式化为易读的大小."""
    if size is None:
        return "-"
    value = float(max(0, size))
    units = ["B", "KB", "MB", "GB", "TB"]
    index = 0
    while value >= 1024 and index < len(units) - 1:
        value /= 1024.0
        index += 1
    if index == 0:
        return f"{int(value)} {units[index]}"
    return f"{value:.1f} {units[index]}"


def data_dir() -> Path:
    """DeskBoost 自己的数据目录（启动项备份、整理撤销记录等）."""
    if is_windows():
        base = os.environ.get("APPDATA")
        path = Path(base) / "DeskBoost" if base else Path.home() / ".deskboost"
    elif is_macos():
        path = Path.home() / "Library" / "Application Support" / "DeskBoost"
    else:
        state_home = os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local" / "state"))
        path = Path(state_home) / "deskboost"
    path.mkdir(parents=True, exist_ok=True)
    return path


def run_command(args: list[str], timeout: int = 15) -> tuple[int, str]:
    """运行外部命令，返回 (returncode, stdout+stderr)."""
    kwargs: dict = {}
    if is_windows():
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        completed = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            errors="replace",
            **kwargs,
        )
        return completed.returncode, (completed.stdout or "") + (completed.stderr or "")
    except (OSError, subprocess.SubprocessError) as exc:
        return -1, str(exc)


def resource_path(relative: str) -> str:
    """查找随包发布的资源：兼容源码运行和 PyInstaller 打包."""
    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir:
        candidate = Path(bundle_dir) / relative
        if candidate.exists():
            return str(candidate)
    here = Path(__file__).resolve()
    for parent in (here.parents[2], here.parents[1], Path.cwd()):
        candidate = parent / relative
        if candidate.exists():
            return str(candidate)
    return relative
