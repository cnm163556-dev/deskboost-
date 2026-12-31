#!/bin/sh
# DeskBoost Linux 安装脚本：把程序与桌面入口安装到当前用户目录（无需 root）。
# 用法：./install.sh          （默认安装到 ~/.local）
#       PREFIX=/usr ./install.sh  （需要 root 权限）

set -eu

DIR="$(cd "$(dirname "$0")" && pwd)"
PREFIX="${PREFIX:-$HOME/.local}"

if [ ! -x "$DIR/DeskBoost" ]; then
  echo "错误：找不到 $DIR/DeskBoost，请确认在解压后的目录中运行本脚本。" >&2
  exit 1
fi

mkdir -p "$PREFIX/bin" \
         "$PREFIX/share/applications" \
         "$PREFIX/share/icons/hicolor/256x256/apps"

install -m 755 "$DIR/DeskBoost" "$PREFIX/bin/DeskBoost"
install -m 644 "$DIR/share/icons/deskboost.png" "$PREFIX/share/icons/hicolor/256x256/apps/deskboost.png"
install -m 644 "$DIR/deskboost.desktop" "$PREFIX/share/applications/deskboost.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$PREFIX/share/applications" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -q "$PREFIX/share/icons/hicolor" >/dev/null 2>&1 || true
fi

echo "DeskBoost 已安装到 $PREFIX/bin/DeskBoost"
echo "可在应用菜单中搜索 DeskBoost 启动，或在终端执行：$PREFIX/bin/DeskBoost"
echo "卸载：删除 $PREFIX/bin/DeskBoost、$PREFIX/share/applications/deskboost.desktop 与图标文件即可。"
