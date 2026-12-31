"""GUI 冒烟测试：只在有图形显示（DISPLAY）时运行。"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

try:  # 某些无头 CI 环境可能没有编译 Tk
    import tkinter  # noqa: F401

    TK_AVAILABLE = True
except Exception:  # pragma: no cover
    TK_AVAILABLE = False

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY") or not TK_AVAILABLE,
    reason="无图形显示或缺少 Tkinter，跳过 GUI 测试",
)


@pytest.fixture(autouse=True)
def isolated_dirs(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    return tmp_path


def pump(app, seconds: float) -> None:
    deadline = time.time() + seconds
    while time.time() < deadline:
        app.update()
        time.sleep(0.02)


def test_app_launches_and_scans(tmp_path):
    (tmp_path / "cache" / "x").mkdir(parents=True)
    (tmp_path / "cache" / "x" / "old.tmp").write_bytes(b"a" * 512)
    old = tmp_path / "cache" / "x" / "old.tmp"
    os.utime(old, (time.time() - 4000, time.time() - 4000))

    from deskboost.app import DeskBoostApp

    app = DeskBoostApp()
    try:
        pump(app, 0.8)
        assert app.notebook.index("end") == 3
        assert len(app.process_tree.get_children()) > 0

        app.start_scan()
        deadline = time.time() + 8
        while time.time() < deadline:
            app.update()
            if str(app.scan_btn["state"]) == "normal" and app.clean_tree.get_children():
                break
            time.sleep(0.03)
        assert app.clean_tree.get_children(), "扫描结果应出现在列表中"
        values = [app.clean_tree.item(i, "values") for i in app.clean_tree.get_children()]
        assert any(int(v[2]) >= 1 for v in values)
    finally:
        app.destroy()


def test_app_organize_preview(tmp_path):
    folder = tmp_path / "desk"
    folder.mkdir()
    (folder / "a.txt").write_text("a")
    (folder / "b.png").write_bytes(b"b")
    (folder / "c.zip").write_bytes(b"c")

    from deskboost.app import DeskBoostApp

    app = DeskBoostApp()
    try:
        app.folder_var.set(str(folder))
        app.preview_organize()
        rows = [app.organize_tree.item(i, "values") for i in app.organize_tree.get_children()]
        assert len(rows) == 3
        assert {row[1] for row in rows} == {"文档", "图片", "压缩包"}
    finally:
        app.destroy()
