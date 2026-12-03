# CGEIHC Render Studio — visualizador 3D por software

**Computación Gráfica e Interacción Humano-Computadora** — Proyecto final  
**Profesor:** Zian Fanti · **Entrega:** 3 de diciembre de 2026  
**Integrantes:** completar con los nombres de los dos miembros del equipo.

Implementación educativa de un pipeline de renderizado en CPU. No emplea OpenGL, MeshLib, Open3D ni un motor 3D. NumPy realiza operaciones matemáticas; Tkinter y Pillow sólo presentan o exportan el framebuffer RGB. La botella de prueba es una malla de revolución original generada por `assets/generate_bottle.py`, con 282 vértices y 560 triángulos.

![Interfaz de Render Studio ejecutada en Linux](docs/studio-preview.png)

## Ejecutable Windows x64

En GitHub, abrir **Actions → Windows executable → ejecución exitosa → Artifacts → RenderStudio-Windows-x64**. Extraer el ZIP y ejecutar `RenderStudio.exe`. La aplicación incorpora Python, NumPy, Pillow, Tkinter, los modelos de prueba y un backend C++ CPU opcional (sin OpenMP en el paquete para reducir dependencias). No requiere CUDA, Python ni un IDE instalados. El ejecutable no está firmado; Windows podría mostrar una advertencia de reputación. Verificar la procedencia y el hash de la compilación antes de ejecutarlo. La construcción y prueba del EXE están configuradas, pero requieren una primera ejecución exitosa de CI en Windows.

Para producirlo localmente en Windows con Python 3.12 x64, CMake y Visual Studio 2022 Build Tools (Desktop development with C++):

```powershell
py -3.12 -m venv .venv
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build_windows.ps1 -Python .venv\Scripts\python.exe
```

Resultado esperado: `dist/RenderStudio.exe`.

## Instalación

Python 3.11+ recomendado. En Windows (PowerShell):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

En Ubuntu/Debian:

```bash
sudo apt install python3-venv python3-tk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

En Fedora, instalar `python3-tkinter` si no está disponible. Tkinter forma parte de la distribución habitual de Python para Windows; no se instala con pip.

## Uso

1. Ejecutar `main.py`. La botella se carga automáticamente.
2. Elegir Wireframe, Lambert, Gouraud, Phong o Blinn-Phong. Los botones de radio hacen que los modos sean mutuamente excluyentes; seleccionar Wireframe desactiva la iluminación.
3. Pulsar **Reproducir** o F5. Se calculan los 120 cuadros del modo seleccionado en un hilo de trabajo y luego se reproducen a una cadencia objetivo de 24 FPS. Pausar con F5, detener con Esc y desplazar el control de la línea de tiempo para inspeccionar un cuadro.
4. Abrir otro OBJ simple mediante **Abrir OBJ** (Ctrl+O), o cargar la botella o el cubo incluidos.
5. El inspector permite seleccionar el backend; si no está disponible se informa sin cerrar el programa. **Guardar PNG** (Ctrl+S) guarda el cuadro actual; **Exportar GIF** calcula y guarda un ciclo completo.
6. El modo `reference` es el predeterminado y cumple la consigna Python. Los modos nativos son extensiones opcionales.

Exportación de un cuadro sin entorno gráfico:

```bash
python main.py --render botella.png --mode Phong --angles 15 25 10
python main.py --render wire.png --mode Wireframe
python main.py --obj assets/bottle.obj --mode Gouraud
```

## Arquitectura

```mermaid
flowchart TD
  A[Archivo OBJ] --> B[mesh.py: vértices, caras y normales]
  B --> C[object_space: normalización y coordenadas homogéneas]
  C --> D[world_space: matriz M]
  AN[animation.py: ángulos] --> D
  D --> E[camera_space: matriz V]
  E --> F[clip_space: matriz P y recorte]
  F --> G[viewport: NDC a píxeles]
  G --> H[rasterizer.py: baricéntricas y Z-buffer]
  L[Lambert / Gouraud / Phong / Blinn-Phong] --> H
  H --> I[Framebuffer RGB]
  I --> J[gui.py: Tkinter y Pillow]
