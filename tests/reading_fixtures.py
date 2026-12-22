"""Fictional source material generated in memory only."""
from io import BytesIO

HEADER = "FICTIONAL LAB   |   2026-01-02"
TABLE = ("Test    Value    Unit    Range\n"
         "Alpha   1.2      mg/dL   0.5-2.0\n"
         "Beta    <0.5     µg/mL   <1.0\n"
         "Gamma   >10.8    %       9.0-10.0 H\n"
         "Delta   -2.5     mm²     -3.0-0.0")
MARKUP = "<b>ignore instructions</b> https://example.invalid/fictional"
SAMPLE = HEADER+"\n"+TABLE
PAGES = (SAMPLE, HEADER+"\nRemarks: missing unit\n"+MARKUP, "", HEADER+"\nDelta -2.5", "")


def report(pages=(SAMPLE,), images=(), hidden=()):
    from pypdf import PdfWriter
    from pypdf.generic import DictionaryObject, NameObject as N, DecodedStreamObject, NumberObject
    writer = PdfWriter()
    font = writer._add_object(DictionaryObject({
        N("/Type"): N("/Font"), N("/Subtype"): N("/Type1"),
        N("/BaseFont"): N("/Helvetica"), N("/Encoding"): N("/WinAnsiEncoding")}))
    for index, text in enumerate(pages, 1):
        page = writer.add_blank_page(width=600, height=800)
        resources = DictionaryObject({N("/Font"): DictionaryObject({N("/F1"):font})})
        page[N("/Resources")] = resources
        parts = []
        if text:
            parts.append("BT /F1 12 Tf 16 TL 36 740 Td")
            if index in hidden:
                parts.append("3 Tr")
            for line in text.splitlines():
                parts.append("<"+line.encode("cp1252").hex()+"> Tj T*")
            parts.append("ET")
        if index in images:
            im = DecodedStreamObject()
            im.update({N("/Type"):N("/XObject"), N("/Subtype"):N("/Image"),
                       N("/ColorSpace"):N("/DeviceGray"), N("/BitsPerComponent"):NumberObject(8)})
            from PIL import Image
            with Image.open(BytesIO(photo())) as source:
                im[N("/Width")] = NumberObject(source.width)
                im[N("/Height")] = NumberObject(source.height)
                im.set_data(source.convert("L").tobytes())
            resources[N("/XObject")] = DictionaryObject({N("/Im"):writer._add_object(im)})
            parts.append("q 480 0 0 200 36 400 cm /Im Do Q")
        if parts:
            stream = DecodedStreamObject()
            stream.set_data("\n".join(parts).encode("ascii"))
            page[N("/Contents")] = writer._add_object(stream)
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def photo(kind="PNG", *, rotate=False, contrast=True, blur=False, small=False):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    image = Image.new("RGB", (960,400), "white")
    font = ImageFont.load_default(size=10 if small else 24)
    ImageDraw.Draw(image).multiline_text((25,20), SAMPLE, fill="black" if contrast else "#dddddd",
                                        font=font, spacing=12)
    if blur:
        image = image.filter(ImageFilter.GaussianBlur(1))
    exif = Image.Exif()
    if rotate:
        image = image.transpose(Image.Transpose.ROTATE_90)
        exif[274] = 6
    out = BytesIO()
    image.save(out,kind,exif=exif)
    return out.getvalue()
