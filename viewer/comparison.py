"""Reproducible, same-pose comparisons of the five lighting modes."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from viewer.renderer import MODES


def render_comparison(renderer, angles, cancelled=lambda: False, zoom=1.0):
    """Return (mode, RGB framebuffer, milliseconds) for each mode."""
    from time import perf_counter
    results = []
    for mode in MODES:
        if cancelled():
            return []
        start = perf_counter()
        frame = renderer.render(angles, mode, zoom)
        results.append((mode, frame, (perf_counter() - start) * 1000))
    return results


def difference(a, b):
    """Mean absolute RGB difference on pixels occupied by either object."""
    a, b = np.asarray(a), np.asarray(b)
    background = np.array([18, 25, 36])
    mask = np.any(a != background, axis=2) | np.any(b != background, axis=2)
    return float(np.abs(a[mask].astype(float) - b[mask]).mean()) if mask.any() else 0.0


def heatmap(a, b):
    delta = np.max(np.abs(a.astype(np.int16)-b.astype(np.int16)), axis=2)
    amplified = np.clip(delta*12, 0, 255).astype(np.uint8)
    heat = np.zeros((*delta.shape, 3), np.uint8)
    heat[..., 0] = amplified
    heat[..., 1] = amplified//3
    heat[..., 2] = amplified//2
    return heat, int(delta.max())


def comparison_image(results):
    """Create an exportable contact sheet; no 3D graphics library involved."""
    cell, head = 300, 48
    sheet = Image.new('RGB', (cell * 3, head + (cell + 42) * 2), '#171717')
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.load_default(size=17)
        small = ImageFont.load_default(size=13)
    except TypeError:  # Pillow 10.0 compatibility
        font = small = ImageFont.load_default()
    draw.text((16, 14), 'RENDER STUDIO / SHADING LAB', font=font, fill='#f0f5fa')
    ref = next(frame for mode, frame, _ in results if mode == 'Phong')
    for i, (mode, frame, ms) in enumerate(results):
        x, y = i % 3 * cell, head + i // 3 * (cell + 42)
        draw.rectangle((x+5,y+4,x+cell-6,y+cell+34), fill='#2d2d2d')
        image = Image.fromarray(frame)
        image.thumbnail((cell-20, cell-20))
        sheet.paste(image, (x+(cell-image.width)//2, y+8+(cell-20-image.height)//2))
        draw.text((x+13,y+cell-6),mode, font=font,fill='#f0f5fa')
        draw.text((x+13,y+cell+15),f'{ms:.1f} ms  |  Delta RGB: {difference(frame, ref):.2f}',font=small,fill='#dedede')
    x, y = 2*cell, head+cell+42
    blinn = next(frame for mode, frame, _ in results if mode == 'Blinn-Phong')
    heat, maximum = heatmap(ref, blinn)
    preview = Image.fromarray(heat)
    preview.thumbnail((cell-20, cell-20))
    draw.rectangle((x+5,y+4,x+cell-6,y+cell+34), fill='#2d2d2d')
    sheet.paste(preview,(x+(cell-preview.width)//2,y+8+(cell-20-preview.height)//2))
    draw.text((x+13,y+cell-6),'Phong vs. Blinn-Phong',font=font,fill='#f0f5fa')
    draw.text((x+13,y+cell+15),f'Diferencia x12 | max: {maximum}/255',font=small,fill='#dedede')
    return sheet
