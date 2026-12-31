"""安全的缓存 / 临时文件清理.

只清理系统和应用缓存目录；清理前会先扫描并展示，用户可以逐项选择。
遇到正在使用、无权限或符号链接 / 联接点会自动跳过。
"""

from __future__ import annotations

import os
import stat
import time
from dataclasses import dataclass, field
from pathlib import Path

from .utils import is_linux, is_macos, is_windows


@dataclass
class CleanTarget:
    key: str
    label: str
    path: str
    description: str


@dataclass
class ScanResult:
    target: CleanTarget
    exists: bool
    files: int
    total_bytes: int
    error: str = ""

    @property
    def size_text(self) -> str:
        from .utils import human_size

        return human_size(self.total_bytes)


@dataclass
class CleanStats:
    removed_files: int = 0
    removed_bytes: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)


@dataclass
class CleanResult:
    target: CleanTarget
    stats: CleanStats


def default_targets() -> list[CleanTarget]:
    """按操作系统返回默认可清理位置."""
    home = Path.home()
    env = os.environ
    targets: list[CleanTarget] = []
    seen: set[str] = set()

    def add(key: str, label: str, path: str | Path, description: str) -> None:
        text = str(Path(path).expanduser())
        if text in seen:
            return
        seen.add(text)
        targets.append(CleanTarget(key=key, label=label, path=text, description=description))

    if is_windows():
        add("user_temp", "用户临时文件", env.get("TEMP") or home / "AppData" / "Local" / "Temp",
            "程序运行产生的临时文件，可安全清理")
        add("local_temp", "本地临时文件", home / "AppData" / "Local" / "Temp",
            "应用缓存与安装残留临时文件")
        add("inet_cache", "系统网络缓存", home / "AppData" / "Local" / "Microsoft" / "Windows" / "INetCache",
            "旧式网络缓存（IE / 部分系统组件）")
        add("crash_dumps", "崩溃转储", home / "AppData" / "Local" / "CrashDumps",
            "程序崩溃时生成的 dmp 文件")
        add("win_temp", "Windows 临时目录", str(env.get("SystemRoot", r"C:\Windows")) + r"\Temp",
            "系统级临时文件；无权限的文件会自动跳过")
    elif is_macos():
        add("caches", "用户缓存", home / "Library" / "Caches",
            "macOS 应用缓存，正在使用的文件会跳过")
        add("logs", "用户日志", home / "Library" / "Logs",
            "应用日志文件")
    else:
        add("cache", "用户缓存", env.get("XDG_CACHE_HOME") or home / ".cache",
            "Linux 应用缓存目录（~/.cache，含缩略图与 pip 缓存）")
    return targets


def is_safe_clean_path(path: str | Path) -> bool:
    """拒绝根目录、家目录、C:\\Windows 等危险路径."""
    try:
        resolved = Path(path).expanduser().resolve()
    except OSError:
        return False
    if resolved == Path(resolved.anchor):
        return False
    home = Path.home().resolve()
    if resolved == home or resolved == home.parent:
        return False
    if is_windows() and resolved == Path(os.environ.get("SystemRoot", r"C:\Windows")).resolve():
        return False
    return True


def scan_path(path: str | Path) -> tuple[int, int, str]:
    """统计目录下普通文件的个数与总字节数（不跟随符号链接）."""
    root = Path(path).expanduser()
    if not root.exists():
        return 0, 0, ""
    if root.is_file():
        try:
            return 1, int(root.stat().st_size), ""
        except OSError as exc:
            return 0, 0, str(exc)
    files = 0
    total = 0
    errors: list[str] = []
    stack = [str(root)]
    while stack:
        current = stack.pop()
        try:
            entries = list(os.scandir(current))
        except OSError as exc:
            errors.append(str(exc))
            continue
        for entry in entries:
            try:
                if entry.is_symlink() or (hasattr(entry, "is_junction") and entry.is_junction()):
                    continue
                if entry.is_dir(follow_symlinks=False):
                    stack.append(entry.path)
                elif entry.is_file(follow_symlinks=False):
                    files += 1
                    total += entry.stat(follow_symlinks=False).st_size
            except OSError:
                continue
    return files, total, "; ".join(errors[:3])


def scan_target(target: CleanTarget) -> ScanResult:
    exists = Path(target.path).exists()
    if not exists:
        return ScanResult(target=target, exists=False, files=0, total_bytes=0)
    files, total, error = scan_path(target.path)
    return ScanResult(target=target, exists=True, files=files, total_bytes=total, error=error)


def _purge(path: str, skip_recent_seconds: float, now: float) -> CleanStats:
    """递归删除一个条目并统计；符号链接只删除链接本身."""
    stats = CleanStats()
    try:
        st = os.lstat(path)
    except OSError as exc:
        stats.skipped += 1
        stats.errors.append(str(exc))
        return stats

    if stat.S_ISLNK(st.st_mode):
        try:
            os.unlink(path)
        except OSError as exc:
            stats.skipped += 1
            stats.errors.append(str(exc))
        return stats

    if stat.S_ISREG(st.st_mode):
        if skip_recent_seconds > 0 and now - st.st_mtime < skip_recent_seconds:
            stats.skipped += 1
            return stats
        try:
            os.remove(path)
            stats.removed_files += 1
            stats.removed_bytes += int(st.st_size)
        except OSError as exc:
            stats.skipped += 1
            stats.errors.append(str(exc))
        return stats

    if stat.S_ISDIR(st.st_mode):
        try:
            entries = list(os.scandir(path))
        except OSError as exc:
            stats.skipped += 1
            stats.errors.append(str(exc))
            return stats
        for entry in entries:
            child = _purge(entry.path, skip_recent_seconds, now)
            stats.removed_files += child.removed_files
            stats.removed_bytes += child.removed_bytes
            stats.skipped += child.skipped
            stats.errors.extend(child.errors)
        try:
            os.rmdir(path)
        except OSError as exc:
            # 目录里还有被跳过的文件，保留目录
            stats.skipped += 1
            if len(stats.errors) < 30:
                stats.errors.append(str(exc))
        return stats

    # 设备文件、FIFO、socket 等一律跳过
    stats.skipped += 1
    return stats


def clean_path(path: str | Path, skip_recent_seconds: float = 0.0) -> CleanStats:
    """清理目录内容（不删除目录本身），返回统计."""
    root = Path(path).expanduser()
    total = CleanStats()
    if not root.exists():
        return total
    if not is_safe_clean_path(root):
        raise ValueError(f"拒绝清理危险路径: {root}")
    if root.is_file():
        try:
            size = root.stat().st_size
            root.unlink()
            total.removed_files = 1
            total.removed_bytes = int(size)
        except OSError as exc:
            total.skipped = 1
            total.errors.append(str(exc))
        return total
    if not root.is_dir():
        return total
    now = time.time()
    try:
        entries = list(os.scandir(root))
    except OSError as exc:
        total.skipped = 1
        total.errors.append(str(exc))
        return total
    for entry in entries:
        child = _purge(entry.path, skip_recent_seconds, now)
        total.removed_files += child.removed_files
        total.removed_bytes += child.removed_bytes
        total.skipped += child.skipped
        total.errors.extend(child.errors)
    return total


def clean_target(target: CleanTarget, skip_recent_seconds: float = 60.0) -> CleanResult:
    stats = clean_path(target.path, skip_recent_seconds=skip_recent_seconds)
    return CleanResult(target=target, stats=stats)
