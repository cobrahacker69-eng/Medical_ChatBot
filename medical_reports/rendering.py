"""Rasterize one page at a time. Never initialize forms or execute actions."""
from math import ceil, isfinite, sqrt


def render(data, index):
    import pypdfium2 as pdfium
    with pdfium.PdfDocument(data) as document:
        page = document[index]
        try:
            width, height = page.get_size()
            if not all(isfinite(x) and 1 <= x <= 14400 for x in (width, height)):
                raise ValueError("page_dimensions")
            scale = min(200/72, 2599/max(width,height), sqrt(5_980_000/(width*height)))
            if ceil(width*scale)*ceil(height*scale) > 6_000_000:
                raise ValueError("render_budget")
            bitmap = page.render(scale=scale, grayscale=True, draw_annots=False, may_draw_forms=False)
            try:
                if bitmap.width * bitmap.height > 6_000_000:
                    raise ValueError("render_budget")
                with bitmap.to_pil() as image:
                    return image.convert("L")
            finally:
                bitmap.close()
        finally:
            page.close()
