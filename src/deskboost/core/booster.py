"""性能加速：进程查看 / 安全结束进程 / 电源模式 / 内存工作集释放."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .utils import is_linux, is_macos, is_windows, run_command

try:
    import psutil
except Exception:  # pragma: no cover
    psutil = None

# 系统关键进程：禁止一键结束
PROTECTED_NAMES = {
    "system", "system idle process", "registry", "memory compression",
    "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe", "lsass.exe",
    "svchost.exe", "explorer.exe", "dwm.exe", "fontdrvhost.exe", "sihost.exe", "ctfmon.exe",
    "taskhostw.exe", "startmenuexperiencehost.exe", "searchhost.exe", "shellexperiencehost.exe",
    "runtimebroker.exe", "msmpeng.exe", "securityhealthservice.exe", "lsaiso.exe",
    "init", "systemd", "kthreadd", "xorg", "xwayland", "gnome-shell", "kwin_x11", "kwin_wayland",
    "plasmashell", "dockerd", "containerd", "sshd", "dbus-daemon", "pulseaudio", "pipewire",
    "networkmanager", "gdm", "gdm3", "sddm", "lightdm", "loginwindow", "launchd",
    "windowserver", "finder", "dock",
}


@dataclass
class ProcessInfo:
    pid: int
    name: str
    memory_mb: float
    cpu_percent: float
    protected: bool


def is_protected(pid: int, name: str | None) -> bool:
    if pid <= 4:
        return True
    if not name:
        return True
    return name.casefold() in PROTECTED_NAMES


def top_processes(limit: int = 30) -> list[ProcessInfo]:
    """按内存占用返回进程列表."""
    if psutil is None:
        return []
    items: list[ProcessInfo] = []
    for proc in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            info = proc.info
            pid = int(info["pid"])
            name = info.get("name") or f"PID {pid}"
            memory_info = info.get("memory_info")
            memory_mb = round(memory_info.rss / 1024 / 1024, 1) if memory_info else 0.0
            try:
                cpu = float(proc.cpu_percent(interval=None))
            except Exception:
                cpu = 0.0
            items.append(
                ProcessInfo(
                    pid=pid,
                    name=name,
                    memory_mb=memory_mb,
                    cpu_percent=round(cpu, 1),
                    protected=is_protected(pid, name),
                )
            )
        except Exception:
            continue
    items.sort(key=lambda item: item.memory_mb, reverse=True)
    return items[:limit]


def end_process(pid: int) -> tuple[bool, str]:
    """结束指定进程，关键进程会被拒绝."""
    if psutil is None:
        return False, "缺少 psutil 组件，无法结束进程"
    try:
        proc = psutil.Process(pid)
        name = proc.name()
    except Exception as exc:
        return False, str(exc)
    if is_protected(pid, name):
        return False, f"{name} 是系统关键进程，已保护"
    try:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except psutil.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2)
    except Exception as exc:
        return False, f"结束 {name} 失败: {exc}"
    return True, f"已结束 {name} (PID {pid})"


def power_status() -> str:
    """返回当前电源模式名称."""
    if is_windows():
        rc, out = run_command(["powercfg", "/getactivescheme"])
        if rc == 0:
            match = re.search(r"\((.*?)\)", out)
            if match:
                return match.group(1).strip()
            lines = [line.strip() for line in out.splitlines() if line.strip()]
            if lines:
                return lines[-1][:60]
        return "未知"
    if is_linux():
        rc, out = run_command(["powerprofilesctl", "get"])
        if rc == 0 and out.strip():
            return out.strip().splitlines()[-1].strip()
        return "系统默认"
    if is_macos():
        return "macOS 电源管理"
    return "未知"


def set_high_performance() -> tuple[bool, str]:
    """一键切换高性能 / 性能模式."""
    if is_windows():
        rc, out = run_command(["powercfg", "/list"])
        if rc != 0:
            return False, "powercfg 不可用"
        schemes = re.findall(r"GUID:\s*([0-9a-fA-F-]+)\s*\((.*?)\)", out)
        choice: tuple[str, str] | None = None
        for guid, name in schemes:
            if any(key in name for key in ("高性能", "High performance", "卓越性能", "Ultimate Performance")):
                choice = (guid, name.strip())
                break
        if choice is None:
            return False, "没有找到高性能电源计划（可能被厂商隐藏）"
        rc2, out2 = run_command(["powercfg", "/setactive", choice[0]])
        if rc2 == 0:
            return True, f"已切换到「{choice[1]}」"
        return False, out2.strip() or "切换失败"
    if is_linux():
        rc, out = run_command(["powerprofilesctl", "set", "performance"])
        if rc == 0:
            return True, "已切换到性能模式（power-profiles-daemon）"
        return False, "未找到 powerprofilesctl，可能由其它电源管理服务控制"
    if is_macos():
        return False, "macOS 请在 系统设置 → 电池 / 节能 中调整"
    return False, "当前系统不支持"


def trim_memory() -> tuple[bool, str]:
    """Windows：调用 EmptyWorkingSet 释放各进程工作集（不保证立刻回收物理内存）."""
    if not is_windows():
        return False, "一键释放工作集目前仅支持 Windows"
    if psutil is None:
        return False, "缺少 psutil 组件"
    try:
        import ctypes
        from ctypes import wintypes

        psapi = ctypes.WinDLL("psapi")
        kernel32 = ctypes.WinDLL("kernel32")
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]
        psapi.EmptyWorkingSet.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        count = 0
        for proc in psutil.process_iter(["pid"]):
            try:
                handle = kernel32.OpenProcess(0x0400 | 0x0100, False, int(proc.info["pid"]))
                if handle:
                    if psapi.EmptyWorkingSet(handle):
                        count += 1
                    kernel32.CloseHandle(handle)
            except Exception:
                continue
        if count == 0:
            return False, "未能释放任何进程"
        return True, f"已释放 {count} 个进程的工作集内存（系统会按需重新加载）"
    except Exception as exc:
        return False, str(exc)
