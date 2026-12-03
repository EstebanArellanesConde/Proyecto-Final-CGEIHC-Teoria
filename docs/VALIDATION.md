# Validation of the CI integration (2026-12-02)

- Editable installation using preinstalled setuptools: successful (`pip install --no-build-isolation --no-deps -e .`).
- Python reference before native compilation: 19 passed, 2 skipped (native/CUDA unavailable).
- Linux GCC 14.2, CMake 3.31.6, Ninja: native Release build successful.
- Native mandatory, 4 OpenMP threads: 20 passed, 1 skipped (CUDA unavailable); 15 parity subtests passed.
- Real bottle GIF from reference at 240 x 240: 120 encoded frames, loop 0 (infinite), total 5000 ms.
- Native PNG export: successful.
- Ruff: not run, package unavailable from local package index. CI will run correctness rules F/E9. Full formatting is deferred.
- Windows build, CUDA compiler/GPU, GitHub Actions execution and Dependabot: not verified in this environment. No changes were made to the remote GitHub repository.
- Tests are functional, not performance acceptance gates. Prior benchmark results are historical and not repeated here.
