# DeskBoost · 开源桌面三合一优化工具箱

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](pyproject.toml)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-0F172A.svg)](#下载与安装)
[![PWA](https://img.shields.io/badge/Mobile-PWA%20%C2%B7%20Android%20%2F%20iOS-38BDF8.svg)](mobile/)

DeskBoost 是一个 **MIT 协议开源、无广告、无联网、无遥测** 的桌面工具箱，把三件最常用的事放进同一个清爽的界面：

- 🧹 **清理优化**：扫描并清理用户临时文件 / 缓存，管理开机启动项（先备份、可恢复）
- 🗂️ **桌面整理**：按文件类型自动归类散落的文件，**一键撤销**还原
- ⚡ **性能加速**：查看并结束高占用进程（系统关键进程强制保护）、切换高性能电源模式、Windows 工作集内存释放

电脑端使用 **Python 3.12 + Tkinter（ttk）** 编写，纯标准库界面 + `psutil` 一个依赖；手机端提供可安装的 **PWA 伴侣应用**，用于存储体检、清理清单和分平台清理攻略。

![DeskBoost 清理优化界面](docs/screenshot-clean.png)

## 界面截图

| 清理优化 | 桌面整理 | 性能加速 |
| --- | --- | --- |
| ![清理优化](docs/screenshot-clean.png) | ![桌面整理](docs/screenshot-organize.png) | ![性能加速](docs/screenshot-boost.png) |

> 截图来自真实的 Linux 构建版本 + 虚拟显示环境，演示数据为临时目录中的测试文件。

## 功能特性

### 1. 清理优化

| 能力 | 说明 |
| --- | --- |
| 缓存扫描 | Windows：用户临时目录、`Local\Temp`、`INetCache`、`CrashDumps`、`Windows\Temp`；macOS：`~/Library/Caches`、`~/Library/Logs`；Linux：`$XDG_CACHE_HOME` / `~/.cache` |
| 二次确认 | 扫描结果逐项展示大小与文件数，点击清理前必须确认 |
| 安全删除 | **最近 60 秒内修改的文件自动跳过**（避免影响正在运行的软件）；符号链接只删链接本身，不跟随；无权限 / 占用中的文件自动跳过并计数 |
| 危险路径保护 | 拒绝清理磁盘根目录、家目录、家目录父级、Windows 系统目录 |
| 开机启动项 | Windows：HKCU / HKLM `Run` 注册表项 + 启动文件夹；Linux：`~/.config/autostart` + `/etc/xdg/autostart`；macOS：LaunchAgents（只读展示）。禁用前自动备份，可随时恢复；系统级项目没有权限时只读 |

### 2. 桌面整理

- 按扩展名归入 **文档 / 图片 / 视频 / 音频 / 压缩包 / 安装包 / 其他** 七类文件夹
- 只处理普通文件：跳过子文件夹、隐藏文件（`.` 开头）、`desktop.ini`、`Thumbs.db`
- 重名冲突自动添加 ` (1)` 后缀，不会覆盖已有文件
- 每次整理都会在应用数据目录写入撤销清单，**一键撤销**可把文件逆序移回原位；部分撤销成功时保留剩余记录
- 拒绝移动整理目录之外的路径（校验 `resolve().relative_to`）

### 3. 性能加速

- 进程列表按内存占用排序，实时展示 CPU / 内存 / 系统盘概况
- **系统关键进程保护名单**：`System`、`svchost.exe`、`explorer.exe`、`dwm.exe`、`systemd`、`Xorg`、`WindowServer`、`launchd` 等一律禁止结束
- 结束进程前二次确认；先 `terminate`，3 秒未退出再 `kill`
- 电源模式：Windows 调用 `powercfg` 切换「高性能 / 卓越性能」；Linux 调用 `powerprofilesctl set performance`；macOS 返回系统设置指引
- Windows 一键释放内存：调用 `psapi.EmptyWorkingSet` 释放各进程工作集（不保证立刻回收物理内存，属于温和优化）

### 4. 手机端 PWA 伴侣（Android / iOS）

手机系统出于安全沙箱限制，**任何网页 / PWA 都无法直接清理系统缓存或读取任意文件**；因此手机端定位为「随身存储体检 + 清理清单 + 分平台攻略」：

- **存储体检**：输入总容量、剩余空间与三类占用（相册 / 社交应用 / 应用与缓存），给出占用结构图与可优化空间估算（经验模型，明确标注为估算）
- **清理清单**：Android / iOS 各一套可勾选任务，进度与勾选状态保存在本地 `localStorage`
- **分平台攻略**：微信专清、相册去重、应用缓存、安装包、后台自启等步骤说明
- 支持离线使用（Service Worker 缓存）、可「添加到主屏幕」安装、导出体检报告文本
- 不请求任何敏感权限、不上传数据

| 存储体检 | 清理清单 | 清理攻略 |
| --- | --- | --- |
| ![手机端存储体检](docs/phone-checkup.png) | ![手机端清理清单](docs/phone-checklist.png) | ![手机端清理攻略](docs/phone-guide.png) |

> 手机端截图由 Playwright 在 390×844 移动视口下驱动真实页面生成；已通过安装到主屏幕（manifest + Service Worker）与离线缓存验证。

## 下载与安装

发布产物由 GitHub Actions 在真实 Windows / macOS / Ubuntu 运行器上自动构建，每次打 tag 自动创建 **GitHub Release**，包含：

| 平台 | 文件 | 说明 |
| --- | --- | --- |
| Windows 10/11 x64 | `DeskBoost-<版本>-windows-x64-setup.exe` | Inno Setup 安装包（默认当前用户安装，无需管理员权限） |
| Windows 10/11 x64 | `DeskBoost-<版本>-windows-x64-portable.zip` | 免安装便携版，解压运行 `DeskBoost.exe` |
| macOS 11+ | `DeskBoost-<版本>-macOS-<arch>.zip` / `.dmg` | `DeskBoost.app`，文件架构（arm64 / x86_64）以文件名与 CI 运行器为准 |
| Linux x86_64 | `DeskBoost-<版本>-linux-x64.tar.gz` | 免安装可执行文件 + `install.sh` + `.desktop` 菜单入口 + 图标 |
| 校验文件 | `SHA256SUMS.txt` | 所有发布文件的 SHA-256 校验值 |
| 源码 | GitHub 自动生成的 `Source code (zip / tar.gz)` | 对应 tag 的完整源码 |

> **未做商业代码签名**：Windows SmartScreen 可能提示“未知发布者”，macOS 首次打开需在「访达」中右键 → 打开（或系统设置 → 隐私与安全性 → 仍要打开）。可先用 `SHA256SUMS.txt` 核对文件完整性。正式对外分发建议自行配置代码签名证书（见下文“发布流程”）。

### Linux 安装

```bash
tar -xzf DeskBoost-1.0.0-linux-x64.tar.gz
cd DeskBoost-1.0.0-linux-x64
./DeskBoost          # 直接运行
./install.sh         # 可选：安装到应用菜单（~/.local，无需 root）
```

需要 X11 / XWayland 桌面环境与中文字体（`fonts-noto-cjk`）；CI 在 Ubuntu 22.04 上构建，要求 glibc 2.35+。

### 手机端 PWA 安装

把仓库推送到 GitHub 后，`.github/workflows/pages.yml` 会把 `mobile/` 发布到 GitHub Pages（Settings → Pages → Source 选择 **GitHub Actions**）。之后用手机浏览器打开 `https://cnm163556-dev.github.io/deskboost-/`：

- **Android Chrome**：菜单 →「安装应用 / 添加到主屏幕」，获得独立窗口的 PWA
- **iOS Safari**：分享 →「添加到主屏幕」
- 也可以本地预览：`python -m http.server 8080 -d mobile`（`localhost` 同样可启用 Service Worker）

## 从源码运行

要求 Python 3.10+，带 Tk 支持（Windows / macOS 官方安装包自带；Ubuntu 需 `sudo apt install python3-tk`）。

```bash
git clone https://github.com/cnm163556-dev/deskboost-.git
cd DeskBoost
python -m pip install -e .
python -m deskboost          # 或安装后执行 deskboost
python -m deskboost --version
```

仅想先安装依赖直接跑：`pip install -r requirements.txt && python -m deskboost`（`pyproject.toml` 已配置 `src` 布局与 pytest 路径）。

## 项目结构

```text
DeskBoost/
├── .github/
│   ├── ISSUE_TEMPLATE/          # Issue 表单
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── workflows/
│       ├── ci.yml               # 推送 / PR：Python 3.10 & 3.12 测试（Xvfb 无头 GUI）
│       ├── release.yml          # 打 tag v*：三端构建 + 创建 Release + SHA256SUMS
│       └── pages.yml            # 部署 mobile/ 到 GitHub Pages
├── assets/                      # 应用图标（PNG / ICO）
├── docs/                        # 界面截图
├── mobile/                      # 手机端 PWA（HTML/CSS/JS/manifest/sw/icons）
├── packaging/
│   ├── deskboost.spec           # PyInstaller 配置（三平台通用）
│   ├── linux/                   # .desktop、install.sh、README.txt
│   ├── macos/                   # CI 生成 .icns 的说明
│   └── windows/                 # Inno Setup 脚本、版本信息、安装前说明
├── scripts/
│   ├── make_icons.py            # 用 Pillow 重新生成全部图标
│   └── make_screenshots.py      # 在 Xvfb 上驱动真实 GUI 生成 README 截图
├── src/deskboost/
│   ├── __init__.py / __main__.py
│   ├── app.py                   # Tkinter 图形界面（三标签页）
│   └── core/
│       ├── utils.py             # 平台判断、字节格式化、数据目录、资源定位
│       ├── system_info.py       # 系统 / CPU / 内存 / 磁盘概况
│       ├── cleaner.py           # 安全扫描与清理
│       ├── organizer.py         # 整理方案、执行、撤销清单
│       ├── startup.py           # 三平台启动项读取与可逆启停
│       └── booster.py           # 进程管理、电源模式、工作集释放
├── tests/                       # 19 项单元测试 + GUI 冒烟测试
├── CHANGELOG.md / CONTRIBUTING.md / CODE_OF_CONDUCT.md / SECURITY.md
├── LICENSE (MIT) / README.md
├── pyproject.toml / requirements*.txt
```

## 测试

```bash
pip install -e ".[dev]"
pytest tests -q                    # 有桌面环境
xvfb-run -a pytest tests -q        # Linux 无桌面环境
```

测试覆盖：清理路径安全校验、最近文件跳过、符号链接不跟随、整理 / 撤销 / 重名 / 越界路径拒绝、Linux XDG 自启动项启停往返、关键进程保护、GUI 启动 + 真实扫描 + 整理预览。所有测试通过临时目录隔离，**不会触碰真实用户数据**。

## 打包与发布流程（GitHub）

无需本地安装任何打包工具——推上 GitHub 即可：

1. 新建仓库并推送本目录代码（`main` 分支）。
2. **Settings → Actions → General → Workflow permissions** 选择 *Read and write permissions*（`release.yml` 已声明 `contents: write`，部分组织策略需要手动允许）。
3. 打 tag 触发 Release 流水线：

   ```bash
   git tag v1.0.0
   git push origin v1.0.0
   ```

   `release.yml` 会并行执行：
   - **Windows x64**：PyInstaller 打包 → Inno Setup 生成安装包 → 便携版 zip
   - **macOS**：由 PNG 生成 `.icns` → PyInstaller 生成 `DeskBoost.app` → zip + dmg
   - **Linux x64**：PyInstaller 打包 → 组装 tar.gz → 冒烟测试冻结后的二进制
   - **release job**：汇总产物 → 生成 `SHA256SUMS.txt` → 创建 GitHub Release（自动生成 Release Notes）

4. 在 Actions 页面也可手动 `workflow_dispatch` 只构建不发布（不会创建 Release）。
5. 手机端：首次推送 `mobile/` 后到 **Settings → Pages** 把 Source 设为 **GitHub Actions**，等待 `Deploy Mobile PWA` 完成即可。

### 本地打包（可选）

```bash
pip install -r requirements-dev.txt
python -m PyInstaller packaging/deskboost.spec --noconfirm --clean
# Windows: 再运行 Inno Setup 打开 packaging/windows/DeskBoost.iss（需安装 Inno Setup 6）
# Linux:   dist/DeskBoost/DeskBoost 可直接运行
# macOS:   先生成 packaging/macos/DeskBoost.icns（CI 中有 sips + iconutil 脚本）
```

PyInstaller 不支持跨平台交叉编译：Windows 的 `.exe` 必须在 Windows 上构建、macOS 的 `.app` 必须在 macOS 上构建——这正是使用 GitHub Actions 矩阵的原因。

### 代码签名（可选）

- Windows：配置 `signtool` + 代码签名证书（如 Azure Trusted Signing / EV 证书），在 `release.yml` 的 Windows job 中签名 `DeskBoost.exe` 与安装包。
- macOS：配置 Developer ID Application 证书与 `notarytool` 公证，在 macOS job 中执行 `codesign` 与 `xcrun notarytool submit --wait`。

当前工作流默认产出**未签名**构建，适合个人开源发布；公开大规模分发前建议补上签名步骤。

## 安全设计

DeskBoost 遵循「**只做可逆、可控、可解释的优化**」原则：

- 不删除个人文档、照片、视频；只清理缓存 / 临时目录，且跳过最近 60 秒内修改过的文件
- 不修改注册表策略、不关闭安全防护（Defender / Gatekeeper / SELinux 等）、不卸载软件
- 不请求管理员权限；系统级启动项只读显示，部分系统级临时目录无权限时自动跳过
- 启动项禁用先备份原文（应用数据目录 `startup_backup.json`），可一键恢复
- 桌面整理只移动文件、不删除，支持撤销；拒绝目录外路径
- 进程结束有保护名单与二次确认
- 无网络请求、无遥测、无自动更新、无第三方 SDK
- 所有发布包附带 `SHA256SUMS.txt`

应用数据目录：Windows `%APPDATA%\DeskBoost`；macOS `~/Library/Application Support/DeskBoost`；Linux `${XDG_STATE_HOME:-~/.local/state}/deskboost`。

## 已知限制

- **手机端不能直接清理系统文件**：Android / iOS 沙箱限制，PWA 仅提供体检、清单、攻略与记录；真正的清理请使用手机系统设置或厂商手机管家。
- **macOS**：LaunchAgents 目前只读展示；应用未签名、未公证，首次启动需要右键打开；CI 仅构建运行器对应架构，若需 Universal 或另一架构可修改 workflow 的 `runs-on` / `target_arch`。
- **Linux**：仅打包 x86_64；一键释放工作集与高性能电源计划切换在 Linux 上分别不支持 / 依赖 `power-profiles-daemon`。
- **Windows**：部分系统级清理目标（`C:\Windows\Temp`）以普通权限运行时只能清理当前用户可访问的文件；未做代码签名，可能出现 SmartScreen 提示。

## 路线图

- [ ] 清理规则可视化配置与自定义目录（白名单 / 排除列表）
- [ ] 桌面整理自定义分类与按日期归档
- [ ] 启动项延迟 / 定时管理（需用户显式授权）
- [ ] 多语言界面（English）
- [ ] 代码签名与 macOS 公证流程模板
- [ ] PWA 存储趋势记录与提醒

## 贡献

欢迎提 Issue 和 PR！请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。安全问题请按 [SECURITY.md](SECURITY.md) 私下报告。

## 许可证

[MIT](LICENSE) © 2026 DeskBoost Contributors
