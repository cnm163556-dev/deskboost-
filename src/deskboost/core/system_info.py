"""系统信息采集."""

from __future__ import annotations

import os
import platform
import shutil
from dataclasses import dataclass, field

try:  # psutil 是可选依赖，缺失时退化为标准库实现
    import psutil
except Exception:  # pragma: no cover - 环境缺省
    psutil = None


@dataclass
class DiskInfo:
    device: str
    mount: str
    total: int
    used: int
    percent: float
    free: int


@dataclass
class SystemReport:
    os_name: str
    release: str
    machine: str
    cpu_count: int
    cpu_percent: float
    mem_total: int
    mem_used: int
    mem_percent: float
    disks: list[DiskInfo] = field(default_factory=list)


def _os_label() -> str:
    system = platform.system()
    return {"Windows": "Windows", "Darwin": "macOS", "Linux": "Linux"}.get(system, system or "Unknown")


def collect_system_info() -> SystemReport:
    """返回当前机器的系统、CPU、内存与磁盘概况."""
    cpu_count = psutil.cpu_count(logical=True) if psutil else (os.cpu_count() or 0)
    try:
        cpu_percent = float(psutil.cpu_percent(interval=None)) if psutil else 0.0
    except Exception:
        cpu_percent = 0.0

    mem_total = mem_used = 0
    mem_percent = 0.0
    if psutil:
        try:
            vm = psutil.virtual_memory()
            mem_total, mem_used, mem_percent = int(vm.total), int(vm.used), float(vm.percent)
        except Exception:
            pass

    disks: list[DiskInfo] = []
    if psutil:
        for part in psutil.disk_partitions(all=False):
            fstype = (part.fstype or "").lower()
            opts = (part.opts or "").lower()
            if fstype in {"", "squashfs", "tmpfs", "devtmpfs", "overlay", "proc", "sysfs"}:
                continue
            if "cdrom" in opts or "ro" in opts.split(","):
                continue
            try:
                usage = psutil.disk_usage(part.mountpoint)
            except Exception:
                continue
            disks.append(
                DiskInfo(
                    device=part.device,
                    mount=part.mountpoint,
                    total=int(usage.total),
                    used=int(usage.used),
                    percent=float(usage.percent),
                    free=int(usage.free),
                )
            )
        if not disks and platform.system() != "Windows":
            try:
                usage = shutil.disk_usage("/")
                disks.append(
                    DiskInfo("/", "/", int(usage.total), int(usage.used), usage.used / usage.total * 100, int(usage.free))
                )
            except Exception:
                pass
    else:
        try:
            usage = shutil.disk_usage("/")
            disks.append(
                DiskInfo("/", "/", int(usage.total), int(usage.used), usage.used / usage.total * 100, int(usage.free))
            )
        except Exception:
            pass

    return SystemReport(
        os_name=_os_label(),
        release=f"{platform.release()} {platform.version()}".strip(),
        machine=platform.machine(),
        cpu_count=int(cpu_count or 0),
        cpu_percent=cpu_percent,
        mem_total=mem_total,
        mem_used=mem_used,
        mem_percent=mem_percent,
        disks=disks,
    )


def primary_disk(report: SystemReport) -> DiskInfo | None:
    """挑选系统盘：Windows 上优先 C 盘，其他系统优先根挂载点."""
    if not report.disks:
        return None
    for disk in report.disks:
        mount = disk.mount.upper().rstrip("\\/")
        if mount in {"C:", "C"} or disk.mount == "/":
            return disk
    return report.disks[0]
