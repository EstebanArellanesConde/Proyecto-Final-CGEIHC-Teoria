# Validación v0.3.0 — 3 diciembre 2026

- Entorno local: Linux x86-64, Python 3.13.5; NumPy 2.3.5, Pillow 12.3.0.
- CMake + GCC: backend CPU compilado correctamente.
- pytest con `RENDERER_REQUIRE_NATIVE=1 OMP_NUM_THREADS=4`: 20 aprobadas, una omitida (CUDA no disponible), 15 subtests aprobados.
- Interfaz Tkinter en Xvfb: vista previa, cambio de modo, precálculo de 120 cuadros, reproducción, pausa, búsqueda del cuadro 60, detener, cambio a modelo cubo y cambio al backend Python verificados.
- Captura real: `studio-preview.png`.
- Los workflows YAML se pudieron analizar como YAML; no se han ejecutado en GitHub todavía.
- Pendiente: Ruff, Python 3.14 en Kali, compilación y prueba de EXE en Windows, ejecución CUDA y verificación visual/cadencia en los equipos de entrega. No se afirma que exista un EXE construido todavía.
- El ejecutable planificado incluye el backend Python y un C++ CPU serial, estático en MSVC; OpenMP y CUDA quedan en la ruta de compilación de desarrollo.