```

| Archivo | Responsabilidad |
|---|---|
| `viewer/mesh.py` | Lee v, vn, f; triangula polígonos convexos; estima normales ponderadas por área si no se proporcionan. |
| `viewer/transforms/object_space.py` | Centra y normaliza el modelo; agrega coordenada homogénea. |
| `viewer/transforms/world_space.py` | M = T Rz Ry Rx S; transforma vértices y calcula inversa transpuesta para normales. |
| `viewer/transforms/camera_space.py` | Matriz look-at de cámara derecha. |
| `viewer/transforms/clip_space.py` | Proyección en perspectiva y recorte homogéneo en seis planos. |
| `viewer/transforms/viewport.py` | División en perspectiva y transformación a píxeles. |
| `viewer/lighting/lambert.py` | Iluminación plana, una evaluación por cara. |
| `viewer/lighting/gouraud.py` | Iluminación Phong en vértices e interpolación de colores. |
| `viewer/lighting/phong.py` | Reflexión especular con vector reflejado. |
| `viewer/lighting/blinn_phong.py` | Reflexión especular con half-vector. |
| `viewer/lighting/common.py` | Material, luz, cámara y utilidades compartidas. |
| `viewer/rasterizer.py` | DDA para aristas; rasterización por coordenadas baricéntricas, Z-buffer y atributos corregidos por perspectiva. |
| `viewer/renderer.py` | Orquesta todo el pipeline y devuelve una imagen RGB de 360 × 360. |
| `viewer/animation.py` | Secuencia determinista de 120 poses. |
| `viewer/gui.py` | Controles, presentación y caché temporal de imágenes. |

## Fundamento matemático

Se emplean vectores columna conceptuales: `v_clip = P V M v_obj`. En NumPy, los vértices se guardan como filas; por ello se multiplican por la transpuesta de cada matriz. La cámara está en (0,0,3.6), apunta al origen, con FOV vertical de 45°, plano cercano 0.1 y lejano 30. Se recorta contra `-w <= x,y,z <= w` antes de dividir por w.

El rasterizador calcula pesos baricéntricos de cada centro de píxel. La profundidad NDC se interpola linealmente; los atributos del mundo se interpolan con pesos corregidos por perspectiva `b_i / w_i / sum(b_j / w_j)`. El Z-buffer conserva el fragmento de menor profundidad. No se realiza backface culling.

Sea N la normal unitaria, L la dirección hacia la luz, V la dirección hacia la cámara, R = 2(N·L)N − L y H = normalize(L + V). La iluminación se calcula en espacio del mundo.

- **Lambert plano:** `base * (Ka + Kd max(N·L, 0))` en el centro de cada triángulo.
- **Gouraud:** evalúa el modelo de iluminación Phong en las esquinas del triángulo e interpola los colores.
- **Phong:** interpola posiciones y normales, renormaliza N y calcula el término especular `Ks max(R·V, 0)^n` por fragmento.
- **Blinn-Phong:** sustituye el término especular por `Ks max(N·H, 0)^m`, con m = 4n como aproximación para comparar anchos de reflejo.
- En ambos modelos especulares, se anula la contribución especular si N·L <= 0. Valores: Ka=0.17, Kd=0.78, Ks=0.48 y n=32.

### Animación

Para el cuadro k, con k en [0,119], se define t=k/120 y se calculan los ángulos `(360t, 720t, 360t)` en grados. La rotación combina una vuelta en X, dos en Y y una en Z. El cuadro 120 coincide con el 0, por lo que no se duplica el extremo. El índice de reproducción se obtiene del reloj monotónico, `floor(elapsed * 24) % 120`, con presentación de imágenes precalculadas. La cadencia real de pantalla depende del sistema operativo y de Tkinter; no se garantiza tiempo real duro.

## Pruebas

```bash
python -m pip install -e ".[dev]"
python -m pytest -v
```

Se prueban lectura OBJ, normales, triangulación, matrices, cámara, proyección, recorte, interpolación de atributos en los bordes, Z-buffer, rangos de iluminación, cinco modos diferentes y periodicidad de la secuencia. No se necesita ventana para estas pruebas.

## Límites y decisiones de diseño

- OBJ simple con caras triangulares o polígonos convexos; no soporta materiales MTL, texturas, caras cóncavas ni grupos de suavizado. Se aceptan índices relativos y normales explícitas; los índices de textura se ignoran.
- Wireframe muestra todas las aristas trianguladas, incluso las ocultas. Es una representación de la malla, no un algoritmo de eliminación de líneas ocultas.
- Material opaco de color azul, sin transparencia, sombras proyectadas ni reflejos ambientales. No se solicitó simulación óptica del plástico.
- Se usa una sola luz puntual sin atenuación, cámara fija y resolución de 360 × 360; estos parámetros no están prescritos por la consigna.
- La animación se precalcula por modo (~45 MiB de RGB para 120 cuadros) para evitar que el tiempo de rasterización impida alcanzar la cadencia nominal. La interfaz conserva un modo en caché. En equipos lentos se pueden omitir cuadros de presentación para conservar el periodo de cinco segundos.
- Se recomienda comprobar en el equipo de exposición la reproducción y preparar evidencia de los cinco modos.

## División sugerida del trabajo

| Integrante 1 | Integrante 2 |
|---|---|
| Parser OBJ, geometría, matrices, recorte, viewport y Z-buffer | Iluminación, interfaz, animación y presentación |
| Pruebas geométricas | Pruebas de iluminación y animación |

Ambos: integración, revisión del código, demostración y documentación. Esta asignación es una propuesta, no un registro de contribuciones realizadas.

## Extensión híbrida multiplataforma

Esta versión incluye un backend CPU C++ opcional y un backend CUDA experimental. El modo por defecto continúa siendo el renderizador Python original. Consulta [BUILD.md](BUILD.md) para Windows/Linux, selección de backend, limitaciones y pruebas. Los resultados del nuevo backend están en [HYBRID_RESULTS.md](HYBRID_RESULTS.md).

## CI, pruebas y evidencia reproducible (v0.3.0)

Desde la raíz del repositorio, después de activar el entorno virtual:

```bash
python -m pip install -e ".[dev]"
ruff check .
python -m pytest
python main.py --backend reference --gif artifacts/bottle.gif --width 240 --height 240
```

El GIF contiene 120 muestras de la trayectoria; sus retardos de 40/50 ms suman 5 segundos (GIF sólo representa centésimas de segundo). El visor real mantiene su objetivo de 24 FPS. También se incluye `assets/cube.obj` para depuración.

GitHub Actions comprueba el backend de referencia y compila C++ en Windows/Linux para Python 3.12/3.14. Publica evidencia y bibliotecas como artefactos temporales, no como instalaciones listas para producción. Consulta [docs/CI_CD.md](docs/CI_CD.md) y [BUILD.md](BUILD.md). CUDA se valida localmente; la implementación de referencia sigue siendo la opción por defecto y no necesita C++ ni NVIDIA.

El workflow `windows-package.yml` compila el ejecutable de Windows de forma independiente, comprueba dos renderizados del binario desde un directorio temporal y publica el EXE, la licencia y dos PNG como artefacto. No requiere GPU ni secretos adicionales.
