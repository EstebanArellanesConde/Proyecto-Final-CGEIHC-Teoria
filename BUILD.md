# Compilación multiplataforma (Windows / Linux)

## Estado

- `reference`: Python/NumPy, implementación académica completa, predeterminada.
- `native`: C++17 mediante ABI C y `ctypes`; rasterización de sólidos por tiles y OpenMP si disponible. Verificado en Linux.
- `cuda`: CUDA C++ experimental, 16 × 16 hilos por bloque, un hilo por píxel. Código fuente incluido, no compilado ni probado aquí (sin nvcc ni GPU).
- `auto`: selecciona CPU nativo, luego CUDA si no hay CPU nativo, después referencia. No es una selección por benchmark. Un error de ejecución se comunica, no se oculta.
- Wireframe conserva la implementación Python para todos los backends. Transformaciones, clipping, Lambert por cara y Gouraud por vértice siguen en Python. El cálculo de Phong/Blinn-Phong e interpolación de color se ejecuta en el núcleo nativo para los modos sólidos. La caché de animación original sigue activa.

El proyecto no requiere OpenGL ni bibliotecas 3D. Los backends nativos son extensiones; confirmar con el docente antes de incluirlos en la entrega que exige Python. Los binarios deben compilarse por plataforma; no copiar una DLL a Linux ni reutilizar un `.so` en Windows.

## Windows 10/11 x64

Instalar Python 3.12 x64 con Tcl/Tk, Visual Studio 2022 Build Tools (Desarrollo para el escritorio con C++, MSVC v143, Windows SDK), CMake 3.24+ y opcionalmente Ninja. Abrir PowerShell en la raíz:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cmake -S . -B build/cpu -G "Visual Studio 17 2022" -A x64
cmake --build build/cpu --config Release
.\.venv\Scripts\python.exe main.py --backend native
```

Alternativamente desde **x64 Native Tools Command Prompt for VS 2022** con Ninja instalado, usar `cmake --preset cpu` y `cmake --build --preset cpu`. Si ya existe una carpeta build generada con otro generador, eliminar sólo esa carpeta de compilación antes de cambiar de generador.

Para CUDA, primero actualizar el controlador a uno compatible con el Toolkit elegido; comprobar `nvidia-smi`, `nvcc --version` y `where.exe nvcc`. El Toolkit 12.2 requiere un compilador host compatible (MSVC 193x, según la guía NVIDIA 12.2; un v143 demasiado reciente puede requerir un Toolkit más reciente o instalar un toolset compatible en paralelo). Para RTX 3060, objetivo 86:

```powershell
cmake -S . -B build/cuda -G "Visual Studio 17 2022" -A x64 -DRENDERER_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=86
cmake --build build/cuda --config Release
.\.venv\Scripts\python.exe main.py --backend cuda --render cuda.png
$env:RENDERER_REQUIRE_CUDA='1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Linux (Ubuntu/Debian)

```bash
sudo apt install build-essential cmake ninja-build python3-venv python3-tk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cmake --preset cpu
cmake --build --preset cpu
OMP_NUM_THREADS=4 python main.py --backend native
```

Fedora: `sudo dnf install gcc-c++ cmake ninja-build python3-tkinter libgomp` y repetir desde la creación del venv. CUDA requiere una distribución y compilador host soportados por la versión concreta del Toolkit; no instalar el Toolkit en un equipo sin NVIDIA sólo para usar el modo CPU.

```bash
nvidia-smi
nvcc --version
cmake --preset cuda
cmake --build --preset cuda
python main.py --backend cuda --render cuda.png
RENDERER_REQUIRE_CUDA=1 python -m unittest discover -s tests -v
```

El preset CUDA fija `86` para RTX 3060. Para otra tarjeta, cambiar el objetivo con `cmake --preset cuda -DCMAKE_CUDA_ARCHITECTURES=...`. Puede usarse una lista compatible con el Toolkit o `native` en una máquina con GPU accesible. Para CUDA en Linux, consultar la guía de NVIDIA antes de elegir GCC.

## Ejecución y benchmarking

```bash
python main.py --backend reference
python main.py --backend auto
python main.py --backend native --mode Phong --width 1280 --height 720 --render cpu.png
python benchmark.py --backend reference native --width 360 --height 360
python benchmark.py --backend reference native cuda --width 1280 --height 720
python -m unittest discover -s tests -v
```

La GUI conserva la caché de 120 imágenes RGB; usar 360×360 para la demostración y exportar resoluciones altas sin GUI. A 1080p la caché puede ocupar aproximadamente 712 MiB más objetos auxiliares. `auto` sólo prueba disponibilidad inicial. Si falla la carga de una DLL por dependencias, comprobar arquitectura x64, Visual C++ Runtime y controlador; usar `reference` si no se puede resolver. Las bibliotecas se buscan en `build/cpu/bin/Release` y `build/cuda/bin/Release`. Se pueden especificar rutas completas mediante `RENDERER_CPU_LIBRARY` o `RENDERER_CUDA_LIBRARY`.

## Diseño

El pipeline Python prepara vértices con atributos y recorta polígonos homogéneos. La capa `viewer/native_backend.py` convierte a coordenadas de pantalla, prepara listas de triángulos por bloque (CSR) y llama una vez por cuadro a la biblioteca nativa. El núcleo `native/pixel.hpp` compartido por CPU y CUDA resuelve visibilidad por píxel con una profundidad local (equivalente a Z-buffer para geometría opaca); sólo sombrea el ganador. Los tiles tienen propiedad exclusiva del framebuffer, evitando carreras en RGB/profundidad. No se exporta un mapa de profundidad separado en los aceleradores. Se utiliza float64 para paridad numérica; en GPU de consumo se debe evaluar float32, buffers persistentes, transferencias y binning GPU antes de afirmar una aceleración. El backend CUDA actual asigna/copia buffers por cuadro; es una línea base experimental, no una versión optimizada final.

Referencias: https://docs.nvidia.com/cuda/archive/12.2.2/cuda-installation-guide-microsoft-windows/ ; https://docs.nvidia.com/cuda/archive/12.2.2/cuda-toolkit-release-notes/ ; https://cmake.org/cmake/help/latest/prop_tgt/CUDA_ARCHITECTURES.html
