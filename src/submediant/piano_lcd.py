"""An 88-column piano roll driven by resolved note events on the video clock."""
from .component_model import RATE, require

COLUMNS = 88
LOW_KEY = 21
LOOKAHEAD = round(.18*RATE)


def key_rows(notes,left,right,rows):
    """Return top-to-bottom velocity cells, with sounding key gates on the bottom."""
    require(rows in (1,2,3) and 0<=left<=right,'Invalid piano LCD window')
    cells = [[0.]*COLUMNS for _ in range(rows)]
    for note in notes:
        if not note.velocity or note.end_frame<=left or note.start_frame>=right+(rows-1)*LOOKAHEAD:
            continue
        index = 0 if note.start_frame<right else 1+(note.start_frame-right)//LOOKAHEAD
        row = cells[-1-index]
        column = note.pitch-LOW_KEY
        require(0<=column<COLUMNS,'Note outside the piano LCD')
        row[column] = max(row[column],note.velocity)
    return cells


def paint_keys(image,theme,box,rows):
    from PIL import ImageDraw
    draw = ImageDraw.Draw(image)
    x,y,w,h = box
    draw.rounded_rectangle((x,y,x+w-1,y+h-1),radius=6,fill='#071211',
                           outline=theme.excerpt.edge,width=1)
    cell = (w-12)//COLUMNS
    left = x+(w-cell*COLUMNS)//2
    for row,values in enumerate(rows):
        top = y+7+row*11
        active = row==len(rows)-1
        for col,velocity in enumerate(values):
            xx=left+cell*col
            if velocity:
                scale = (.55+.45*velocity)*(1 if active else .60)
                tint = (118,239,216) if active else (110,179,244)
                color = tuple(round(c*scale) for c in tint)
            else:
                color = '#263c3a' if (col+LOW_KEY)%12 in (1,3,6,8,10) else '#1a2e2c'
            draw.rectangle((xx,top,xx+cell-2,top+8),fill=color)
    bottom = y+7+len(rows)*11
    draw.line((left,bottom,left+cell*COLUMNS-2,bottom),fill='#5b9a8f',width=1)
