"""Prepare reproducible production-card media explicitly before Sphinx.

Generated assets and verified content-addressed caches remain under build/.
No private session, accepted render, FFmpeg or sibling project is needed.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import importlib.util
from importlib.metadata import version
import json
import os
from pathlib import Path
import shutil
import sys
import wave
import numpy as np
from scipy import signal
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'src')]
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'build/cache/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['svg.hashsalt']='submediant-production-cards-v1'
from matplotlib.font_manager import findfont,FontProperties
from scripts.luthier_vessel_study import pan
from PIL import Image,ImageDraw,ImageFont
import qrcode
import qrcode.image.svg
EXAMPLE=ROOT/'examples/foley/riverbed'
CARD=EXAMPLE/'production-card.json'
BASE=ROOT/'build/docs/production-cards'


def digest(path):return sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_text())
def write_json(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def example_module():
    path=EXAMPLE/'render.py'
    spec=importlib.util.spec_from_file_location('riverbed_card_renderer',path)
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    return m


def fingerprint():
    files=[Path(__file__),CARD,EXAMPLE/'render.py',EXAMPLE/'ground_rain.py',EXAMPLE/'provenance.json',ROOT/'docs/assets/submediant-logo.png',ROOT/'docs/sphinx/_static/foley/riverbed.png']
    files+=sorted((EXAMPLE/'data').glob('*.json'))
    files += [ROOT/p for p in ['scripts/luthier_vessel_study.py','src/submediant/luthier_vessels.py','src/submediant/luthier_can_contact.py','src/submediant/component_model.py','src/submediant/mastering_dsp.py']]
    inputs={str(p.relative_to(ROOT)):digest(p) for p in files}
    runtime={k:version(k) for k in ['numpy','scipy','matplotlib','Pillow','qrcode']}
    runtime['python']=sys.version.split()[0]
    key=sha256(json.dumps(dict(inputs=inputs,runtime=runtime),sort_keys=True).encode()).hexdigest()
    return key,inputs,runtime


def qr_assets(url,out):
    qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q,box_size=8,border=4)
    qr.add_data(url);qr.make(fit=True)
    qr.make_image(fill_color='black',back_color='white').save(out/'production-qr.png')
    qr.make_image(image_factory=qrcode.image.svg.SvgPathImage).save(out/'production-qr.svg')
    return dict(payload=url,errorCorrection='Q',quietZoneModules=4,modules=qr.modules_count,boxPixels=8,generator='qrcode '+version('qrcode'))


def credit_card(title,role,url,logo_path,qr_path,target):
    """960x540 layout; actual logo and QR remain separate, with no QR overlay."""
    image=Image.new('RGB',(960,540),'#f7f5ef');draw=ImageDraw.Draw(image)
    font_path=findfont(FontProperties(family='DejaVu Sans'))
    bold_path=findfont(FontProperties(family='DejaVu Sans',weight='bold'))
    def text(x,y,value,size=22,bold=False,color='#172c38'):
        draw.text((x,y),value,font=ImageFont.truetype(bold_path if bold else font_path,size),fill=color)
    draw.rectangle((0,0,960,10),fill='#467985')
    text(54,40,title,34,True)
    logo=Image.open(logo_path).convert('RGBA');logo=logo.crop(logo.getbbox());logo.thumbnail((440,145),Image.Resampling.LANCZOS)
    image.paste(logo,(54,150+(145-logo.height)//2),logo)
    text(54,324,role,22)
    text(54,363,'Richard Lee',20,color='#53626a')
    text(54,415,'Production notes · experiments · audio',17,color='#53626a')
    qr=Image.open(qr_path).convert('RGB')
    # Integer pixels per module preserve the complete original quiet zone.
    layout=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q,border=4)
    layout.add_data(url);layout.make(fit=True)
    modules=layout.modules_count+8
    if qr.width%modules or qr.height!=qr.width:raise ValueError('QR artwork grid differs from canonical payload')
    step=max(1,320//modules)
    qr=qr.resize((modules*step,modules*step),Image.Resampling.NEAREST)
    image.paste(qr,(600+(320-qr.width)//2,116+(320-qr.height)//2))
    text(54,476,url.replace('https://',''),17)
    image.save(target)


def wav(path,audio,rate=24000):
    audio=np.asarray(audio)
    if np.max(abs(audio),initial=0)>=.96:raise ValueError('Audition would clip: '+path.name)
    pcm=np.rint(audio*32767).astype('<i2')
    with wave.open(str(path),'wb') as f:
        f.setnchannels(1 if audio.ndim==1 else audio.shape[1]);f.setsampwidth(2);f.setframerate(rate);f.writeframes(pcm.tobytes())


def save_plot(fig,path):
    fig.savefig(path,dpi=140,bbox_inches='tight')
    fig.savefig(path.with_suffix('.svg'),bbox_inches='tight',metadata={'Date': None})
    plt.close(fig)


def build(out,inputs,runtime):
    m=example_module();card=load(CARD)
    score,camera,layout,cues,positions,provenance=m.inputs()
    tracks,gain,ledger,controls,ids=m.synthesize(score,camera,cues,positions)
    for name,expected in provenance['reviewedSynthesisSources'].items():
        if digest(ROOT/name)!=expected:raise ValueError('Reviewed production synthesis source changed: '+name)
    actual_plan=m.source_plan_hash(ledger)
    exact_reference=(actual_plan==provenance['monoSourcePlanSha256'])
    mix=sum(tracks.values())*gain
    clips=[]
    for clip in card['clips']:
        a=round(clip['startSeconds']*24000);b=a+round(clip['durationSeconds']*24000)
        wav(out/(clip['id']+'.wav'),mix[a:b])
        clips.append(dict(**clip,path=clip['id']+'.wav',method='Full source performance before crop; shared full-production gain',gain=gain))
    from submediant.luthier_vessels import vessel_catalog,VesselStudyOptions
    from submediant.luthier_can_contact import CanContactRenderer,CanContactOptions
    original=next(b for b in vessel_catalog() if b.id=='standard-330')
    refined=m.restore(next(o['body'] for o in score['objects'] if o['id']=='tin_back'))
    pulse=np.sin(np.pi*(np.arange(12)+.5)/12);pulse/=pulse.sum()
    earlier=CanContactRenderer(VesselStudyOptions(),CanContactOptions(enabled=False)).contact_response(original,pulse,7)*.25
    later=CanContactRenderer(VesselStudyOptions(),CanContactOptions(enabled=True)).contact_response(refined,pulse,7)*.25
    shared=.7/max(np.max(abs(earlier)),np.max(abs(later)))
    for name,audio in [('can-original',earlier),('can-refined',later)]:
        padded=np.zeros(2*24000);padded[:len(audio)]=audio*shared;wav(out/(name+'.wav'),padded)
        clips.append(dict(id=name,path=name+'.wav',durationSeconds=2,gain=shared,method='Version comparison: shared scalar, same contact area/strength/seed; excitation and structural modes both differ. Not an isolated mechanism test.'))
    from ground_rain import resolve_rain,response
    earlier_rain=resolve_rain(score['seed'])['events']
    assert len(earlier_rain)==len(score['groundRain']['events'])
    rain_sounds={}
    for name,events,version_gain in [('rain-bright',earlier_rain,4.),('rain-sand',score['groundRain']['events'],score['groundRain']['mixGain'])]:
        sound=np.zeros((5*24000,2));left=100*24000;right=105*24000
        for old,e in zip(earlier_rain,events):
            assert old['id']==e['id'] and old['impactFrame']==e['impactFrame']
            at=e['impactFrame']//2;mono=response(e)*version_gain
            a=max(at,left);b=min(at+len(mono),right)
            if b>a:sound[a-left:b-left]+=pan(mono[a-at:b-at],e['pan'])
        rain_sounds[name]=sound
        wav(out/(name+'.wav'),sound)
        clips.append(dict(id=name,path=name+'.wav',startSeconds=100,durationSeconds=5,gain=version_gain,method='Historical surface/response version comparison; same realized contacts and fixed stereo placement, separately recorded original version gains. Camera spatialization excluded.'))
    # Measured full-performance dynamics by component; no invented waveform art.
    fig,ax=plt.subplots(figsize=(10,3.5))
    for name,color in [('glass','#426e9b'),('tins','#b76a2b'),('wind','#629476'),('rain','#7c738d')]:
        values=tracks[name]*gain;block=2400
        rms=np.sqrt(np.mean(values.reshape(-1,block,2)**2,axis=(1,2)))
        ax.plot((np.arange(len(rms))+.5)*.1,20*np.log10(np.maximum(rms,1e-6)),label=name,color=color,lw=1)
    ax.set(xlabel='Song time (seconds)',ylabel='RMS level (dBFS)',ylim=(-65,-10),xlim=(0,216),title='The dramatic arc: measured 100 ms component RMS')
    ax.legend(ncol=4,loc='lower center');ax.grid(alpha=.2);save_plot(fig,out/'riverbed-dynamics.png')
    fig,(pan_ax,level_ax)=plt.subplots(2,1,figsize=(10,5),sharex=True)
    t=np.arange(0,216.001,1/24)
    for group,label,color in [('dinging_bottles','Struck glass','#426e9b'),('percussion_tins','Tins','#b76a2b'),('droning_bottles','Wind bottles','#629476')]:
        members=[positions[k] for k in ids if layout[k]['instrument_group']==group]
        center=np.mean(members,axis=0);g,d,p=camera.gains(t,center)
        pan_ax.plot(t,p,label=label,color=color)
        level_ax.plot(t,20*np.log10(np.linalg.norm(g,axis=1)),color=color)
    pan_ax.set(ylabel='Camera-right component',ylim=(-1,1),title='Camera-relative cluster centers: left/right and distance')
    pan_ax.legend(ncol=3);level_ax.set(xlabel='Song time (seconds)',ylabel='Distance gain (dB)',xlim=(0,216))
    for a in [pan_ax,level_ax]:a.grid(alpha=.2)
    save_plot(fig,out/'riverbed-camera.png')
    fig,ax=plt.subplots(figsize=(9,3.5))
    for name,color in [('rain-bright','#b76a2b'),('rain-sand','#426e9b')]:
        f,p=signal.welch(rain_sounds[name].mean(axis=1),24000,nperseg=2048)
        ax.semilogx(f,10*np.log10(np.maximum(p,1e-14)),label=name,color=color)
    ax.set(xlabel='Frequency (Hz)',ylabel='Power spectral density (dBFS/Hz)',xlim=(70,10000),ylim=(-125,-45),title='Ground-rain versions: measured spectrum of the same five seconds')
    ax.legend();ax.grid(alpha=.2);save_plot(fig,out/'riverbed-rain-spectrum.png')
    fig,ax=plt.subplots(figsize=(9,3.5))
    glass=tracks['glass'][32*24000:40*24000].mean(axis=1)*gain
    f,t,p=signal.spectrogram(glass,24000,nperseg=1024,noverlap=768)
    im=ax.pcolormesh(32+t,f,10*np.log10(np.maximum(p,1e-13)),shading='auto',rasterized=True,cmap='magma',vmin=-105,vmax=-45)
    ax.set(xlabel='Song time (seconds)',ylabel='Frequency (Hz)',ylim=(0,6000),title='Struck glass: notes and decaying partials (32–40 seconds)')
    fig.colorbar(im,ax=ax,label='PSD (dBFS/Hz)');save_plot(fig,out/'riverbed-glass-spectrogram.png')
    shutil.copy2(ROOT/'docs/sphinx/_static/foley/riverbed.png',out/'riverbed-still.png')
    qr=qr_assets(card['permalink'],out)
    credit_card(card['title'],'Composition · synthesis · spatial audio',card['permalink'],ROOT/'docs/assets/submediant-logo.png',out/'production-qr.png',out/'submediant-credit.png')
    write_json(out/'manifest.json',dict(createdUtc=datetime.now(timezone.utc).isoformat(),productionId=card['productionId'],title=card['title'],permalink=card['permalink'],edition=card['edition'],owner='Richard Lee / Submediant production documentation',purpose='Short inline production examples, measured figures and canonical credit QR',retention='Retain reproducible documentation media',musicSeconds=216,inputs=inputs,runtime=runtime,clips=clips,qr=qr,sourcePlanSha256=actual_plan,referenceSourcePlanSha256=provenance['monoSourcePlanSha256'],exactReferenceSourceMatch=exact_reference,numericalVerification=('exact source match' if exact_reference else 'Re-synthesized in the recorded build runtime; not numerically verified against the reference. No claim that differences are floating-point-only.'),files={p.name:dict(sha256=digest(p),bytes=p.stat().st_size) for p in out.iterdir() if p.is_file()}))


def prepare():
    key,inputs,runtime=fingerprint()
    cache=BASE/'cache'/key
    if not (cache/'manifest.json').exists():
        if cache.exists():raise ValueError('Incomplete cache; retain it and use a fresh producer revision')
        cache.mkdir(parents=True)
        build(cache,inputs,runtime)
    manifest=load(cache/'manifest.json')
    for name,data in manifest['files'].items():
        if digest(cache/name)!=data['sha256']:raise ValueError('Cached production media changed: '+name)
    destination=BASE/'riverbed-resonance';destination.mkdir(parents=True,exist_ok=True)
    for name in [*manifest['files'],'manifest.json']:shutil.copy2(cache/name,destination/name)
    return destination


def prepare_project_card(media):
    from submediant.production_project import ProductionProjectService
    from submediant.production_project_model import ProjectWorkspace
    from submediant.production_project_cards import ProductionProjectCards
    project=EXAMPLE/'production-project.json'
    code=[ROOT/'src/submediant'/name for name in ['production_project.py','production_project_model.py','production_project_cards.py','production_handoff.py']]
    key=sha256((''.join(digest(p) for p in [project,media/'manifest.json',*code])).encode()).hexdigest()
    output=BASE/'project-card-cache'/key
    if not (output/'card-manifest.json').exists():
        if output.exists():raise ValueError('Incomplete project card cache; retain for review')
        manager=ProductionProjectService(ProjectWorkspace(ROOT))
        ProductionProjectCards(manager.workspace,manager).prepare(EXAMPLE,output,media,strict=True,public=True)
    manifest=load(output/'card-manifest.json')
    for name,expected in manifest['files'].items():
        if digest(output/name)!=expected:raise ValueError('Cached project card changed')
    stable=BASE/'riverbed-project-card';stable.mkdir(parents=True,exist_ok=True)
    for name in [*manifest['files'],'card-manifest.json']:
        target=stable/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(output/name,target)
    return stable


def publish(source,html):
    target=html/'_static/production-cards/riverbed-resonance';target.mkdir(parents=True,exist_ok=True)
    manifest=load(source/'manifest.json')
    for name in [*manifest['files'],'manifest.json']:shutil.copy2(source/name,target/name)
    for name,data in manifest['files'].items():
        if digest(target/name)!=data['sha256']:raise ValueError('Published media drift: '+name)
    project_card=BASE/'riverbed-project-card'
    prepared=load(project_card/'card-manifest.json')
    for name in prepared['files']:
        if name.startswith('assets/'):
            target=html/'production-cards'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(project_card/name,target)
    for name in manifest['files']:
        if name.endswith('.png'):
            target=html/'_images'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/name,target)
    page=html/'production-cards/riverbed-resonance.html'
    if page.exists():
        message=('These previews match the reference mono source performance exactly.' if manifest['exactReferenceSourceMatch'] else 'These previews were re-synthesized in this build runtime and are not numerically verified against the reference audio.')
        page.write_text(page.read_text().replace('<div id="riverbed-media-verification"></div>','<p id="riverbed-media-verification">'+message+'</p>'))
    return manifest


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(prepare())

if __name__=='__main__':main()
