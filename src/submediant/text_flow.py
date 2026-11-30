"""Typed, space-wrapped equipment text. Soft wrapping never changes grouping."""
from dataclasses import dataclass,field
from enum import Enum
import math
from functools import lru_cache
from pathlib import Path
from .component_model import (DisplayElement,StereoLevelDisplay,SignalRef,InternalConnection,Presentation,PortKind,require,integer,identifier,text,typed_tuple,child_presentation as child_mode)
from .panel_visibility import VisibilityPlan,HiddenSummary


class TextRole(Enum):
    TITLE='title'
    LABEL='label'
    VALUE='value'
    UNIT='unit'
    SEPARATOR='separator'
    LINK='link'
    SUMMARY='summary'


@dataclass(frozen=True)
class FlowToken:
    path: tuple[str,...]
    text: str=''
    role: TextRole=TextRole.LABEL
    element: DisplayElement | None=None
    connection: InternalConnection | None=None
    breaks: int=0
    summary: HiddenSummary | None=None
    signal_ref: SignalRef | None=field(default=None,kw_only=True)
    def __post_init__(self):
        require(isinstance(self.path,tuple) and 0<len(self.path)<=8,'Invalid text token owner')
        for part in self.path: identifier(part)
        require(isinstance(self.role,TextRole),'Expected typed text role')
        integer(self.breaks,0,2,'structural text breaks')
        require(isinstance(self.text,str) and (not self.text if self.breaks else bool(self.text) and not any(c.isspace() for c in self.text)),'Text tokens must be words or structural breaks')
        require(self.element is None or isinstance(self.element,DisplayElement),'Expected typed text field')
        require(self.connection is None or isinstance(self.connection,InternalConnection),'Expected typed text link')
        require(self.summary is None or isinstance(self.summary,HiddenSummary),'Expected typed hidden summary')
        require(self.role is not TextRole.VALUE or self.element is not None,'Value token needs a typed field')
        require(self.signal_ref is None or self.role is TextRole.VALUE and self.element is not None and self.signal_ref in self.element.signal_refs,'Invalid text observation reference')

    @property
    def observation_ref(self):return self.signal_ref or (self.element.signal if self.element else None)

    @property
    def bold(self): return self.role in (TextRole.TITLE,TextRole.LABEL)


@dataclass(frozen=True)
class FlowWord:
    token: FlowToken
    x: int
    y: int
    width: int
    height: int
    def __post_init__(self):
        require(isinstance(self.token,FlowToken),'Expected typed flow token')
        for name in ('x','y'): integer(getattr(self,name),0,3840,'text layout '+name)
        for name in ('width','height'): integer(getattr(self,name),1,3840,'text layout '+name)

    @property
    def box(self):
        from .performance_layout import Rect
        return Rect(self.x,self.y,self.width,self.height)


@dataclass(frozen=True)
class FlowFont:
    path: str | None=None
    bold_path: str | None=None
    bold_index: int=0
    size: int=12
    cell: int=14
    line_height: int=20

    def __post_init__(self):
        integer(self.size,8,32,'flow font size');integer(self.cell,1,64,'flow font cell')
        integer(self.line_height,self.size,80,'flow line height');integer(self.bold_index,0,8,'flow bold face')
        require((self.path is None and self.bold_path is None) or isinstance(self.path,str) and isinstance(self.bold_path,str),'Invalid flow font paths')

    @classmethod
    def system(cls):
        menlo=Path('/System/Library/Fonts/Menlo.ttc')
        if menlo.is_file(): return cls(str(menlo),str(menlo),1,cell=8)
        for directory in ('/usr/share/fonts/truetype/dejavu','/usr/share/fonts/dejavu'):
            regular=Path(directory)/'DejaVuSansMono.ttf';bold=Path(directory)/'DejaVuSansMono-Bold.ttf'
            if regular.is_file() and bold.is_file(): return cls(str(regular),str(bold),cell=8)
        return cls()

    @lru_cache(maxsize=32)
    def load(self,bold=False):
        from PIL import ImageFont
        if self.path:
            return ImageFont.truetype(self.bold_path if bold else self.path,self.size,index=self.bold_index if bold else 0)
        return ImageFont.load_default(size=self.size)


class TextMetrics:
    """Pure conservative planning; exact measurement is requested for video."""
    def __init__(self,font,*,exact=False):
        self.font,self.exact=font,exact
        self.fonts=tuple(font.load(b) for b in (False,True)) if exact else ()
    def width(self,value,bold=False):
        if not self.exact: return max(1,len(value)*self.font.cell+2)
        f=self.fonts[bool(bold)];box=f.getbbox(value)
        return max(1,math.ceil(max(f.getlength(value),box[2])-min(0,box[0])+2))
    def height(self,value,bold=False):
        if not self.exact: return self.font.line_height
        box=self.fonts[bool(bold)].getbbox(value)
        return max(self.line_height,math.ceil(box[3]-min(0,box[1])+2))

    def dynamic_width(self):
        # All allowed dynamic strings contain <=4 characters. Reserve the
        # widest character four times, including decimal and overrange signs.
        if not self.exact: return self.font.cell*4+2
        font=self.fonts[0]
        return math.ceil(4*max(font.getlength(c) for c in '0123456789.-')+2)

    @property
    def line_height(self):
        if not self.exact: return self.font.line_height
        return max(self.font.line_height,max(f.getbbox('Mg|012')[3] for f in self.fonts)+4)


def text_level(component,mode,visibility=None,path=None):
    visibility=visibility or VisibilityPlan();path=path or (component.id,)
    if mode is Presentation.STANDARD or component.arrangement is not None: return None
    children=visibility.children(component,path)
    if not children: return 0 if mode is Presentation.TINY or visibility.summary(path) else None
    levels=[text_level(child,child_mode(component,mode),visibility,(*path,child.id)) for child in children]
    return None if any(level is None for level in levels) else 1+max(levels)


