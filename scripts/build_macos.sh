#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="$(command -v "${PYTHON:-python3}")"
[[ "$PYTHON" = /* ]] || PYTHON="$PWD/$PYTHON"
[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || { echo 'Requires native macOS ARM64'; exit 1; }
"$PYTHON" -c 'import platform; assert platform.machine() == "arm64", "Use native ARM64 Python"'
"$PYTHON" -m pip install -e '.[package]'
cmake -S . -B build/mac-package -G 'Unix Makefiles' -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES=arm64 -DRENDERER_CUDA=OFF -DRENDERER_OPENMP=OFF
cmake --build build/mac-package --parallel 4
"$PYTHON" -m PyInstaller --noconfirm --clean --onedir --windowed --name RenderStudio --target-arch arm64 --osx-bundle-identifier org.cgeihc.renderstudio --add-data 'assets/bottle.obj:assets' --add-data 'assets/cube.obj:assets' --add-binary 'build/mac-package/bin/Release/librenderer_cpu.dylib:native' main.py
app="$PWD/dist/RenderStudio.app"
exe="$app/Contents/MacOS/RenderStudio"
file "$exe"
lipo -archs "$exe" | grep -qx arm64
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
unset RENDERER_CPU_LIBRARY RENDERER_CUDA_LIBRARY
(
    cd "$work"
    for backend in reference native auto; do
        "$exe" --backend "$backend" --render "$backend.png" --width 128 --height 128
        test -s "$backend.png"
    done
    "$exe" --backend native --color EB8C00 --render material.png --width 128 --height 128
    test -s material.png
    "$exe" --diagnostics hardware.json
    "$PYTHON" -c 'import json; d=json.load(open("hardware.json")); assert d["machine"] == "arm64" and d["frozen"] and d["auto"] == "native" and d["backends"]["native"]["custom_material"]'
)
mkdir -p artifacts
cp "$work"/*.png "$work/hardware.json" artifacts/
# Preserve app permissions and symlinks in a ZIP; upload the ZIP, not raw bundle files.
ditto -c -k --sequesterRsrc --keepParent "$app" dist/RenderStudio-macOS-arm64.zip
(cd dist && shasum -a 256 RenderStudio-macOS-arm64.zip > SHA256SUMS-macOS.txt)
