"""Immutable appearance data, independent of Pillow, songs, and DI."""
from dataclasses import dataclass, fields
from enum import Enum
import re


def _require(condition,message):
    if not condition: raise ValueError(message)


def _color(value):
    _require(isinstance(value,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',value) is not None,
             'Skin colors must use #RRGGBB')


class MaterialStyle(Enum):
    """Surface-material family used by typed skins; independent of audio processing."""
    ANALOG = 'analog'
    DIGITAL = 'digital'
    GLOSS_WOOD = 'gloss-wood'
    GLOSS_BLACK = 'gloss-black'
    MATTE_BLACK='matte-black'
    WHITE_RESIN='white-resin'
    POLISHED_CHROME='polished-chrome'


class SkinStyle(Enum):
    """Select an implemented drawing family; palette changes alone do not add arbitrary geometry."""
    ATOMCORE='atomcore'
    LED_CITY='led-city'
    GUITAR='guitar'
    DIAGNOSTIC='diagnostic'
    AMP='amp'
    MIXER='mixer'
    DRUM_MACHINE='drum-machine'
    BASS='bass'
    CHROME_PEDAL='chrome-pedal'


@dataclass(frozen=True)
class ExcerptPalette:
    """Immutable ``#RRGGBB`` excerpt colors with exactly four source signal colors."""
    background: str
    panel: str
    edge: str
    ink: str
    faint: str
    source_colors: tuple[str,...]

    def __post_init__(self):
        _validate_palette(self)
        _require(len(self.source_colors)==4,'Excerpt palette requires four signal colors')


@dataclass(frozen=True)
class FullSongPalette:
    """Immutable ``#RRGGBB`` bus/text colors and a nonempty source palette for full-song video."""
    ink: str
    faint: str
    music: str
    kit: str
    room: str
    output: str
    source_colors: tuple[str,...]

    def __post_init__(self):
        _validate_palette(self)


def _validate_palette(palette):
    colors=palette.source_colors
    _require(isinstance(colors,(tuple,list)) and len(colors)>0,'Skin source palette must be nonempty')
    object.__setattr__(palette,'source_colors',tuple(colors))
    for item in fields(palette):
        value=getattr(palette,item.name)
        if item.name=='source_colors':
            for color in value: _color(color)
        else: _color(value)


@dataclass(frozen=True)
class SkinDefinition:
    """Immutable named appearance with typed material, renderer family, and palettes.

    Own custom skins in a studio definition or a per-render option. Identity and
    colors do not select DSP behavior. Construction validates names/colors without
    importing Pillow; audio-only use remains independent of video dependencies."""
    id: str
    name: str
    subtitle: str
    material: MaterialStyle
    excerpt: ExcerptPalette
    full_song: FullSongPalette
    style: SkinStyle | None=None

    def __post_init__(self):
        _require(isinstance(self.id,str) and re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',self.id) is not None,'Invalid skin ID')
        _require(all(isinstance(s,str) and s.strip() for s in (self.name,self.subtitle)),'Invalid skin display text')
        _require(isinstance(self.material,MaterialStyle),'Expected typed skin material')
        if self.style is None:
            style={MaterialStyle.ANALOG:SkinStyle.ATOMCORE,MaterialStyle.DIGITAL:SkinStyle.LED_CITY,MaterialStyle.GLOSS_WOOD:SkinStyle.GUITAR,MaterialStyle.GLOSS_BLACK:SkinStyle.GUITAR,MaterialStyle.MATTE_BLACK:SkinStyle.AMP,MaterialStyle.WHITE_RESIN:SkinStyle.BASS,MaterialStyle.POLISHED_CHROME:SkinStyle.CHROME_PEDAL}[self.material]
            object.__setattr__(self,'style',style)
        _require(isinstance(self.style,SkinStyle),'Expected typed skin renderer family')
        _require(isinstance(self.excerpt,ExcerptPalette) and isinstance(self.full_song,FullSongPalette),'Expected typed skin palettes')


ATOMCORE = SkinDefinition('atomcore','ATOMCORE','ANALOG MONITOR / SERIES AT',MaterialStyle.ANALOG,
    ExcerptPalette('#261910','#422c1c','#91653b','#ffe7b4','#d0a877',
                   ('#ffa657','#ffa86c','#ffe0a0','#f78456')),
    FullSongPalette('#ffefce','#dfc49b','#e7bd88','#f0a97c','#d5b98f','#f2d6aa',
                    ('#ffd78b','#ffa562','#bddb95','#ef9882','#eeb172')))
LED_CITY = SkinDefinition('led-city','LED CITY','SPECTRAL PATCHBOARD / SERIES 90',MaterialStyle.DIGITAL,
    ExcerptPalette('#090f19','#142734','#4a7a90','#e1fff6','#80bcc4',
                   ('#4af1b9','#71bfff','#ff89d1','#ffc684')),
    FullSongPalette('#e1fff6','#80bcc4','#4af1b9','#71bfff','#ff89d1','#4af1b9',
                    ('#4af1b9','#71bfff','#ff89d1','#ffc684','#a6b1ff')))


GUITAR = SkinDefinition('guitar','LACQUER GUITAR','SEMI-HOLLOW / GLOSS WOOD',MaterialStyle.GLOSS_WOOD,
    ExcerptPalette('#21100a','#793918','#e3c089','#fff0cf','#e2be89',
                   ('#ffd374','#e8b66c','#9ee4b1','#efc78c')),
    FullSongPalette('#fff0cf','#e2be89','#ffd374','#e8b66c','#9ee4b1','#ffd374',
                    ('#ffd374','#e8b66c','#9ee4b1','#efc78c','#e9a872')),SkinStyle.GUITAR)
PIANO = SkinDefinition('piano','POLISHED EBONY','GRAND PIANO',MaterialStyle.GLOSS_BLACK,
    ExcerptPalette('#0e1014','#15171d','#666e7b','#f3f4f7','#acb4bf',
                   ('#a3eaf1','#7ab8ee','#d6dce8','#94aebd')),
    FullSongPalette('#f3f4f7','#acb4bf','#a3eaf1','#7ab8ee','#d6dce8','#a3eaf1',
                   ('#a3eaf1','#7ab8ee','#d6dce8','#94aebd')),SkinStyle.GUITAR)

DIAGNOSTIC = SkinDefinition('diagnostic','DIAGNOSTIC','EXPLICIT SIGNAL VIEW',MaterialStyle.DIGITAL,
    LED_CITY.excerpt,LED_CITY.full_song,SkinStyle.DIAGNOSTIC)


AMP = SkinDefinition('amp','BLACKFACE AMP','MATTE / ANALOG OUTPUT',MaterialStyle.MATTE_BLACK,
    ExcerptPalette('#17191a','#242628','#a0a09b','#f1e8cf','#c5c4b6',GUITAR.excerpt.source_colors),GUITAR.full_song,SkinStyle.AMP)
MIXER = SkinDefinition('mixer','SESSION MIXER','CHANNEL STRIPS / MASTER',MaterialStyle.MATTE_BLACK,
    ExcerptPalette('#17191a','#252729','#eeeeea','#f4f4ed','#c3c6bd',GUITAR.excerpt.source_colors),GUITAR.full_song,SkinStyle.MIXER)
DRUM_MACHINE = SkinDefinition('drum-machine','DRUM MACHINE','PADS / PERFORMANCE',MaterialStyle.MATTE_BLACK,
    AMP.excerpt,AMP.full_song,SkinStyle.DRUM_MACHINE)
BASS = SkinDefinition('bass','RESIN BODY','REFRIGERATOR WHITE / GLOSS',MaterialStyle.WHITE_RESIN,
    ExcerptPalette('#bdc5c4','#e8ede8','#9aafa6','#182723','#405951',GUITAR.excerpt.source_colors),GUITAR.full_song,SkinStyle.BASS)
CHROME_PEDAL = SkinDefinition('chrome-pedal','CHROME PEDAL','POLISHED CHROME / ETCHED CONTROLS',
    MaterialStyle.POLISHED_CHROME,
    ExcerptPalette('#e4eaf0','#ced8e2','#697889','#182431','#485766',
                   ('#79d6f0','#c0d9f6','#9dd7ce','#d3c7fa')),
    FullSongPalette('#182431','#485766','#79d6f0','#c0d9f6','#9dd7ce','#79d6f0',
                    ('#79d6f0','#c0d9f6','#9dd7ce','#d3c7fa','#a0baf0')))
NAVY = SkinDefinition('navy','NAVY INSTRUMENT','SILVER TRIM / BLACK CONTROLS',MaterialStyle.MATTE_BLACK,
    ExcerptPalette('#161c36','#30395f','#b8becb','#eef0e8','#c3c9d8',
                   ('#dce2ec','#aebedc','#e4d7b5','#a9d2d5')),
    FullSongPalette('#eef0e8','#c3c9d8','#dce2ec','#aebedc','#e4d7b5','#dce2ec',
                    ('#dce2ec','#aebedc','#e4d7b5','#a9d2d5','#c6c3df')),SkinStyle.AMP)


def resolve_skin(value: SkinDefinition | str) -> SkinDefinition:
    """Decode built-in names at a boundary; custom typed objects pass unchanged."""
    if isinstance(value,SkinDefinition): return value
    if isinstance(value,str):
        if value in ('atomcore','vacuum-tube-core'): return ATOMCORE
        if value=='led-city': return LED_CITY
        if value=='guitar': return GUITAR
        if value=='piano': return PIANO
        if value=='diagnostic': return DIAGNOSTIC
        if value=='amp': return AMP
        if value=='mixer': return MIXER
        if value=='drum-machine': return DRUM_MACHINE
        if value=='bass': return BASS
        if value=='chrome-pedal': return CHROME_PEDAL
        if value=='navy': return NAVY
    raise ValueError(f'Unknown skin: {value!r}')


def legacy_skin(value):
    skin=resolve_skin(value)
    _require(skin.style in (SkinStyle.ATOMCORE,SkinStyle.LED_CITY),
             'This skin requires the equipment profile; legacy Wiggle painters support Atomcore and LED City')
    return skin
