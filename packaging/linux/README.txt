DeskBoost for Linux
===================

解压后目录内容：
  DeskBoost                 可执行程序（PyInstaller 打包，免安装 Python）
  install.sh                一键安装到当前用户（~/.local），无需 root
  deskboost.desktop         桌面菜单入口
  share/icons/deskboost.png 应用图标
  README.md / LICENSE       说明与开源协议

快速使用：
  ./DeskBoost               直接运行
  ./install.sh              安装到应用菜单（推荐）

系统要求：
  - x86_64 Linux 桌面环境（X11 / XWayland），glibc 2.35+（Ubuntu 22.04 及以上）
  - 建议安装中文字体（如 fonts-noto-cjk），否则界面中文可能显示为方块
  - 清理与启动项管理针对当前用户目录，无需管理员权限

安全说明：
  - 清理前会二次确认，只处理缓存/临时目录，最近 60 秒内修改的文件自动跳过
  - 禁用 XDG 自启动项前会先备份，可随时恢复
  - 桌面整理可一键撤销
  - 不联网、不上传数据

桌面整理时请勿选择家目录本身，建议只选择“桌面”或“下载”等普通文件夹。
