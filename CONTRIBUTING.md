# 贡献指南

感谢你愿意改进 DeskBoost！无论是修 Bug、加清理规则、改文档还是帮忙测试不同系统，都很有价值。

## 开发环境

```bash
git clone https://github.com/cnm163556-dev/deskboost-.git
cd DeskBoost
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m deskboost --version
python -m pytest tests -q               # Linux 无桌面：xvfb-run -a pytest tests -q
```

- Python 3.10+，GUI 使用标准库 Tkinter（ttk 样式）
- 运行依赖只有 `psutil`；开发依赖见 `pyproject.toml` 的 `[project.optional-dependencies].dev`
- Linux 需要安装 Tk：`sudo apt install python3-tk`；无头环境测试加 `xvfb-run`

## 目录约定

| 路径 | 内容 |
| --- | --- |
| `src/deskboost/core/cleaner.py` | 清理目标、扫描、安全删除 |
| `src/deskboost/core/organizer.py` | 整理规划、执行、撤销 |
| `src/deskboost/core/startup.py` | 三平台启动项 |
| `src/deskboost/core/booster.py` | 进程、电源、内存 |
| `src/deskboost/app.py` | Tkinter 界面 |
| `mobile/` | 手机端 PWA（纯静态，无构建步骤） |
| `packaging/` / `.github/workflows/` | 打包与发布 |

## 代码风格

- 4 空格缩进、类型注解、`from __future__ import annotations`
- 网络 / 文件系统操作不要阻塞 UI 主线程；后台线程**绝对不能**直接调用 Tkinter，使用 `DeskBoostApp._run_bg()`（内部队列回传主线程）
- 面向用户的文本使用中文；代码注释可中英混用
- 新增清理目录必须经过 `is_safe_clean_path()` 并只读 / 写缓存类目录

## 安全红线（PR 会被拒绝的情况）

- 删除个人文档、图片、视频或整个用户目录
- 关闭安全防护、修改系统安全策略、静默修改注册表
- 未经确认就结束进程 / 删除文件 / 修改启动项
- 引入联网上传、遥测、广告、自动更新下载可执行文件
- 需要管理员权限才能完成的核心功能（应降级并明确提示）

## 提交 PR

1. Fork 并创建分支：`git checkout -b feat/your-feature`
2. 写清改动目的、实现方式与风险点
3. 补充 / 更新测试，确保 `pytest tests -q` 全部通过
4. 本地启动 GUI 实际点一遍相关页面（可用 `python scripts/make_screenshots.py` 生成截图预览）
5. 如涉及打包或工作流，说明是否在 fork 中验证；文档同步更新 README / CHANGELOG

Commit 信息建议使用 Conventional Commits：`feat: ...`、`fix: ...`、`docs: ...`、`ci: ...`。

## 新增平台 / 清理规则的小提示

- 清理目标写在 `cleaner.default_targets()`，按 `is_windows()` / `is_macos()` / `is_linux()` 分支
- 启动项写在 `startup.py`，保持 `StartupEntry.can_toggle` 语义：无权限修改的系统级项目必须为 `False`
- 测试里用 `monkeypatch.setenv("XDG_STATE_HOME", ...)` 等隔离目录，切勿写入真实用户目录

再次感谢你的贡献！
