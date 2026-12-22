"""Transient grayscale preprocessing. No OCR or persistence."""
from io import BytesIO
from statistics import median
from .config import LIMITS


def small_print(gray):
    """Estimate line heights on compact light-background images without changing pixels."""
    if max(gray.size) > 1040:
        return False
    low, high = gray.getextrema()
    if high - low < 20:
        return False
    with gray.point(lambda p: 255 if p < low + (high-low)*0.55 else 0) as mask:
        rows = mask.getprojection()[1]
    heights, height = [], 0
    for ink in [*rows, 0]:
        if ink:
            height += 1
        elif height:
            if height > 2:
                heights.append(height)
            height = 0
    return len(heights) >= 3 and median(heights) <= 11


def prepare(data, kind, *, denoise=False):
    from PIL import Image, ImageOps, ImageFilter, ImageEnhance
    from .probe import check_image
    if kind not in ("png", "jpeg") or len(data) > LIMITS.max_bytes or not check_image(
            data, kind, LIMITS.max_side, LIMITS.max_pixels):
        raise ValueError("invalid_image")
    with Image.open(BytesIO(data), formats=[kind.upper()]) as original:
        # Downsize only large inputs. Never threshold or sharpen away small marks.
        original.thumbnail((2600, 2600), Image.Resampling.LANCZOS)
        ImageOps.exif_transpose(original, in_place=True)
        if "A" in original.getbands() or "transparency" in original.info:
            with original.convert("RGBA") as rgba:
                gray = Image.new("L", original.size, 255)
                gray.paste(rgba.convert("L"), mask=rgba.getchannel("A"))
        else:
            gray = original.convert("L")
    with gray:
        low, high = gray.getextrema()
        if small_print(gray):
            return gray.resize(tuple(int(axis*2.5) for axis in gray.size), Image.Resampling.LANCZOS)
        # Gentle contrast only for a narrow tonal range. Optional low-weight smoothing.
        adjusted = ImageEnhance.Contrast(gray).enhance(1.12 if high-low < 100 else 1.0)
    if not denoise:
        return adjusted
    with adjusted, adjusted.filter(ImageFilter.GaussianBlur(0.5)) as softened:
        return Image.blend(adjusted, softened, 0.1)
