"""Report runtime backend availability, not merely hardware presence."""
import json
import os
import platform
import sys
from pathlib import Path
from viewer import native_backend


def collect():
    backends = {'reference': {'available': True, 'custom_material': True}}
    for name in ('native', 'cuda'):
        try:
            lib = native_backend.library(name)
            backends[name] = {'available': True, 'library': str(lib._name),
                              'custom_material': hasattr(lib, 'render_pixels_v2')}
        except RuntimeError as exc:
            backends[name] = {'available': False, 'reason': str(exc)}
    return {'os': platform.platform(), 'machine': platform.machine(),
            'logical_cpus': os.cpu_count(), 'python': platform.python_version(),
            'frozen': bool(getattr(sys, 'frozen', False)),
            'auto': native_backend.choose('auto')[0], 'backends': backends}


def write_diagnostics(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(collect(), indent=2), encoding='utf-8')
