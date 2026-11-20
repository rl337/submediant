"""Versioned full-song cabinet metadata; independent of excerpt visualRig."""
import copy
import re

from .sequence import require

PANELS = {
    'music': {'label': '06 / VOICE MIXER', 'caption': 'MUSIC INPUTS'},
    'kit': {'label': '07 / DRY DRUM BUS', 'caption': 'POST DRUM GAIN'},
    'room': {'label': '08 / ROOM RETURN', 'caption': 'DRUM SEND / WET RETURN'},
    'output': {'label': '09 / MASTER OUT', 'caption': 'MUSIC + DRY + WET'},
    'scope': {'label': '10 / MASTER MONITOR', 'caption': 'TRIGGERED WAVE + LOG SPECTRUM'},
}
RESERVED = set(PANELS)


def source_key(source):
    return source['bus'], source['bundle'], source['root']


def event_key(event):
    return event['bus'], event['bundle'], event['rootId']


def _text(value, label, *, empty=False):
    require(isinstance(value, str) and (empty or bool(value.strip()))
            and len(value) <= 120 and all(ord(c) >= 32 for c in value),
            f'Invalid video {label}')
    return value


def _selected_nodes(recipe, ids):
    require(isinstance(ids, list) and len(ids) <= 2 and
            all(isinstance(n, str) for n in ids) and len(set(ids)) == len(ids),
            'Video controls require up to two unique node IDs')
    index = {n['id']: n for n in recipe.get('nodes', [])}
    require(all(n in index for n in ids), 'Unknown video control node')
    return [index[n] for n in ids]


def default_config(sequence, title):
    """Discover bus/bundle groups without guessing instrument names from IDs."""
    groups = []
    for bus in ('music', 'drums'):
        bundles = {}
        for e in sequence['events']:
            if e['bus'] == bus:
                bundles.setdefault(e['bundle'], set()).add(event_key(e))
        entries = sorted(bundles.items())
        if len(entries) > 5:
            entries = entries[:4] + [('Other sources', set().union(*(v for _, v in entries[4:])))]
        for i, (bundle, sources) in enumerate(entries):
            groups.append(dict(id=f'{bus}-{i}', bus=bus, label=bundle.upper()[:40],
                               caption='PLACED ASSET OUTPUTS',
                               sources=[dict(bus=b, bundle=k, root=r) for b, k, r in sorted(sources)]))
    return dict(version=1, title=title, credit='SERIALIZED GRAPH / ARRANGEMENT',
                groups=groups, panels=copy.deepcopy(PANELS), roomNodes=[],
                chapters=[dict(frame=0, name='Performance')])


def validate_config(sequence, data=None, *, title='Untitled sequence'):
    """Resolve exact source/node references; return fresh presentation data."""
    data = copy.deepcopy(default_config(sequence, title) if data is None else data)
    require(isinstance(data, dict) and type(data.get('version')) is int and data['version'] == 1,
            'Unsupported full-video config version')
    require(set(data) <= {'version', 'title', 'credit', 'groups', 'panels', 'roomNodes', 'chapters'},
            'Unknown full-video config field')
    data['title'] = _text(data.get('title', title), 'title')
    data['credit'] = _text(data.get('credit', ''), 'credit', empty=True)
    groups = data.get('groups')
    require(isinstance(groups, list) and 1 <= len(groups) <= 10, 'Invalid video groups')
    placed = {event_key(e) for e in sequence['events']}
    seen, ids, counts, controls = set(), set(), {'music': 0, 'drums': 0}, {}
    for g in groups:
        require(isinstance(g, dict) and set(g) <= {'id','bus','label','caption','sources','representative'},
                'Invalid video group fields')
        key, bus = g.get('id'), g.get('bus')
        require(isinstance(key, str) and re.fullmatch(r'[a-z][a-z0-9-]{0,39}', key)
                and key not in ids | RESERVED, 'Duplicate, reserved, or invalid video group ID')
        require(isinstance(bus, str) and bus in counts, 'Invalid video group bus')
        ids.add(key); counts[bus] += 1
        require(counts[bus] <= 5, 'Full-song cabinet supports up to five groups per bus')
        g['label'] = _text(g.get('label'), 'group label')
        g['caption'] = _text(g.get('caption', ''), 'group caption', empty=True)
        sources = g.get('sources')
        require(isinstance(sources, list) and sources, 'Empty video group sources')
        members = set()
        for s in sources:
            require(isinstance(s, dict) and set(s) == {'bus','bundle','root'} and
                    all(isinstance(v, str) for v in s.values()), 'Invalid video source')
            source = source_key(s)
            require(source[0] == bus and source in placed, 'Unknown placed video source or wrong bus')
            require(source not in seen, 'Ambiguous video source assignment')
            seen.add(source); members.add(source)
        rep = g.get('representative')
        if rep is not None:
            require(isinstance(rep, dict) and set(rep) == {'bundle','root','nodes'} and
                    isinstance(rep['bundle'], str) and isinstance(rep['root'], str),
                    'Invalid video representative')
            require((bus, rep['bundle'], rep['root']) in members, 'Representative outside video group')
            asset = next(a for a in sequence['assets'][rep['bundle']] if a['id'] == rep['root'])
            require('recipe' in asset, 'Video controls require a recipe asset')
            controls[key] = _selected_nodes(asset['recipe'], rep['nodes'])
    require(seen == placed, 'Every placed source must have exactly one video group')
    panels = data.get('panels', {})
    require(isinstance(panels, dict) and set(panels) <= RESERVED, 'Invalid video panels')
    data['panels'] = copy.deepcopy(PANELS)
    for key, panel in panels.items():
        require(isinstance(panel, dict) and set(panel) == {'label','caption'}, 'Invalid video panel')
        data['panels'][key] = dict(label=_text(panel['label'], 'panel label'),
                                 caption=_text(panel['caption'], 'panel caption', empty=True))
    controls['room'] = _selected_nodes(sequence['roomRecipe'], data.get('roomNodes', []))
    chapters = data.get('chapters', [dict(frame=0, name='Performance')])
    require(isinstance(chapters, list) and 1 <= len(chapters) <= 1000, 'Invalid video chapters')
    previous = -1
    for chapter in chapters:
        require(isinstance(chapter, dict) and set(chapter) == {'frame','name'}, 'Invalid video chapter')
        frame = chapter['frame']
        require(type(frame) is int and previous < frame < sequence['outputFrames'],
                'Video chapter frames must be sorted, unique, and within the song')
        _text(chapter['name'], 'chapter name')
        previous = frame
    require(chapters[0]['frame'] == 0, 'Video chapters must start at frame zero')
    data['chapters'] = chapters
    data['controls'] = controls
    return data