def value_text(element):
    if element.numeric: return element.numeric.value.compact_text
    return '.000' if element.signal is not None else element.value or ''


def flow_tokens(component,path,mode,visibility=None):
    """Keep every title, setting and scoped connection in the visible document."""
    result=[];visibility=visibility or VisibilityPlan()
    def words(value,owner,role,element=None,connection=None,signal_ref=None):
        result.extend(FlowToken(owner,word,role,element,connection,signal_ref=signal_ref) for word in value.split())
    def visit(c,owner,presentation):
        words(c.panel.title if c.panel else c.label,owner,TextRole.TITLE)
        if c.panel:
            for element in c.panel.elements:
                words(element.label+':',owner,TextRole.LABEL,element)
                if isinstance(element,StereoLevelDisplay):
                    for channel,ref in zip(('L:','R:'),element.signal_refs):
                        words(channel,owner,TextRole.LABEL,element)
                        words('.000',owner,TextRole.VALUE,element,signal_ref=ref)
                else:words(value_text(element),owner,TextRole.VALUE,element)
                unit=element.numeric.unit if element.numeric else 'RMS %' if element.signal else ''
                words(unit,owner,TextRole.UNIT,element)
        cp=child_mode(c,presentation)
        children=visibility.children(c,owner)
        levels=[text_level(ch,cp,visibility,(*owner,ch.id)) for ch in children]
        depth=max(levels,default=0)
        for index,ch in enumerate(children):
            if index:
                if depth==0: result.append(FlowToken(owner,'|',TextRole.SEPARATOR))
                else: result.append(FlowToken(owner,breaks=min(2,depth)))
            visit(ch,(*owner,ch.id),cp)
        summary=visibility.summary(owner)
        if summary:
            result.extend(FlowToken(owner,word,TextRole.SUMMARY,summary=summary) for word in summary.label.split())
        links=visibility.links(c,owner)
        if links:
            words('Flow:',owner,TextRole.LABEL)
            for index,link in enumerate(links):
                def endpoint(e): return (e.child+'.' if e.child else 'self.')+e.port
                # An explicit endpoint arrow is a connection; | is only grouping.
                source=c if link.source.child is None else next(ch for ch in c.children if ch.id==link.source.child)
                arrow=' ~> ' if source.port(link.source.port).kind in (PortKind.MUSICAL,PortKind.PERFORMANCE) else ' -> '
                words(endpoint(link.source)+arrow+endpoint(link.target)+(';' if index<len(links)-1 else ''),owner,TextRole.LINK,connection=link)
    visit(component,path,mode)
    return tuple(result)


def wrap_tokens(tokens,width,metrics,*,x=0,y=0):
    """Words are indivisible; separators stay attached to the previous word."""
    require(type(width) is int and width>0,'Invalid text flow width')
    result=[];cursor=x;line=y;space=metrics.width(' ')
    line_height=max([metrics.line_height]+[metrics.height(t.text,t.bold) for t in tokens if not t.breaks])
    for index,token in enumerate(tokens):
        if token.breaks:
            line+=line_height*token.breaks;cursor=x;continue
        size=metrics.dynamic_width() if token.role is TextRole.VALUE and token.element.signal is not None else metrics.width(token.text,token.bold)
        # Reserve a following | so soft wrap never leaves an orphan divider.
        following=tokens[index+1] if index+1<len(tokens) else None
        reserve=space+metrics.width('|') if following and following.role is TextRole.SEPARATOR else 0
        require(size+reserve<=width,'Unbreakable word cannot fit text flow: '+token.text)
        if cursor>x and cursor+space+size+reserve>x+width:
            line+=line_height;cursor=x
        if cursor>x: cursor+=space
        result.append(FlowWord(token,cursor,line,size,line_height));cursor+=size
    return tuple(result),max(line_height,line-y+line_height)


@dataclass(frozen=True)
class TextFlowBlock:
    path: tuple[str,...]
    tokens: tuple[FlowToken,...]
    words: tuple[FlowWord,...]
    font: FlowFont
    x: int
    y: int
    width: int
    height: int
    def __post_init__(self):
        for name in ('x','y'): integer(getattr(self,name),0,3840,'flow layout '+name)
        for name in ('width','height'): integer(getattr(self,name),1,3840,'flow layout '+name)
        typed_tuple(self,'tokens',FlowToken);typed_tuple(self,'words',FlowWord)
        require(isinstance(self.font,FlowFont),'Expected typed flow font')
        require(len(self.words)==sum(not t.breaks for t in self.tokens),'Text flow omitted a word')
        require(tuple(w.token for w in self.words)==tuple(t for t in self.tokens if not t.breaks),'Text flow changed token order')
        previous=None
        for word in self.words:
            if previous:
                require(word.y>=previous.y and (word.x>=previous.x+previous.width if word.y==previous.y else word.y>=previous.y+previous.height),'Text fragments overlap or change reading order')
            previous=word
            require(self.x<=word.x and word.x+word.width<=self.x+self.width and self.y<=word.y and word.y+word.height<=self.y+self.height,'Text word escaped its flow block')

    def regions(self,path,element=None):
        return tuple(w.box for w in self.words if (w.token.path==path and w.token.element==element if element is not None else w.token.path[:len(path)]==path))

    @property
    def plain_text(self):
        result=''
        for token in self.tokens:
            if token.breaks: result=result.rstrip()+'\n'*token.breaks
            else: result+=('' if not result or result.endswith('\n') else ' ')+token.text
        return result
