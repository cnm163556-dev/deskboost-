#!/usr/bin/env python3
"""在虚拟显示上启动 DeskBoost 并截取 README 所需的界面截图（开发/发布用）。

用法（Linux，需要 Xvfb、ImageMagick 的 import）：
    Xvfb :98 -screen 0 1600x1000x24 &
    DISPLAY=:98 python3 scripts/make_screenshots.py

脚本使用临时目录作为演示数据，不会碰真实用户的缓存或桌面。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def pump(app, seconds: float = 0.4) -> None:
    deadline = time.time() + seconds
    while time.time() < deadline:
        app.update()
        time.sleep(0.02)


def wait_until(app, predicate, timeout: float = 10.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        app.update()
        if predicate():
            return True
        time.sleep(0.03)
    return False


def capture(app, target: Path) -> None:
    app.update()
    wid = app.winfo_id()
    subprocess.run(["import", "-window", str(wid), str(target)], check=True)
    print("saved", target.relative_to(ROOT), target.stat().st_size)


def build_demo_dirs(base: Path) -> Path:
    # 1) 演示缓存目录
    cache = base / "cache"
    for rel, size in [
        ("pip/http/response.bin", 22 * 1024 * 1024),
        ("thumbnails/thumb-01.png", 3 * 1024 * 1024),
        ("chromium/cache/data_1", 9 * 1024 * 1024),
        ("node/old-package.tgz", 5 * 1024 * 1024),
    ]:
        file = cache / rel
        file.parent.mkdir(parents=True, exist_ok=True)
        with open(file, "wb") as handle:
            handle.truncate(size)
        old = time.time() - 7200
        os.utime(file, (old, old))

    # 2) 演示开机启动项
    autostart = base / "config" / "autostart"
    autostart.mkdir(parents=True, exist_ok=True)
    entries = [
        ("cloud-sync.desktop", "云盘同步助手", "/opt/cloudsync/bin/cloudsync --autostart"),
        ("game-booster.desktop", "GameTurbo 游戏加速", "/opt/gameturbo/booster --minimized"),
        ("ime-helper.desktop", "输入法云候选", "/usr/bin/ime-helper --daemon"),
    ]
    for filename, name, command in entries:
        (autostart / filename).write_text(
            f"[Desktop Entry]\nType=Application\nName={name}\nExec={command}\n",
            encoding="utf-8",
        )

    # 3) 演示待整理桌面文件
    desktop = base / "Desktop"
    desktop.mkdir(parents=True, exist_ok=True)
    files = {
        "项目周报-第52周.docx": 180_000,
        "年度预算表.xlsx": 96_000,
        "合同扫描件.pdf": 2_400_000,
        "会议纪要.txt": 12_000,
        "屏幕截图 2026-12-30.png": 1_800_000,
        "产品设计稿.fig": 6_500_000,
        "旅行照片-01.jpg": 4_100_000,
        "演示录屏.mp4": 92_000_000,
        "背景音乐.mp3": 8_200_000,
        "素材打包.zip": 33_000_000,
        "DeskBoost-Setup.exe": 18_500_000,
        "未知格式文件.xyz": 4_096,
    }
    for name, size in files.items():
        with open(desktop / name, "wb") as handle:
            handle.truncate(size)
    (desktop / "旧项目（文件夹）").mkdir(exist_ok=True)
    return desktop


def main() -> None:
    if not os.environ.get("DISPLAY"):
        raise SystemExit("需要在图形显示下运行（例如 DISPLAY=:98）")

    base = Path(tempfile.mkdtemp(prefix="deskboost-shot-"))
    desktop = build_demo_dirs(base)
    os.environ["XDG_CACHE_HOME"] = str(base / "cache")
    os.environ["XDG_CONFIG_HOME"] = str(base / "config")
    os.environ["XDG_STATE_HOME"] = str(base / "state")

    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)

    from deskboost.app import DeskBoostApp

    app = DeskBoostApp()
    app.geometry("1180x880+20+20")
    try:
        pump(app, 1.0)
        app.start_scan()
        wait_until(app, lambda: str(app.scan_btn["state"]) == "normal" and bool(app.clean_tree.get_children()))
        pump(app, 0.4)
        app.notebook.select(app.tab_clean)
        pump(app, 0.4)
        capture(app, docs / "screenshot-clean.png")

        app.folder_var.set(str(desktop))
        app.preview_organize()
        app.notebook.select(app.tab_organize)
        pump(app, 0.4)
        capture(app, docs / "screenshot-organize.png")

        app.notebook.select(app.tab_boost)
        app.refresh_processes()
        pump(app, 0.5)
        capture(app, docs / "screenshot-boost.png")
    finally:
        app.destroy()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    main()
