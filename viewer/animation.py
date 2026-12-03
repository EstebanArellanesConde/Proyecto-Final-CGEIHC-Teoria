FPS=24
DURATION=5
FRAME_COUNT=FPS*DURATION

def pose(frame):
    """120 muestras, sin duplicar el último cuadro; giro completo por eje."""
    t=(frame%FRAME_COUNT)/FRAME_COUNT
    return (360*t,720*t,360*t)
