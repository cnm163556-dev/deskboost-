# macOS 打包说明

`packaging/deskboost.spec` 在 macOS 上会生成 `dist/DeskBoost.app`，图标使用 `packaging/macos/DeskBoost.icns`。

`.icns` 不入库（已在 `.gitignore` 中忽略），由 `.github/workflows/release.yml` 的 macOS job 用仓库里的 `assets/icon.png` 自动生成：

```bash
mkdir -p build/icon.iconset packaging/macos
for size in 16 32 128 256 512; do
  sips -z $size $size assets/icon.png --out "build/icon.iconset/icon_${size}x${size}.png" >/dev/null
  double=$((size * 2))
  sips -z $double $double assets/icon.png --out "build/icon.iconset/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns build/icon.iconset -o packaging/macos/DeskBoost.icns
```

本地手动打包（需在 macOS 上执行）：

```bash
pip install psutil pyinstaller
# 先执行上面的图标生成命令
python -m PyInstaller packaging/deskboost.spec --noconfirm --clean
open dist/DeskBoost.app
```

## 关于签名与公证

当前工作流产出的是**未签名、未公证**的 app：

- 首次打开时请右键（或按住 Control 点击）`DeskBoost.app` → 选择「打开」→ 在弹窗中确认「打开」
- 或到「系统设置 → 隐私与安全性」底部点击「仍要打开」
- 分发前若需正式签名，可参考：在 GitHub Secrets 中配置 Developer ID Application 证书（`.p12` + 密码）与 App Store Connect API Key，在 workflow 中加入 `codesign --deep --force --options runtime` 与 `xcrun notarytool submit --wait`、`xcrun stapler staple` 步骤

## 系统要求

- macOS 11.0 及以上
- PyInstaller 不能交叉编译，必须在 macOS 运行器上构建
- workflow 产物文件名带 `$(uname -m)` 架构后缀（如 `arm64` / `x86_64`），请按需选择或调整 `runs-on`
