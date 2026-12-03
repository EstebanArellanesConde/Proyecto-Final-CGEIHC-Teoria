# Render Studio 0.7 — aceleración portable

- El EXE abre en `auto`; el código Python y exportación CLI sin opción conservan `reference`.
- `auto` selecciona C++ CPU si existe, luego CUDA si está disponible, luego Python; no es un autotuner ni garantiza que el backend sea el más rápido.
- C++ CPU acepta color base RGB mediante `render_pixels_v2`. El símbolo anterior sigue disponible. Las DLL antiguas y CUDA antiguo requieren Python para colores personalizados si se solicita auto.
- El paquete Windows conserva MSVC runtime estático y OpenMP desactivado, pero usa hasta cuatro hilos C++ estándar de forma predeterminada. `RENDERER_CPU_THREADS=1..64` permite experimentar en el backend sin OpenMP. Con OpenMP se usa `OMP_NUM_THREADS`.
- Clipping clasifica triángulos en lote; Sutherland-Hodgman se conserva para cruces. No cambia el pipeline académico.
- `--diagnostics hardware.json` informa los backends realmente cargables, compatibilidad con materiales y selección auto. No enumera GPUs no soportadas por el paquete.
- `--color EB8C00` permite seleccionar material para exportación PNG/GIF por CLI.
- DPI awareness de sistema en Windows (best effort) y corrección de dos imports no utilizados.
- El workflow de empaquetado verifica referencia, native, auto, material nativo, diagnóstico y publica SHA-256 del EXE.

## Validación local

Linux, Python 3.13.5, GCC, CMake 3.31.6: 27 pruebas aprobadas, una omitida (CUDA), 15 subtests aprobados, tanto con OpenMP como con std::thread. Smoke de interfaz con Xvfb exitoso. El ejecutable Windows 0.7 todavía no se ha compilado ni probado; debe pasar GitHub Actions y una prueba física. Ruff no está disponible localmente.

Benchmark de 24 poses, 360x360, botella original; tiempos medianos ms sin GUI. v0.6 native sin OpenMP: Lambert 15.01, Gouraud 15.50, Phong 15.76, Blinn-Phong 16.97. v0.7 native con cuatro hilos estándar: 8.81, 8.40, 8.56, 8.65. v0.7 reference Phong 116.65. No son resultados de los equipos del usuario.

## Compilar nuevamente

Desde el repo con v0.7 aplicada:

```bash
cmake -S . -B build/cpu -DCMAKE_BUILD_TYPE=Release -DRENDERER_CUDA=OFF
cmake --build build/cpu --parallel 4
OMP_NUM_THREADS=4 RENDERER_REQUIRE_NATIVE=1 python -m pytest -v
python main.py --backend auto
```

En Windows ejecutar el workflow `Windows executable` o el script `scripts/build_windows.ps1`. Para probar sin instalar nada, descargar su nuevo artefacto y extraerlo; no confundirlo con el EXE v0.6.

```powershell
Start-Process .\RenderStudio.exe -ArgumentList '--diagnostics hardware.json' -Wait
Get-Content .\hardware.json
Get-FileHash .\RenderStudio.exe -Algorithm SHA256
Start-Process .\RenderStudio.exe -ArgumentList '--backend reference' -Wait
```
