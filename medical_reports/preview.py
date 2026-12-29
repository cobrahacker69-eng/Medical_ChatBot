"""Preview pixels only, within the same restricted child and wire limit."""
from io import BytesIO


def png(body,kind,index,limit):
    from PIL import Image, ImageOps
    from .rendering import render
    from .image_processing import prepare
    from .geometry import align
    _,fmt,mode,rotation,*point=kind.split("-")
    if fmt=="pdf":
        frame=render(body,index)
    elif mode=="source":
        with Image.open(BytesIO(body),formats=[fmt.upper()]) as original:
            ImageOps.exif_transpose(original,in_place=True)
            if "A" in original.getbands() or "transparency" in original.info:
                with original.convert("RGBA") as rgba:
                    frame=Image.new("L",rgba.size,255)
                    frame.paste(rgba.convert("L"),mask=rgba.getchannel("A"))
            else:
                frame=original.convert("L")
    else:
        frame=prepare(body,fmt)
    if mode=="processed":
        with frame:
            frame=align(frame,{"rotation":int(rotation)})
    frame.info.clear()
    if point:
        # A selected native-resolution tile never inherits the overview scale.
        x,y=[int(v)*n//10000 for v,n in zip(point,frame.size)]
        x=max(0,min(x-255,frame.width-510))
        y=max(0,min(y-255,frame.height-510))
        with frame:
            frame=frame.crop((x,y,min(frame.width,x+510),min(frame.height,y+510)))
    with frame:
        # Fall back to a full-page overview if noisy pixels exceed the IPC ceiling.
        for maximum in (4096,1600,900,650):
            frame.thumbnail((maximum,maximum))
            buf=BytesIO()
            frame.save(buf,"PNG")
            if len(buf.getvalue())<=limit:
                return buf.getvalue()
    raise ValueError("preview_limit")
