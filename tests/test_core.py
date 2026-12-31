"""DeskBoost 核心逻辑单元测试（pytest / unittest 均可运行）."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from deskboost.core import booster, cleaner, organizer, startup, system_info  # noqa: E402
from deskboost.core.utils import human_size, is_linux  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_dirs(tmp_path, monkeypatch):
    """所有测试使用临时数据目录，绝不触碰真实用户目录."""
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    return tmp_path


# --------------------------------------------------------------------------- utils


def test_human_size():
    assert human_size(0) == "0 B"
    assert human_size(512) == "512 B"
    assert human_size(1024) == "1.0 KB"
    assert human_size(1536) == "1.5 KB"
    assert human_size(1024 ** 3) == "1.0 GB"
    assert human_size(None) == "-"
    assert human_size(-5) == "0 B"


def test_system_info_collect():
    report = system_info.collect_system_info()
    assert report.cpu_count >= 1
    assert report.mem_total >= 0
    assert isinstance(report.os_name, str) and report.os_name
    disk = system_info.primary_disk(report)
    if report.disks:
        assert disk is not None
        assert 0 <= disk.percent <= 100


# --------------------------------------------------------------------------- cleaner


def test_scan_path_counts_without_following_symlinks(tmp_path):
    cache = tmp_path / "cache"
    (cache / "sub").mkdir(parents=True)
    (cache / "a.tmp").write_bytes(b"x" * 100)
    (cache / "sub" / "b.tmp").write_bytes(b"y" * 50)
    outside = tmp_path / "outside.bin"
    outside.write_bytes(b"z" * 999)
    try:
        os.symlink(outside, cache / "link.bin")
    except (OSError, NotImplementedError):
        pass
    files, total, error = cleaner.scan_path(cache)
    assert files == 2
    assert total == 150
    assert error == ""


def test_clean_path_deletes_only_old_files_and_symlink(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    old = cache / "old.tmp"
    old.write_bytes(b"a" * 10)
    old_time = time.time() - 7200
    os.utime(old, (old_time, old_time))
    fresh = cache / "fresh.tmp"
    fresh.write_bytes(b"b" * 10)
    outside = tmp_path / "keep.txt"
    outside.write_text("keep")
    link = cache / "link.txt"
    try:
        os.symlink(outside, link)
    except (OSError, NotImplementedError):
        link = None

    stats = cleaner.clean_path(cache, skip_recent_seconds=3600)
    assert stats.removed_files == 1
    assert stats.removed_bytes == 10
    assert not old.exists()
    assert fresh.exists(), "最近修改的文件必须跳过"
    assert cache.is_dir(), "清理不应删除缓存根目录本身"
    assert outside.read_text() == "keep", "符号链接目标绝不能被删除"
    if link is not None:
        assert not link.exists(), "符号链接本身应被删除"


def test_clean_path_refuses_dangerous_paths():
    home = Path.home()
    assert not cleaner.is_safe_clean_path("/")
    assert not cleaner.is_safe_clean_path(home)
    assert not cleaner.is_safe_clean_path(home.resolve().parent)
    with pytest.raises(ValueError):
        cleaner.clean_path("/")


def test_clean_target_and_default_targets():
    targets = cleaner.default_targets()
    assert targets, "至少应有一个默认清理目标"
    for target in targets:
        assert target.key and target.label and target.path
    cache = Path(os.environ["XDG_CACHE_HOME"])
    (cache / "junk").mkdir(parents=True)
    (cache / "junk" / "f.bin").write_bytes(b"0" * 2048)
    old = cache / "junk" / "f.bin"
    past = time.time() - 3600
    os.utime(old, (past, past))
    target = cleaner.CleanTarget("t", "测试缓存", str(cache / "junk"), "")
    scan = cleaner.scan_target(target)
    assert scan.exists and scan.files == 1 and scan.total_bytes == 2048
    result = cleaner.clean_target(target, skip_recent_seconds=60)
    assert result.stats.removed_files == 1
    assert result.stats.removed_bytes == 2048
    assert (cache / "junk").is_dir()


# --------------------------------------------------------------------------- organizer


def test_category_for():
    assert organizer.category_for("report.pdf") == "文档"
    assert organizer.category_for("photo.JPG") == "图片"
    assert organizer.category_for("movie.mkv") == "视频"
    assert organizer.category_for("song.flac") == "音频"
    assert organizer.category_for("archive.7z") == "压缩包"
    assert organizer.category_for("setup.exe") == "安装包"
    assert organizer.category_for("mystery.xyz") == "其他"


def test_plan_organize_and_apply_and_undo(tmp_path):
    folder = tmp_path / "desktop"
    folder.mkdir()
    (folder / "note.txt").write_text("hello")
    (folder / "pic.png").write_bytes(b"png")
    (folder / "blob.xyz").write_bytes(b"?")
    (folder / ".hidden").write_text("secret")
    (folder / "desktop.ini").write_text("skip")
    (folder / "subdir").mkdir()

    plans = organizer.plan_organize(folder)
    names = {p.filename for p in plans}
    assert names == {"note.txt", "pic.png", "blob.xyz"}
    assert organizer.plan_summary(plans) == {"文档": 1, "图片": 1, "其他": 1}

    result = organizer.apply_plan(plans, folder)
    assert result.moved == 3
    assert not result.errors
    assert (folder / "文档" / "note.txt").exists()
    assert (folder / "图片" / "pic.png").exists()
    assert (folder / "其他" / "blob.xyz").exists()
    assert (folder / ".hidden").exists()
    assert (folder / "subdir").is_dir()
    assert Path(result.manifest).exists()

    # 再规划应为空（散落文件都已归位）
    assert organizer.plan_organize(folder) == []

    undo = organizer.undo_last()
    assert undo.restored == 3
    assert not undo.errors
    assert (folder / "note.txt").exists()
    assert (folder / "pic.png").exists()
    assert (folder / "blob.xyz").exists()
    assert not (folder / "文档").exists(), "空的分类文件夹应被清理"
    assert not Path(result.manifest).exists()


def test_plan_avoids_name_conflicts(tmp_path):
    folder = tmp_path / "d"
    folder.mkdir()
    (folder / "a.txt").write_text("new")
    (folder / "文档").mkdir()
    (folder / "文档" / "a.txt").write_text("old")
    plans = organizer.plan_organize(folder)
    assert len(plans) == 1
    assert Path(plans[0].destination).name == "a (1).txt"
    organizer.apply_plan(plans, folder)
    assert (folder / "文档" / "a.txt").read_text() == "old"
    assert (folder / "文档" / "a (1).txt").read_text() == "new"


def test_apply_plan_rejects_paths_outside_directory(tmp_path):
    folder = tmp_path / "d"
    folder.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("x")
    plan = [organizer.MovePlan(source=str(outside), destination=str(folder / "文档" / "outside.txt"), category="文档")]
    result = organizer.apply_plan(plan, folder)
    assert result.moved == 0
    assert result.errors
    assert outside.exists(), "目录外的文件绝不能被移动"


def test_undo_without_history(tmp_path):
    result = organizer.undo_last()
    assert result.restored == 0
    assert result.errors


def test_plan_nonexistent_directory(tmp_path):
    with pytest.raises(NotADirectoryError):
        organizer.plan_organize(tmp_path / "missing")


# --------------------------------------------------------------------------- startup (Linux)


@pytest.mark.skipif(not is_linux(), reason="Linux XDG autostart 专用测试")
def test_linux_startup_toggle_roundtrip():
    autostart = Path(os.environ["XDG_CONFIG_HOME"]) / "autostart"
    autostart.mkdir(parents=True)
    file = autostart / "demo.desktop"
    original = "[Desktop Entry]\nType=Application\nName=Demo App\nExec=/usr/bin/demo --flag\n"
    file.write_text(original, encoding="utf-8")

    items = [e for e in startup.list_startup_items() if e.key == f"xdg:{file}"]
    assert len(items) == 1
    entry = items[0]
    assert entry.name == "Demo App"
    assert entry.command == "/usr/bin/demo --flag"
    assert entry.enabled and entry.can_toggle

    ok, _ = startup.toggle_startup(entry, enable=False)
    assert ok
    text = file.read_text(encoding="utf-8")
    assert "Hidden=true" in text and "X-GNOME-Autostart-enabled=false" in text
    disabled = [e for e in startup.list_startup_items() if e.key == f"xdg:{file}"][0]
    assert not disabled.enabled

    ok, _ = startup.toggle_startup(disabled, enable=True)
    assert ok
    assert file.read_text(encoding="utf-8") == original
    restored = [e for e in startup.list_startup_items() if e.key == f"xdg:{file}"][0]
    assert restored.enabled


# --------------------------------------------------------------------------- booster


def test_protected_processes():
    assert booster.is_protected(1, "systemd")
    assert booster.is_protected(4, "System")
    assert booster.is_protected(1234, "svchost.exe")
    assert booster.is_protected(1234, "explorer.exe")
    assert booster.is_protected(1234, None)
    assert not booster.is_protected(1234, "python.exe")


def test_end_protected_process_refused():
    ok, msg = booster.end_process(1)
    assert not ok
    assert msg


def test_top_processes_and_power():
    procs = booster.top_processes(limit=5)
    assert len(procs) <= 5
    for proc in procs:
        assert proc.pid > 0
        assert proc.memory_mb >= 0
        assert 0 <= proc.cpu_percent <= 100 * max(1, (os.cpu_count() or 1))
    status = booster.power_status()
    assert isinstance(status, str) and status


def test_trim_memory_platform_guard():
    ok, msg = booster.trim_memory()
    if not is_linux() and os.name != "nt":
        assert not ok
    assert isinstance(msg, str) and msg
