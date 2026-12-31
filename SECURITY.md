# 安全策略

## 支持的版本

| 版本 | 是否接收安全更新 |
| --- | --- |
| 1.0.x | ✅ |
| < 1.0 | ❌ |

## 报告安全漏洞

请不要通过公开 Issue 报告安全问题。请使用 GitHub 仓库的 **Security → Report a vulnerability / Advisories** 私下提交，内容尽量包括：

- 受影响版本、操作系统与安装方式
- 复现步骤或 PoC（概念验证）
- 可能的影响范围（数据丢失、越权、路径穿越、拒绝服务等）
- 如有修复建议请一并说明

维护者会在 72 小时内确认收到，并与你协商披露时间。修复发布后会在 Release Notes 中致谢（如你愿意）。

## 安全设计边界（供审计参考）

DeskBoost 刻意把权限和行为限制在可审查的范围内：

1. **清理**
   - `cleaner.is_safe_clean_path()` 拒绝磁盘根、家目录、家目录父级、Windows 系统目录
   - `cleaner._purge()` 不跟随符号链接 / 目录联接（junction），只删除链接本身
   - 最近 60 秒内修改的文件被跳过；设备文件、FIFO、socket 一律跳过
   - 清理前必须在界面二次确认
2. **桌面整理**
   - `organizer.apply_plan()` 校验每个源文件 `resolve().relative_to(directory)`，拒绝整理目录之外的路径
   - 只移动、不删除；重名自动编号，不覆盖；每次操作记录撤销清单
   - 撤销时若原位置已有同名文件，会使用 ` (恢复N)` 后缀而非覆盖
3. **启动项**
   - 禁用前备份到应用数据目录；恢复时优先写回原始内容
   - 系统级（HKLM、所有用户启动文件夹、`/etc/xdg/autostart`）项目 `can_toggle=False`，只读展示
   - macOS LaunchAgents 只读
4. **进程与电源**
   - `booster.PROTECTED_NAMES` 与 `pid <= 4` 保护关键进程，`end_process()` 在核心层再次拒绝
   - 电源模式仅调用系统自带 `powercfg` / `powerprofilesctl`
   - Windows 内存释放仅调用 `EmptyWorkingSet`，不修改系统配置
5. **网络与供应链**
   - 桌面端与 PWA 均**不发起任何网络请求**，无遥测、无广告 SDK、无自动更新
   - 运行时唯一第三方依赖为 `psutil`；打包依赖 `pyinstaller` 仅用于 CI 构建
   - 发布工作流使用 GitHub 官方 actions 与 `softprops/action-gh-release`，构建产物发布时生成 `SHA256SUMS.txt`
   - 安装包未签名，用户可核对 SHA-256 并自行从源码复现构建（`packaging/deskboost.spec`）

## 范围外

- 需要本机管理员 / root 权限才能触发的系统级问题（DeskBoost 以普通权限运行为设计目标）
- 用户自行修改源码或打包脚本后产生的问题
- 第三方依赖（Python、Tk、psutil、PyInstaller、Inno Setup）自身的漏洞，请同时上报给上游
- 手机端 PWA 不接触系统文件，若发现 XSS / 数据泄露（`localStorage` 内仅保存用户主动填写的容量数字与勾选状态）仍欢迎报告
