# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置（Windows / macOS / Linux 通用）.

在仓库根目录执行：
    pyinstaller packaging/deskboost.spec --noconfirm --clean
产物：
    Windows / Linux -> dist/DeskBoost/DeskBoost(.exe)
    macOS           -> dist/DeskBoost.app
"""

import sys
from pathlib import Path

ROOT = Path(SPECPATH).parent  # noqa: F821 - SPECPATH 由 PyInstaller 注入

if sys.platform == "win32":
    icon_path = str(ROOT / "assets" / "icon.ico")
    version_file = str(ROOT / "packaging" / "windows" / "version_info.txt")
elif sys.platform == "darwin":
    icns = ROOT / "packaging" / "macos" / "DeskBoost.icns"
    icon_path = str(icns) if icns.exists() else None
    version_file = None
else:
    icon_path = str(ROOT / "assets" / "icon.png")
    version_file = None

a = Analysis(
    [str(ROOT / "src" / "deskboost" / "__main__.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[
        (str(ROOT / "assets" / "icon.png"), "assets"),
        (str(ROOT / "assets" / "icon-256.png"), "assets"),
    ],
    hiddenimports=["psutil"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "unittest", "pydoc"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="DeskBoost",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_path,
    version=version_file,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="DeskBoost",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="DeskBoost.app",
        icon=icon_path,
        bundle_identifier="io.github.deskboost.app",
        info_plist={
            "CFBundleDisplayName": "DeskBoost",
            "CFBundleName": "DeskBoost",
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleVersion": "1.0.0",
            "LSMinimumSystemVersion": "11.0",
            "NSHighResolutionCapable": True,
            "NSHumanReadableCopyright": "MIT License © 2026 DeskBoost Contributors",
        },
    )
