# Render Studio 0.8 — Apple Silicon (experimental until CI passes)

The academic Python renderer stays independent. C++ acceleration uses portable C++17 threads and the existing ABI; no CUDA or OpenMP runtime is required on macOS. This is CPU acceleration, not Metal. The common fully-in/out clipping path now batches native triangles without changing their order. Crossing triangles keep the previous clipping path.

## macOS setup (M1/M2/M3/M4 and newer ARM64 Macs)

Run `uname -m` and `sw_vers`; confirm `arm64`. Install Xcode Command Line Tools with `xcode-select --install` if missing. Use a native Python 3.12 (python.org installer or a verified ARM64 environment with Tk). Install CMake 3.24+ if missing (`brew install cmake` if Homebrew is available). In the repository root:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -c 'import platform; assert platform.machine()=="arm64"'
python -m tkinter
python -m pip install -e '.[dev]'
python main.py --backend reference
```

Close the window before continuing. Build in a fresh `build/cpu` directory (move any incompatible previous build aside):

```sh
cmake --preset mac-arm64
cmake --build --preset mac-arm64 --parallel 4
file build/cpu/bin/Release/librenderer_cpu.dylib
RENDERER_REQUIRE_NATIVE=1 RENDERER_CPU_THREADS=4 python -m pytest -v
python main.py --diagnostics hardware.json
RENDERER_CPU_THREADS=4 python main.py --backend auto
```

Test 1, 2, 4, 6, 8 threads; do not assume more is faster. `OMP_NUM_THREADS` is not used by the standard-thread fallback. Avoid Rosetta and mixed x86_64/arm64 binaries. Cmd+O, Cmd+S and Cmd+D replace Ctrl shortcuts on macOS; trackpad scroll uses smaller zoom steps. GUI smoke: `python -m scripts.smoke_workspace` from a real graphical session.

## Packaging

```sh
PYTHON=.venv/bin/python bash scripts/build_macos.sh
```

GitHub Actions `macOS Apple Silicon` builds the same ARM64 `.app`, validates headless exports and uploads an inner ZIP preserving bundle symlinks and permissions. Unzip that inner ZIP before opening `RenderStudio.app`. The bundle is not Developer ID notarized; macOS may block downloaded apps. Verify origin and SHA-256 (`shasum -a 256 -c SHA256SUMS-macOS.txt`) and use Apple's per-app approval only if necessary; do not disable Gatekeeper globally. Actual supported macOS minimum must be validated on target systems. No Intel Mac package is provided. No GPU backend for Apple is included; Metal is future work.
