"""Inventory published bowed metadata without opening sample audio."""
import csv,json,re
from collections import Counter
from pathlib import Path
from html.parser import HTMLParser
from hashlib import sha256
from scripts.auto_modeler import write_new
from submediant.component_model import require

TINY_USAGE={
 'Path':('provenance','Preserved file identity; not a synthesis control.'),
 'Fold':('evaluation','Official split retained; present experiments use declared whole-pitch grouping instead. Not a physical variable.'),
 'Family':('instrument','Used for family routing; selected corpus is strings.'),
 'Instrument (abbr.)':('instrument','Preserved and mapped to violin/viola/cello; not a measured specimen identity.'),
 'Instrument (in full)':('instrument','Selects family/tuning; TinySOL maker and specimen dimensions remain unknown.'),
 'Technique (abbr.)':('performance','Selected strings are ord only; modeled as arco. No measured bow contact, speed or force.'),
 'Technique (in full)':('performance','Selected strings are ordinario only; ordinary is not a numerical bow position.'),
 'Pitch':('performance','Used as nominal note and checked against independent measured F0.'),
 'Pitch ID':('performance','MIDI note controls frequency and nominal stopped length; not a measured finger coordinate.'),
 'Dynamics':('performance-gap','Mapped to authored velocity proxies; no fitted dynamic-dependent spectral/contact law.'),
 'Dynamics ID':('performance-gap','Ordinal dynamic encoding preserved; not a calibrated force or sound-pressure measurement.'),
 'Instance ID':('grouping','Instance label preserved; in these884string rows it is exactly string ID minus1. Do not infer independent takes or specimens.'),
 'String ID (if applicable)':('instrument-gap','Used for physical string/tuning and valid register; shared family coefficients do not model separate gauge/material/damping per string.'),
 'Needed digital retuning':('processing','Retuning flag preserved; measured F0 qualifies references. Digital processing is not instrument physics.'),
}
IOWA_USAGE={
 'Instrument':('instrument','Session instrument family.'),
 'Notes':('provenance','Additional publisher distribution notes preserved verbatim.'),
 'Model':('instrument-gap','Named specimen/maker/year informs uncertain geometry prior; not measured dimensions.'),
 'Performer':('session','Preserved session identity; no player-specific parameter inferred from identity.'),
 'Date':('provenance','Recording date, not an audible physical control.'),
 'Location':('observation-gap','Room/acoustic context; no identified recording-room response.'),
 'Technicians':('provenance','Recording-session personnel.'),
 'Engineers':('provenance','Recording-session personnel.'),
 'Technician':('provenance','Recording-session provenance, not instrument physics.'),
 'Distance':('observation-gap','Recording microphone distance, not bow distance; no calibrated propagation/radiation model.'),
 'Microphone':('observation-gap','Recording microphone model; no measured frequency response/placement correction.'),
 'Interface':('observation-gap','Recording interface, not instrument resonance.'),
 'Format':('processing','Sample rate/bit depth/channels handled by bounded read, downmix and resampling; no lost information reconstructed.'),
}
FILE_USAGE={
 'id':('provenance','Stable filename/sample identity.'),'url':('provenance','Published retrieval address.'),
 'family':('instrument','Instrument family and tuning.'),'articulation':('performance','Arco/pizzicato selects excitation; no bow-coordinate label.'),
 'dynamic':TINY_USAGE['Dynamics'],'string':TINY_USAGE['String ID (if applicable)'],
 'note':TINY_USAGE['Pitch'],'pitch':TINY_USAGE['Pitch ID'],
}

class TableRows(HTMLParser):
    def __init__(self):super().__init__();self.stack=[];self.rows=[]
    def handle_starttag(self,tag,attrs):
        if tag=='tr':self.stack.append(dict(cells=[],text=None))
        elif tag in ('td','th') and self.stack:self.stack[-1]['text']=[]
        elif tag in ('br','p') and self.stack and self.stack[-1]['text'] is not None:self.stack[-1]['text'].append('\x1e' if tag=='p' else '\n')
    def handle_data(self,data):
        if self.stack and self.stack[-1]['text'] is not None:self.stack[-1]['text'].append(data)
    def handle_endtag(self,tag):
        if tag in ('td','th') and self.stack and self.stack[-1]['text'] is not None:
            self.stack[-1]['cells'].append('\x1e'.join('\n'.join(' '.join(line.split()) for line in block.splitlines() if line.strip()) for block in ''.join(self.stack[-1]['text']).split('\x1e') if block.strip()));self.stack[-1]['text']=None
        elif tag=='tr' and self.stack:self.rows.append(self.stack.pop()['cells'])


def field_inventory(rows,usage):
    result={}
    for key in sorted({k for row in rows for k in row}):
        counts=Counter(str(row.get(key,'')) for row in rows)
        category,status=usage.get(key,('review-needed','Preserved; no declared modeling interpretation.'))
        units={'Pitch ID':'MIDI semitones','Pitch':'named note and octave','Dynamics':'categorical pp/mf/ff','Dynamics ID':'ordinal category, not force','String ID (if applicable)':'ordinal,1highest','Distance':'feet; microphone distance','Date':'publisher date string','Fold':'categorical fold index','Instance ID':'categorical instance label'}.get(key,'categorical/text; no physical unit declared')
        result[key]=dict(category=category,status=status,units=units,missing=sum(key not in row or row[key] in ('',None) for row in rows),values=dict(sorted(counts.items())))
    return result


