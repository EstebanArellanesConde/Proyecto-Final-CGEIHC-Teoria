"""Best-effort Windows system DPI awareness, before creating Tk."""
import sys


def enable_dpi_awareness(platform=None, windll=None):
    platform = sys.platform if platform is None else platform
    if platform != 'win32':
        return False
    if windll is None:
        try:
            import ctypes
            windll = ctypes.windll
        except (ImportError, AttributeError):
            return False
    try:
        if windll.shcore.SetProcessDpiAwareness(1) == 0:
            return True
    except (OSError, AttributeError):
        pass
    try:
        return bool(windll.user32.SetProcessDPIAware())
    except (OSError, AttributeError):
        return False
