"""Physical CD jewel-case insert for an optional song cover."""
COVER_STAGE_SIZE=(1680,720)

# No cable route or instrument occupies this dedicated part of the tabletop.
CASE_BOX=(1323,201,315,295)
ART_BOX=(1358,216,262,262)


def _tape_lines(title, width):
    """Fit ordinary titles in a few strips; wrap unusually long words, too."""
    from textwrap import wrap
    from .chalk import _label

    title=" ".join(title.split())
    if not title:
        return 20, ()
    sizes=(23,20,17,14,11,8)
    for size in sizes[:3]:
        if _label(title,size,True)[0]<=width:
            return size,(title,)
    for size in sizes:
        limit=max(1,int(width/(size*.94)))
        lines=wrap(title,width=limit,break_long_words=True,break_on_hyphens=False)
        if len(lines)<=4 and all(_label(line,size,True)[0]<=width for line in lines):
            return size,lines
    lines=wrap(title,width=max(1,int(width/8)),break_long_words=True,break_on_hyphens=False)
    if len(lines)>9:
        lines=lines[:9]
        lines[-1]=lines[-1][:-3]+"..."
    return 8,lines


def paint_jewel_case(image, cover=None, *, title=""):
    """Place the supplied cover in clear plastic without retouching the artwork."""
    from PIL import Image, ImageDraw, ImageFilter

    x,y,w,h=CASE_BOX
    ax,ay,aw,ah=ART_BOX

    # Directional shadow with a softer distant penumbra.
    shadow=Image.new('L',(w+50,h+50))
    sd=ImageDraw.Draw(shadow)
    sd.rounded_rectangle((17,18,w+24,h+26),radius=7,fill=147)
    shade=Image.new('RGB',shadow.size,(24,22,19))
    image.paste(shade,(x-11,y-9),shadow.filter(ImageFilter.GaussianBlur(7)))

    # Dark tray and its ridged spine are visible through the polycarbonate.
    d=ImageDraw.Draw(image)
    d.rounded_rectangle((x,y,x+w-1,y+h-1),radius=7,fill='#313636',outline='#e4eae6',width=2)
    d.rounded_rectangle((x+4,y+5,x+w-5,y+h-6),radius=4,outline='#8a9997',width=1)
    d.rectangle((x+7,y+8,x+28,y+h-9),fill='#24292a')
    for i in range(x+8,x+29,3):
        d.line((i,y+12,i,y+h-13),fill='#515b5b')
    for yy in (y+36,y+h-50):
        d.rounded_rectangle((x+3,yy,x+15,yy+17),radius=2,fill='#5a6662',outline='#a0aaa4')
    d.rectangle((ax-3,ay-3,ax+aw+2,ay+ah+2),fill='#171b1c',outline='#9ea39c')
    d.line((x+36,y+7,x+w-14,y+7),fill='#e6ece3')
    d.line((x+w-7,y+12,x+w-7,y+90),fill='#e6ece3')
    d.line((x+35,y+h-8,x+w-12,y+h-8),fill='#6e7977')

    if cover is not None:
        _paint_cover(image,cover)
    else:
        # No paper insert, just a blank molded tray and a handwritten tape title.
        from .chalk import tape_label
        d.rounded_rectangle((ax+2,ay+2,ax+aw-3,ay+ah-3),radius=4,
                            fill='#2d3232',outline='#454e4d')
        d.rectangle((ax+8,ay+8,ax+aw-9,ay+ah-9),outline='#262b2b')
        size,lines=_tape_lines(title,aw-40)
        step=size+17
        for i,line in enumerate(lines):
            yy=ay+(ah-(len(lines)-1)*step-size)//2+i*step
            tape_label(d,(ax+aw//2+(2 if i%2 else -2),yy),line,size=size,anchor='mt')

    # Clear retaining tabs and small, white highlights stay outside the art.
    for yy in (ay+37,ay+ah-65):
        d.rounded_rectangle((x+w-16,yy,x+w-6,yy+21),radius=2,
                            fill='#71817e',outline='#c3cbc3')
        d.line((x+w-14,yy+2,x+w-8,yy+2),fill='#f1f2e8')


def _paint_cover(image,cover):
    from PIL import Image

    ax,ay,aw,ah=ART_BOX
    # Keep the entire framing, including pixel-art boundaries on enlargement.
    rgba=cover.convert('RGBA')
    cw,ch=rgba.size
    if cw>aw or ch>ah:
        scale=min(aw/cw,ah/ch)
        rgba=rgba.resize((max(1,round(cw*scale)),max(1,round(ch*scale))),Image.Resampling.LANCZOS)
    elif cw<aw and ch<ah:
        scale=min(aw/cw,ah/ch)
        rgba=rgba.resize((max(1,round(cw*scale)),max(1,round(ch*scale))),Image.Resampling.NEAREST)
    xx=ax+(aw-rgba.width)//2
    yy=ay+(ah-rgba.height)//2
    image.paste(rgba,(xx,yy),rgba)
