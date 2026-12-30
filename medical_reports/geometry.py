"""Raster operations run only in the restricted extraction process."""


def align(gray, capture=None):
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    im=gray.rotate(capture['rotation'],expand=True) if capture else gray.copy()
    probe=im.copy()
    probe.thumbnail((540,540))
    # Estimate background on tiles. Compensate for broad illumination gradients.
    background=probe.resize((10,10),Image.Resampling.BOX).filter(
        ImageFilter.MaxFilter(3))
    lo,hi=background.getextrema()
    if hi-lo>45 and lo>90:
        im=ImageChops.subtract(im,background.resize(im.size),offset=245)
        probe=im.resize(probe.size)
    if min(probe.size)<155:
        return im
    def projection(frame):
        return list(frame.resize((1,frame.height),Image.Resampling.BOX).get_flattened_data())
    def score(frame):
        return sum((255-p)**2 for p in projection(frame))/frame.height
    base=score(probe)
    sideways=probe.transpose(Image.Transpose.ROTATE_270)
    if not capture and probe.height>probe.width*1.25 and score(sideways)>base*1.12:
        im=im.transpose(Image.Transpose.ROTATE_270)
        probe=sideways
        base=score(probe)
    best,angle=max((score(probe.rotate(a,fillcolor=255)),a) for a in (-5,-4,-3,-2,-1,-.5,.5,1,2,3,4,5))
    if best>base*1.10 and max(im.size)<2350:
        if capture is not None:
            capture['skew']=angle
        im=im.rotate(angle,expand=True,resample=Image.Resampling.BICUBIC,fillcolor=255)
    # Suppress grid rules only when both axes contain repeated long strokes.
    ys=[y for y,p in enumerate(projection(im)) if p<65]
    xs=[x for x,p in enumerate(projection(im.transpose(Image.Transpose.ROTATE_90))) if p<65]
    if 2<=len(ys)<=80 and 2<=len(xs)<=60:
        draw=ImageDraw.Draw(im)
        for y in ys:
            draw.line((0,y,im.width,y),fill=255)
        for x in xs:
            draw.line((im.width-1-x,0,im.width-1-x,im.height),fill=255)
    return im


def evidence(engine,image,words):
    from base64 import b64encode
    from .spatial import bands
    from PIL import ImageOps
    crops=[]
    for row in bands(words)[:9]:
        x=max(0,min(w[4] for w in row)-5)
        y=max(0,min(w[5] for w in row)-4)
        r=min(image.width,max(w[4]+w[6] for w in row)+5)
        b=min(image.height,max(w[5]+w[7] for w in row)+4)
        if not 0<b-y<=125 or r<=x:
            continue
        with image.crop((x,y,r,b)) as region:
            region.thumbnail((430,28))
            crops.append([x,y,r,b,*region.size,b64encode(region.tobytes()).decode("ascii")])
    with ImageOps.autocontrast(image) as alt:
        second=engine.recognize(alt,mode=4)[0][:2400]
    return [second,crops]


def validate_extra(extra,size):
    from base64 import b64decode
    if len(extra)==3:
        from .precision import validate_checks
        validate_checks(extra[2],size)
    elif len(extra)!=2:
        raise ValueError("invalid_comparison")
    text,crops=extra[:2]
    if type(text)!=str or len(text)>2400 or type(crops)!=list or len(crops)>9:
        raise ValueError("invalid_comparison")
    for x,y,r,b,w,h,data in crops:
        if (not all(type(v)==int for v in (x,y,r,b,w,h)) or
                not 0<=x<r<=size[0] or not 0<=y<b<=size[1] or
                not 0<w<=430 or not 0<h<=28 or type(data)!=str or
                len(b64decode(data,validate=True))!=w*h):
            raise ValueError("invalid_crop")