def audit(iowa,tiny,out,study=None):
    require(not out.exists(),'Preserve metadata audits')
    ic=json.loads((iowa/'catalog.json').read_text());tc=json.loads((tiny/'catalog.json').read_text())
    paths=[Path(__file__).resolve(),iowa/'catalog.json',tiny/'catalog.json',tiny/'metadata.csv',tiny/'release.html',iowa/'permission.html']
    for p in ic['pages']:require(sha256((iowa/p['file']).read_bytes()).hexdigest()==p['sha256'],'Iowa page changed')
    require(sha256((tiny/'metadata.csv').read_bytes()).hexdigest()==tc['metadata_sha256'],'TinySOL metadata changed')
    raw=list(csv.DictReader((tiny/'metadata.csv').open(newline='')));selected=[r for r in raw if r['Instrument (in full)'] in ('Violin','Viola','Cello')]
    require(len(selected)==len(tc['rows']),'TinySOL catalog mismatch')
    sessions={};unmapped=[]
    for page in ic['pages']:
        path=iowa/page['file'];paths.append(path);parser=TableRows();parser.feed(path.read_text(encoding='latin1'))
        found=[]
        for row in parser.rows:
            if len(row)>=2 and 'Performer' in row[0].splitlines():
                labels=row[0].splitlines();values=[' '.join(block.split()) for block in row[1].split('\x1e') if block.strip()]
                require(len(values)>=len(labels),'Unrecognized Iowa vertical session table')
                record=dict(zip(labels,values))
                if len(values)>len(labels):record['Notes']=' '.join(values[len(labels):])
                require(re.fullmatch(r'[0-9.]+ feet',record.get('Distance','')) is not None,'Session distance alignment failed')
                require('bit' in record.get('Format','') and 'kHz' in record['Format'],'Session format alignment failed')
                found.append(record)
        require(len(found)==1,'Expected exactly one Iowa session record')
        sessions[path.stem]=dict(values=found[0],fields=field_inventory(found,IOWA_USAGE),source_url=page['url'],mapping_confidence='Direct archived page links to these filename records; session attribution, not verified specimen measurement.')
        unmapped.extend(k for k in found[0] if k not in IOWA_USAGE)
    report=dict(format='submediant.bowed-metadata-audit',version=1,audio_opened=False,
        inputs={str(p.resolve()):sha256(p.read_bytes()).hexdigest() for p in paths},
        tinysol=dict(total_metadata_rows=len(raw),selected_string_rows=len(selected),fields=field_inventory(selected,TINY_USAGE),
            catalog_fields=sorted(tc),record_fields=sorted({k for r in tc['rows'] for k in r}),
            derived_fields={'string_convention':'Explicit reverse numbering;1highest.','official_fold':'Copy of Fold.','processed':'Copy of digital-retuning flag.','resampled':'Filename-derived processing flag; excluded from experiments, not guessed physics.','source_metadata':'Complete original metadata row retained.'},
            instance_string_pairs=sorted({(r['Instance ID'],r['String ID (if applicable)']) for r in selected}),
            license=tc['license'],attribution=tc['attribution']),
        iowa=dict(selected_sample_rows=len(ic['rows']),sample_fields=field_inventory(ic['rows'],FILE_USAGE),sessions=sessions,
            catalog_fields=sorted(ic),permission=ic['permission']),
        unknown_fields=sorted(set(unmapped)|({k for r in selected for k in r}-set(TINY_USAGE))),
        absent_measurements=['Bow-to-bridge distance','Bow contact footprint width','Bow speed','Bow force/pressure','Bow direction per isolated note','Bow-hair material/tension','Recorded string gauges/materials/tensions','TinySOL specimen maker/dimensions'],
        priorities=['Dynamic-dependent source timbre: labeled pp/mf/ff is currently mostly amplitude, not a learned spectral law.',
            'String-specific source/damping variation: string identities are known but coefficients remain family-wide.',
            'Keep recording microphone/room/session effects separate from the portable instrument; metadata alone does not identify a transfer function.',
            'Treat contact position/width as latent hypotheses; do not claim metadata-supervised physical recovery.'])
    if study is not None:
        report['opened_files']=opened_file_metadata(study)
        report['inputs'].update(report['opened_files']['inputs'])
        report['audio_opened']='Previously opened files: byte hashes, chunk headers and annotations only; no waveform decoding.'
    out.mkdir(parents=True);write_new(out/'metadata.json',report);write_new(out/'complete.json',dict(metadata_sha256=sha256((out/'metadata.json').read_bytes()).hexdigest()))
    print(json.dumps(dict(tinysol_rows=len(selected),tinysol_fields=list(report['tinysol']['fields']),iowa_sessions={k:v['values'] for k,v in sessions.items()},unknown_fields=report['unknown_fields']),indent=2))


