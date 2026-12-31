"""桌面文件分类整理，支持一键撤销."""

from __future__ import annotations

import json
import os
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from .utils import data_dir

# 分类顺序即文件夹创建顺序
CATEGORIES: list[tuple[str, set[str]]] = [
    ("文档", {".doc", ".docx", ".pdf", ".txt", ".md", ".xls", ".xlsx", ".ppt", ".pptx",
             ".csv", ".rtf", ".odt", ".ods", ".odp", ".epub", ".mobi"}),
    ("图片", {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".ico", ".tif",
             ".tiff", ".heic", ".psd", ".raw", ".cr2", ".nef"}),
    ("视频", {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".ts",
             ".mpg", ".mpeg", ".rmvb"}),
    ("音频", {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma", ".ape"}),
    ("压缩包", {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso", ".cab"}),
    ("安装包", {".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".apk", ".appimage"}),
]
OTHER = "其他"
CATEGORY_FOLDER_NAMES = {name for name, _ in CATEGORIES} | {OTHER}
SKIP_NAMES = {"desktop.ini", "thumbs.db", ".ds_store"}


@dataclass
class MovePlan:
    source: str
    destination: str
    category: str

    @property
    def filename(self) -> str:
        return Path(self.source).name


@dataclass
class OrganizeResult:
    moved: int = 0
    errors: list[str] = field(default_factory=list)
    manifest: str = ""


@dataclass
class UndoResult:
    restored: int = 0
    errors: list[str] = field(default_factory=list)
    manifest: str = ""


def category_for(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    for name, extensions in CATEGORIES:
        if suffix in extensions:
            return name
    return OTHER


def plan_organize(directory: str | Path) -> list[MovePlan]:
    """为目录生成整理方案（不实际移动文件）."""
    base = Path(directory).expanduser()
    if not base.is_dir():
        raise NotADirectoryError(f"不是文件夹: {base}")
    plans: list[MovePlan] = []
    used: set[str] = set()
    try:
        entries = sorted(os.scandir(base), key=lambda e: e.name.casefold())
    except OSError:
        raise
    for entry in entries:
        try:
            if not entry.is_file(follow_symlinks=False):
                continue
        except OSError:
            continue
        name = entry.name
        if name.startswith(".") or name.casefold() in SKIP_NAMES:
            continue
        category = category_for(name)
        folder = base / category
        stem, suffix = os.path.splitext(name)
        candidate = folder / name
        index = 1
        while candidate.exists() or str(candidate).casefold() in used:
            candidate = folder / f"{stem} ({index}){suffix}"
            index += 1
        used.add(str(candidate).casefold())
        plans.append(MovePlan(source=str(entry.path), destination=str(candidate), category=category))
    return plans


def plan_summary(plans: list[MovePlan]) -> dict[str, int]:
    summary: dict[str, int] = {}
    for item in plans:
        summary[item.category] = summary.get(item.category, 0) + 1
    return summary


def _undo_dir() -> Path:
    path = data_dir() / "organizer_undo"
    path.mkdir(parents=True, exist_ok=True)
    return path


def apply_plan(plan: list[MovePlan], directory: str | Path) -> OrganizeResult:
    """执行整理方案，并写入撤销清单."""
    base = Path(directory).expanduser().resolve()
    result = OrganizeResult()
    moves: list[dict[str, str]] = []

    for item in plan:
        source = Path(item.source)
        destination = Path(item.destination)
        try:
            source.resolve().relative_to(base)
        except (ValueError, OSError):
            result.errors.append(f"跳过目录外路径: {source}")
            continue
        if not source.is_file():
            result.errors.append(f"文件已不存在: {source.name}")
            continue
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                stem, suffix = os.path.splitext(destination.name)
                index = 1
                while destination.exists():
                    destination = destination.with_name(f"{stem} ({index}){suffix}")
                    index += 1
            shutil.move(str(source), str(destination))
            moves.append({"from": str(source), "to": str(destination)})
        except OSError as exc:
            result.errors.append(f"{source.name}: {exc}")

    result.moved = len(moves)
    if moves:
        manifest = _undo_dir() / (time.strftime("%Y%m%d-%H%M%S") + f"-{os.getpid()}.json")
        payload = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "directory": str(base), "moves": moves}
        manifest.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        result.manifest = str(manifest)
    return result


def undo_last() -> UndoResult:
    """撤销最近一次整理."""
    result = UndoResult()
    manifests = sorted(_undo_dir().glob("*.json"), reverse=True)
    if not manifests:
        result.errors.append("没有可撤销的整理记录")
        return result
    latest = manifests[0]
    try:
        payload = json.loads(latest.read_text(encoding="utf-8"))
        moves = payload.get("moves", [])
    except (OSError, ValueError) as exc:
        result.errors.append(f"撤销记录损坏: {exc}")
        return result

    parents: set[Path] = set()
    for move in reversed(moves):
        source = Path(move["from"])
        destination = Path(move["to"])
        if not destination.exists():
            result.errors.append(f"文件已不在整理位置: {destination.name}")
            continue
        try:
            source.parent.mkdir(parents=True, exist_ok=True)
            if source.exists():
                stem, suffix = os.path.splitext(source.name)
                index = 1
                while source.exists():
                    source = source.with_name(f"{stem} (恢复{index}){suffix}")
                    index += 1
            shutil.move(str(destination), str(source))
            result.restored += 1
            parents.add(destination.parent)
        except OSError as exc:
            result.errors.append(f"{destination.name}: {exc}")

    # 清理空的分类文件夹
    for parent in parents:
        try:
            parent.rmdir()
        except OSError:
            pass

    result.manifest = str(latest)
    if result.restored > 0 and not result.errors:
        try:
            latest.unlink()
        except OSError:
            pass
    elif result.restored > 0:
        # 部分成功：保留失败项供下次继续
        remaining = []
        for move in moves:
            dst = Path(move["to"])
            if dst.exists():
                remaining.append(move)
        if remaining:
            latest.write_text(json.dumps({**payload, "moves": remaining}, ensure_ascii=False, indent=2), encoding="utf-8")
        else:
            try:
                latest.unlink()
            except OSError:
                pass
    return result
