# Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 风格，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.0.0] - 2026-12-31

首个公开版本：MIT 开源三合一桌面优化工具箱 + 手机端 PWA 伴侣。

### Added

- **清理优化**
  - Windows / macOS / Linux 三平台默认可清理目录扫描与逐项 / 一键清理
  - 清理前二次确认；跳过最近 60 秒内修改的文件；符号链接只删除链接本身；无权限 / 占用文件自动跳过
  - 危险路径拒绝：根目录、家目录、家目录父级、Windows 系统目录
  - 开机启动项管理：Windows 注册表 Run（HKCU/HKLM）与启动文件夹、Linux XDG autostart、macOS LaunchAgents（只读）
  - 禁用启动项先备份，可一键恢复
- **桌面整理**
  - 按扩展名归入 文档 / 图片 / 视频 / 音频 / 压缩包 / 安装包 / 其他
  - 重名自动编号；跳过隐藏文件、文件夹与系统缩略图文件
  - 撤销清单 + 一键撤销（支持部分恢复）
  - 目录外路径安全校验
- **性能加速**
  - 进程列表（按内存排序）、关键进程保护名单、结束进程二次确认
  - Windows 高性能电源计划切换 / Linux `powerprofilesctl` 性能模式
  - Windows `EmptyWorkingSet` 工作集内存释放
- **图形界面**
  - Tkinter（ttk）三标签页界面，中文界面，零额外 UI 依赖
  - 系统 / CPU / 内存 / 系统盘概览
  - 后台扫描线程 + 主线程队列回传，界面不卡顿
- **发布与交付**
  - PyInstaller 三平台 spec；Windows Inno Setup 安装包脚本；Linux `.desktop` + `install.sh`；macOS `.icns` 自动生成
  - GitHub Actions：CI 测试（Python 3.10 & 3.12，Xvfb）、tag 发布流水线（三端构建 + GitHub Release + SHA256SUMS）、Pages 部署
  - GitHub Issue 表单与 PR 模板
- **手机端 PWA**
  - 存储体检计算器、清理清单（本地持久化）、Android / iOS 分平台攻略
  - Manifest、Service Worker 离线缓存、全套图标（含 maskable / apple-touch-icon）
- **文档与测试**
  - 中文 README、MIT LICENSE、CONTRIBUTING、CODE_OF_CONDUCT、SECURITY
  - 19 项 pytest 测试（核心逻辑 + 无头 GUI 冒烟）
  - 图标与真实界面截图生成脚本

### Known limitations

- Windows / macOS 安装包未签名；macOS 首次打开需右键 → 打开
- 手机端为 PWA 伴侣，受系统沙箱限制无法直接清理手机文件
- macOS 启动项仅支持查看