def embedded_chunks(path):
    """Read bounded RIFF/AIFF chunk headers and annotations; seek past sample data."""
    import struct
    size=path.stat().st_size;require(12<=size<=8000000,'File metadata size bound')
    chunks=[];annotations=[]
    with path.open('rb') as f:
        header=f.read(12);require(header[:4] in (b'RIFF',b'FORM'),'Unsupported metadata container')
        endian='little' if header[:4]==b'RIFF' else 'big'
        declared=int.from_bytes(header[4:8],endian)+8;require(declared<=size,'Truncated container')
        while f.tell()+8<=declared:
            head=f.read(8);kind=head[:4].decode('latin1');n=int.from_bytes(head[4:],endian);start=f.tell()
            require(start+n+(n%2)<=declared,'Truncated metadata chunk or padding');require(len(chunks)<4096,'Metadata chunk count bound');chunks.append(dict(id=kind,bytes=n))
            text_chunks=('NAME','AUTH','ANNO','(c) ','COMT','LIST','bext','iXML','INST','MARK','APPL')
            if kind not in ('data','SSND','COMM','fmt '):
                take=min(n,524288);data=f.read(take);item=dict(id=kind,truncated=take<n,captured_bytes=take,omitted_bytes=n-take)
                if kind=='COMT' and len(data)>=2:
                    comments=[];pos=2
                    for _ in range(int.from_bytes(data[:2],'big')):
                        require(pos+8<=len(data),'Truncated AIFF comment')
                        timestamp,marker,length=struct.unpack('>IhH',data[pos:pos+8]);pos+=8
                        require(pos+length<=len(data),'Truncated AIFF comment text')
                        comments.append(dict(timestamp=timestamp,marker=marker,text=data[pos:pos+length].decode('utf8','replace')));pos+=length+(length%2)
                    item['comments']=comments
                elif kind=='INST' and len(data)>=6:
                    item['instrument_fields']=dict(zip(('base_note','detune_byte','low_note','high_note','low_velocity','high_velocity'),data[:6]))
                    item['raw_hex']=data.hex()
                elif kind=='MARK':item['raw_hex']=data.hex()
                elif kind in text_chunks:item['text']=data.decode('utf8','replace').rstrip('\x00')
                else:item.update(interpretation='Uninterpreted application/identifier chunk; no physical semantics assumed',raw_hex=data.hex(),printable_strings=[x.decode('ascii') for x in re.findall(rb'[ -~]{4,}',data)])
                annotations.append(item)
            f.seek(start+n+(n%2))
        require(f.tell()==declared,'Incomplete trailing chunk header')
    return dict(container=header[:4].decode(),form=header[8:12].decode('latin1'),chunks=chunks,annotations=annotations,
        sample_payload_decoded=False,trailing_bytes=max(0,size-declared))


def opened_file_metadata(study):
    """Inspect only files already opened by a completed registered experiment."""
    import soundfile as sf
    p=json.loads((study/'protocol.json').read_text());complete=json.loads((study/'complete.json').read_text())
    analysis=json.loads((study/'analysis.json').read_text());inventory=json.loads((study/'evaluation-inventory.json').read_text())
    for name in ('protocol','analysis','frozen'):
        require(sha256((study/(name+'.json')).read_bytes()).hexdigest()==complete[name+'_sha256'],'Study completion changed')
    opened={r['source']['key'] for r in analysis['rows']}|{r['key'] for r in analysis['rejected']}
    rows={r['key']:r for r in p['rows']};result=[]
    require(opened<=set(inventory),'Missing opened inventory')
    for key in sorted(opened):
        row=rows[key];require(row['role'] in ('train','development','evaluation') and not row.get('excluded'),'Forbidden metadata file')
        item=inventory[key];path=Path(item['path']);require(sha256(path.read_bytes()).hexdigest()==item['sha256'],'Reference file changed')
        with sf.SoundFile(path) as stream:
            header=dict(sample_rate=stream.samplerate,channels=stream.channels,frames=stream.frames,subtype=stream.subtype,format=stream.format,duration=stream.frames/stream.samplerate)
        result.append(dict(key=key,source=row['source'],family=row['family'],role=row['role'],sha256=item['sha256'],
            header=header,embedded=embedded_chunks(path)))
    return dict(files=result,scope='Previously opened qualified and rejected recordings only; no reserved audio opened.',
        chunk_counts=dict(Counter(c['id'] for r in result for c in r['embedded']['chunks'])),
        annotation_counts=dict(Counter(c['id'] for r in result for c in r['embedded']['annotations'])),
        observation='Existing qualification reads all channels, averages to mono, resamples to24kHz and uses one onset-aligned second. No microphone/room correction.',
        study=str(study.resolve()),inputs={str((study/name).resolve()):sha256((study/name).read_bytes()).hexdigest() for name in ('protocol.json','analysis.json','frozen.json','complete.json','evaluation-inventory.json')})
