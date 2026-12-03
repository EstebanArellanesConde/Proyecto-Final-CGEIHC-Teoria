# Render Studio 0.5 — workspace interactivo

Compare es la vista inicial: Wireframe, Lambert, Gouraud, Phong y Blinn-Phong comparten pose, zoom, cámara, iluminación y backend. La sexta vista muestra la diferencia máxima por canal entre Phong y Blinn-Phong, amplificada ×12. Δ indica la diferencia absoluta media RGB respecto a Phong sobre la unión de píxeles ocupados, no una medida de calidad física.

![Compare](workspace-compare.png)

## Controles

- Arrastrar en cualquier viewport: rotación del modelo en X/Y en torno a su centro. Shift + arrastrar horizontalmente: rotación Z.
- Rueda: zoom de proyección (0.4–2.5×). No escala la geometría ni mueve la fuente de luz.
- Frente, Lado, Arriba: orientaciones predefinidas. Home / Restablecer: pose inicial y zoom.
- Doble clic en un viewport de sombreado: Inspect. Ctrl+D: volver a Compare.
- Ctrl+O: abrir OBJ. Ctrl+S: guardar PNG (lámina comparativa en Compare, imagen en Inspect).
- F5: reproducir/pausar animación de 120 cuadros, 5 s, 24 FPS nominales; cambia a Inspect. Esc: detener. Exportar GIF usa el modo seleccionado.

![Inspect](workspace-inspect.png)

## Diseño y rendimiento

Paleta inspirada en PwC, sin afiliación ni uso de su logotipo: fondo #171717, panel #242424, control #2D2D2D, borde #464646, acción #FFB600, interacción #EB8C00 y diferencia rosada. Se conserva el color original del modelo. Inspiración de diseño: jerarquía y herramientas compactas de aplicaciones de escritorio, no dependencia de Vercel, Cursor o SwiftUI.

Los cinco modos se calculan por un trabajador de fondo, en secuencia, y se presentan juntos: no son cinco kernels GPU simultáneos. Se agrupan eventos de arrastre para renderizar la pose más reciente sin crear una cola ilimitada. No se garantiza una frecuencia de 60 FPS. La interfaz no usa OpenGL ni un motor de renderizado 3D. El zoom modifica la proyección homogénea. Wireframe usa DDA vectorizado sobre aristas únicas de triángulos completamente incluidos; los parcialmente recortados conservan el recorte homogéneo y el DDA original. Se pueden producir pequeñas diferencias de redondeo en los bordes con respecto a v0.3.

La GUI utiliza `auto` cuando no se especifica backend; las exportaciones CLI siguen usando `reference` por omisión. Para la entrega académica: `python main.py --backend reference`. C++ y CUDA son extensiones opcionales.

## Validación local

Linux, Python 3.13.5, C++ con OpenMP, 4 hilos: 22 pruebas aprobadas, 1 omitida (CUDA), 15 subtests aprobados. Pruebas GUI con Xvfb: cinco vistas, arrastre sincronizado, zoom, reset, Inspect, animación y cambio de modelo/backend. No se ha validado esta versión en Windows, macOS ni CUDA; CI v0.5 y Ruff están pendientes. 

Medianas de 24 poses a 360×360 en el entorno de pruebas, no en el Acer del usuario: Wireframe reference 3.72 ms, native 3.81 ms; native Lambert 13.87 ms, Gouraud 14.03 ms, Phong 14.37 ms, Blinn-Phong 14.13 ms. La latencia del conjunto depende del hardware y no equivale a FPS de presentación.

```bash
OMP_NUM_THREADS=4 RENDERER_REQUIRE_NATIVE=1 python -m pytest -q
OMP_NUM_THREADS=4 python -m scripts.smoke_workspace
```


**0.6 update:** Inspect is the default; see [interaction notes](INTERACTION_V06.md) for virtual trackball and material controls.
