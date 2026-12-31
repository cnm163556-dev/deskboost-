"""开机启动项查看与启停（禁用时先备份，可恢复）."""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from .utils import data_dir, is_linux, is_macos, is_windows


@dataclass
class StartupEntry:
    key: str
    name: str
    command: str
    source: str
    enabled: bool = True
    can_toggle: bool = True


def _backup_file() -> Path:
    return data_dir() / "startup_backup.json"


def _load_backup() -> dict:
    path = _backup_file()
    if not path.exists():
        return {"registry": {}, "files": {}, "xdg": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in ("registry", "files", "xdg"):
            data.setdefault(key, {})
        return data
    except (OSError, ValueError):
        return {"registry": {}, "files": {}, "xdg": {}}


def _save_backup(data: dict) -> None:
    try:
        _backup_file().write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


# --------------------------------------------------------------------------- Windows


def _list_windows() -> list[StartupEntry]:
    import winreg

    items: list[StartupEntry] = []
    run_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    for hive_name, root in (("HKCU", winreg.HKEY_CURRENT_USER), ("HKLM", winreg.HKEY_LOCAL_MACHINE)):
        try:
            with winreg.OpenKey(root, run_path, 0, winreg.KEY_READ) as key:
                index = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, index)
                    except OSError:
                        break
                    index += 1
                    items.append(
                        StartupEntry(
                            key=f"reg:{hive_name}:{name}",
                            name=name,
                            command=str(value),
                            source=f"注册表 Run ({hive_name})",
                            enabled=True,
                            can_toggle=(hive_name == "HKCU"),
                        )
                    )
        except OSError:
            continue

    backup = _load_backup()
    for key, record in backup.get("registry", {}).items():
        items.append(
            StartupEntry(
                key=key,
                name=record.get("name", key),
                command=record.get("value", ""),
                source=f"注册表 Run ({record.get('hive', 'HKCU')}) · 已禁用",
                enabled=False,
                can_toggle=(record.get("hive", "HKCU") == "HKCU"),
            )
        )

    folders = [
        ("当前用户启动文件夹", Path(os.environ.get("APPDATA", str(Path.home()))) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"),
        ("所有用户启动文件夹", Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"),
    ]
    for label, folder in folders:
        if not folder.is_dir():
            continue
        try:
            for entry in sorted(folder.iterdir(), key=lambda p: p.name.casefold()):
                if entry.name.casefold() == "desktop.ini":
                    continue
                items.append(
                    StartupEntry(
                        key=f"file:{entry}",
                        name=entry.stem,
                        command=str(entry),
                        source=label,
                        enabled=True,
                        can_toggle=(label.startswith("当前用户")),
                    )
                )
        except OSError:
            continue

    for key, record in backup.get("files", {}).items():
        items.append(
            StartupEntry(
                key=key,
                name=Path(record.get("orig", key)).stem,
                command=record.get("orig", ""),
                source="启动文件夹 · 已禁用",
                enabled=False,
                can_toggle=True,
            )
        )
    return items


def _toggle_windows(entry: StartupEntry, enable: bool) -> tuple[bool, str]:
    import winreg

    backup = _load_backup()
    if entry.key.startswith("reg:"):
        _, hive_name, name = entry.key.split(":", 2)
        if hive_name != "HKCU":
            return False, "所有用户的启动项需要管理员权限，未修改"
        run_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_path, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
                if enable:
                    record = backup["registry"].get(entry.key)
                    if not record:
                        return False, "找不到备份记录"
                    winreg.SetValueEx(key, name, 0, winreg.REG_SZ, record.get("value", ""))
                    backup["registry"].pop(entry.key, None)
                else:
                    try:
                        value, _ = winreg.QueryValueEx(key, name)
                    except FileNotFoundError:
                        return False, "启动项已不存在"
                    winreg.DeleteValue(key, name)
                    backup["registry"][entry.key] = {"hive": hive_name, "name": name, "value": str(value)}
            _save_backup(backup)
            return True, "已恢复启动项" if enable else "已禁用启动项（已备份）"
        except PermissionError:
            return False, "权限不足，未修改"
        except OSError as exc:
            return False, str(exc)

    if entry.key.startswith("file:"):
        original = Path(entry.key[5:])
        if enable:
            record = backup["files"].pop(entry.key, None)
            if not record:
                return False, "找不到备份文件"
            source = Path(record["backup"])
            if not source.exists():
                return False, "备份文件已丢失"
            try:
                original.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(source), str(original))
                _save_backup(backup)
                return True, "已恢复启动项"
            except OSError as exc:
                return False, str(exc)
        if not original.exists():
            return False, "启动项文件已不存在"
        backup_dir = data_dir() / "startup_files_backup"
        backup_dir.mkdir(parents=True, exist_ok=True)
        target = backup_dir / original.name
        index = 1
        while target.exists():
            target = backup_dir / f"{original.stem} ({index}){original.suffix}"
            index += 1
        try:
            shutil.move(str(original), str(target))
            backup["files"][entry.key] = {"orig": str(original), "backup": str(target)}
            _save_backup(backup)
            return True, "已禁用启动项（已备份）"
        except OSError as exc:
            return False, str(exc)
    return False, "未知的启动项类型"


# --------------------------------------------------------------------------- Linux


def _parse_desktop(path: Path) -> dict:
    info = {"name": "", "exec": "", "hidden": False}
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return info
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("Name=") and not info["name"]:
            info["name"] = stripped[5:].strip()
        elif stripped.startswith("Exec=") and not info["exec"]:
            info["exec"] = stripped[5:].strip()
        elif stripped in {"Hidden=true", "Hidden=True", "X-GNOME-Autostart-enabled=false", "X-GNOME-Autostart-enabled=False"}:
            info["hidden"] = True
    return info


def _list_linux() -> list[StartupEntry]:
    items: list[StartupEntry] = []
    directories = [
        (Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "autostart", True, "用户自启动"),
        (Path("/etc/xdg/autostart"), False, "系统自启动"),
    ]
    for directory, editable, label in directories:
        if not directory.is_dir():
            continue
        try:
            for file in sorted(directory.glob("*.desktop")):
                info = _parse_desktop(file)
                items.append(
                    StartupEntry(
                        key=f"xdg:{file}",
                        name=info["name"] or file.stem,
                        command=info["exec"],
                        source=f"XDG 自启动（{label}）",
                        enabled=not info["hidden"],
                        can_toggle=editable,
                    )
                )
        except OSError:
            continue
    return items


def _toggle_linux(entry: StartupEntry, enable: bool) -> tuple[bool, str]:
    if not entry.can_toggle:
        return False, "系统级自启动项需要管理员权限，未修改"
    file = Path(entry.key[4:])
    if not file.exists():
        return False, "启动项文件已不存在"
    backup = _load_backup()
    try:
        text = file.read_text(encoding="utf-8", errors="replace")
        if enable:
            original = backup["xdg"].pop(entry.key, None)
            if original is not None:
                file.write_text(original, encoding="utf-8")
            else:
                lines = [ln for ln in text.splitlines() if not ln.strip().startswith(("Hidden=", "X-GNOME-Autostart-enabled="))]
                file.write_text("\n".join(lines) + "\n", encoding="utf-8")
            _save_backup(backup)
            return True, "已恢复自启动项"
        backup["xdg"].setdefault(entry.key, text)
        lines = [ln for ln in text.splitlines() if not ln.strip().startswith(("Hidden=", "X-GNOME-Autostart-enabled="))]
        lines += ["Hidden=true", "X-GNOME-Autostart-enabled=false"]
        file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        _save_backup(backup)
        return True, "已禁用自启动项"
    except OSError as exc:
        return False, str(exc)


# --------------------------------------------------------------------------- macOS


def _list_macos() -> list[StartupEntry]:
    items: list[StartupEntry] = []
    directories = [
        (Path.home() / "Library" / "LaunchAgents", "用户 LaunchAgents"),
        (Path("/Library/LaunchAgents"), "全局 LaunchAgents"),
    ]
    seen: set[str] = set()
    for directory, label in directories:
        if not directory.is_dir():
            continue
        try:
            for file in sorted(directory.glob("*.plist")):
                if str(file) in seen:
                    continue
                seen.add(str(file))
                items.append(
                    StartupEntry(
                        key=f"launch:{file}",
                        name=file.stem,
                        command=str(file),
                        source=label,
                        enabled=True,
                        can_toggle=False,
                    )
                )
        except OSError:
            continue
    return items


# --------------------------------------------------------------------------- 对外接口


def list_startup_items() -> list[StartupEntry]:
    if is_windows():
        return _list_windows()
    if is_linux():
        return _list_linux()
    if is_macos():
        return _list_macos()
    return []


def toggle_startup(entry: StartupEntry, enable: bool) -> tuple[bool, str]:
    if is_windows():
        return _toggle_windows(entry, enable)
    if is_linux():
        return _toggle_linux(entry, enable)
    return False, "当前系统暂不支持一键启停，请手动在系统设置中调整"
