# CI / Continuous delivery

## Scope

The academic default is `reference`; C++ and CUDA are optional. No 3D API, cloud infrastructure or production deployment is needed. CI runs on GitHub-hosted machines only. No tokens or cloud credentials are required.

The `reference` job lints Python and runs tests without native libraries. The native job builds a separate library in each Windows/Linux x Python 3.12/3.14 combination, and makes native parity mandatory. CUDA is intentionally skipped unless the GPU and library are present. A skipped GPU test is not evidence of CUDA compatibility.

Artifacts: JUnit XML, 120-frame GIF, PNG and native libraries. DLL/SO artifacts are not standalone executable installers. The separate Windows executable workflow builds a one-file EXE using PyInstaller and a statically linked MSVC CPU backend without OpenMP; it runs headless smoke tests and publishes the EXE. Artifacts expire after 14 days. No auto-publish or deploy. After acceptance, create a GitHub Release from a reviewed tag. Avoid using a personal computer as a runner for arbitrary pull requests.

## Local validation (repository root)

```sh
python -m pip install -e '.[dev]'
ruff check .
python -m pytest
python main.py --backend reference --gif artifacts/bottle.gif --width 240 --height 240
```

Linux: `cmake --preset cpu && cmake --build --preset cpu`; then `RENDERER_REQUIRE_NATIVE=1 OMP_NUM_THREADS=4 python -m pytest`.

Windows PowerShell:

```powershell
cmake -S . -B build/cpu -G "Visual Studio 17 2022" -A x64
cmake --build build/cpu --config Release
$env:RENDERER_REQUIRE_NATIVE = '1'
$env:OMP_NUM_THREADS = '4'
python -m pytest
```

For CUDA, check `nvidia-smi` and `nvcc --version` first. Use the CUDA preset on Linux or the Visual Studio CUDA command in BUILD.md on Windows. Then run:

```powershell
$env:RENDERER_REQUIRE_CUDA = '1'
python -m pytest tests/test_backends.py -k cuda
python main.py --backend cuda --render artifacts/cuda.png
python benchmark.py --backend native cuda --width 1280 --height 720 --frames 120
```

Linux equivalent: `RENDERER_REQUIRE_CUDA=1 python -m pytest tests/test_backends.py -k cuda`. GPU tests and benchmarks should run on a trusted local checkout. Performance numbers are recorded, not used as hard CI gates on shared runners.

## GitHub configuration

1. Open a branch and PR. In Settings > Actions > General use read-only workflow permissions; allow official actions. The workflow already pins action versions to commit hashes and disables checkout credential persistence.
2. Once successful, use Settings > Rules > Rulesets (or Branches, depending on plan) to require the actual reference and four native check names before merging main, if supported by repository visibility/plan. Require review only if another reviewer is available; avoid locking a solo maintainer out.
3. Download evidence from Actions > run > Artifacts. Review dependency PRs before merging; no automatic merge is configured.
4. Run Windows GUI and CUDA manually before claiming support.

## Future work

Release packaging (PyInstaller per OS), CodeQL for Python and C++, sanitizers, reproducible dependency lock files and optional GPU benchmarking are separate tasks. Ruff currently checks correctness (`F`, `E9`), not legacy formatting. Enable `ruff format --check` after formatting in a dedicated PR. Terraform would be useful only if real infrastructure or many repositories need declarative management. Do not add Kubernetes or a production deployment to this desktop app.
