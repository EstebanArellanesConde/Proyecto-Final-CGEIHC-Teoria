# Resultados de la extensión híbrida

Compilación real en Linux con GCC 14.2.0, CMake 3.31.6, Python 3.13, OpenMP (OMP_NUM_THREADS=4). Cinco poses (15,25,10), (60,120,60), (110,220,110), (210,420,210), (330,660,330). Tiempo de `Renderer.render`, sin GUI, medianas en ms; no se ejecutó una fase de calentamiento formal en esta medición inicial. No son resultados de la RTX 3060 del usuario.

| Resolución | Modo | Python | C++ | Diferencia RGB máxima |
|---|---|---:|---:|---:|
|360×360|Wireframe|52.45|52.21|0|
|360×360|Lambert|39.09|9.09|0|
|360×360|Gouraud|46.79|9.53|0|
|360×360|Phong|63.34|8.75|0|
|360×360|Blinn-Phong|63.62|9.70|0|
|1280×720|Wireframe|57.07|57.77|0|
|1280×720|Lambert|50.28|17.81|0|
|1280×720|Gouraud|57.52|17.74|0|
|1280×720|Phong|92.73|18.80|0|
|1280×720|Blinn-Phong|89.65|19.28|0|

Todas las imágenes comparadas fueron idénticas en este conjunto. Wireframe no se acelera. Pruebas de Windows y CUDA pendientes; no se ha ejecutado GitHub Actions. El archivo CI prepara compilación y pruebas CPU en ambos sistemas operativos. `benchmark.py` permite repetir mediciones con calentamiento.
