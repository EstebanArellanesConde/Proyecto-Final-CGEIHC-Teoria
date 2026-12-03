# Verificación realizada

Entorno de ejecución de pruebas: Linux, Python con NumPy 2.3.5 y Pillow 12.3.0; Tkinter mediante Xvfb.

- `python -m unittest discover -s tests -v`: 9 pruebas aprobadas.
- `python -m compileall -q main.py viewer assets tests`: correcto.
- Exportación PNG sin ventana: correcta.
- Prueba de interfaz con Xvfb: inicio, activación de Phong, precálculo de 120 imágenes, reproducción durante un ciclo, desactivación y cierre correctos. El precálculo tardó aproximadamente 10.07 s en ese entorno y se observaron los 120 índices de cuadro durante el ciclo. No es una medición física del refresco del monitor ni una garantía para otros equipos.

Pendiente: probar el proyecto en el equipo de entrega y verificar visualmente la interfaz y la cadencia de presentación en ese equipo.
