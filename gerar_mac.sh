#!/bin/bash
# Gera o Ponte pra Mac: dist/Ponte.app e o instalador dist/Ponte-Mac.dmg (abre e arrasta pra Aplicativos).
# Uso (num Mac com Apple Silicon):  bash gerar_mac.sh
# Precisa: Python com o requirements-mac.txt e o PyInstaller, e o Xcode Command Line Tools (swiftc).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here"
py="${TRADUTOR_PYTHON:-python3}"
ver="$(tr -d '[:space:]' < versao.txt)"
echo "Gerando a versao $ver pra Mac"
rm -rf build/mac dist/Ponte.app dist/Ponte dist/Ponte-Mac.dmg
mkdir -p build/mac dist

# 1) o ajudante que ouve o som do Mac (ScreenCaptureKit)
swiftc -O -target arm64-apple-macos13 mac/ponte-audio.swift -o build/mac/ponte-audio

# 2) o icone (.icns) a partir do icone.png
set_dir=build/mac/icone.iconset
mkdir -p "$set_dir"
for s in 16 32 128 256 512; do
  sips -z $s $s icone/icone.png --out "$set_dir/icon_${s}x${s}.png" >/dev/null
  d=$((s * 2)); [ $d -le 512 ] && sips -z $d $d icone/icone.png --out "$set_dir/icon_${s}x${s}@2x.png" >/dev/null
done
cp icone/icone.png "$set_dir/icon_512x512@2x.png"
iconutil -c icns "$set_dir" -o build/mac/icone.icns

# 3) o programa (.app)
"$py" -m PyInstaller --noconfirm --clean --windowed --name Ponte --icon "$here/build/mac/icone.icns" \
  --osx-bundle-identifier com.everlasting.ponte \
  --distpath "$here/dist" --workpath "$here/build/mac/work" --specpath "$here/build/mac" \
  --add-data "$here/icone:icone" --add-data "$here/pagina.html:." --add-data "$here/gsap.min.js:." \
  --add-data "$here/fonts:fonts" --add-data "$here/versao.txt:." \
  --add-data "$here/contexto_padrao.md:." --add-data "$here/termos_padrao.txt:." \
  --add-binary "$here/build/mac/ponte-audio:." \
  --hidden-import tradutor --hidden-import janela_mac --hidden-import primeira_vez --hidden-import atualizar \
  --collect-data faster_whisper --collect-all ctranslate2 --collect-all onnxruntime \
  --collect-all av --collect-all webview --collect-all soundcard \
  --collect-submodules tokenizers --collect-submodules huggingface_hub \
  --exclude-module torch --exclude-module matplotlib --exclude-module tkinter --exclude-module PIL \
  --exclude-module nvidia --exclude-module soundfile --exclude-module IPython --exclude-module pytest \
  --exclude-module pythonnet --exclude-module clr_loader --exclude-module janela_win \
  "$here/Tradutor de call.pyw"

# 4) Info.plist: versao, macOS minimo e os textos dos pedidos de permissao
plist=dist/Ponte.app/Contents/Info.plist
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString $ver" "$plist"
/usr/libexec/PlistBuddy -c "Set :CFBundleVersion $ver" "$plist" 2>/dev/null || /usr/libexec/PlistBuddy -c "Add :CFBundleVersion string $ver" "$plist"
/usr/libexec/PlistBuddy -c "Add :CFBundleDisplayName string Ponte" "$plist" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :LSMinimumSystemVersion string 14.0" "$plist" 2>/dev/null || /usr/libexec/PlistBuddy -c "Set :LSMinimumSystemVersion 14.0" "$plist"
/usr/libexec/PlistBuddy -c "Add :NSMicrophoneUsageDescription string O Ponte usa o microfone só se você escolher ele como entrada nos Ajustes." "$plist" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :NSAudioCaptureUsageDescription string O Ponte ouve o som da call pra transcrever e traduzir. Nada sai do seu Mac." "$plist" 2>/dev/null || true

# 5) assinatura local (sem conta paga da Apple): o Mac exige uma assinatura, mesmo que seja essa
codesign --force --deep --sign - dist/Ponte.app
codesign --verify --deep --strict dist/Ponte.app && echo "assinatura ok"

# 6) o .dmg: abre e arrasta o Ponte pra Aplicativos
stage=build/mac/dmg
rm -rf "$stage"; mkdir -p "$stage"
cp -R dist/Ponte.app "$stage/"
ln -s /Applications "$stage/Aplicativos"
hdiutil create -volname "Ponte $ver" -srcfolder "$stage" -ov -format UDZO dist/Ponte-Mac.dmg >/dev/null
ls -lh dist/Ponte-Mac.dmg
