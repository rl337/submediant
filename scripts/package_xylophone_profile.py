"""Promote verified synthetic recipes, never reference recordings, to runtime data."""
from hashlib import sha256
import json
from pathlib import Path

from submediant.component_model import require,identity
from submediant.mallet_response_graph import ResponseParameters
from submediant.song_model import SongData
from submediant.studio import Studio,StudioDefinition
from submediant.wire_format import canonical_hash
from scripts.fitted_bridge_evidence import verify_archive

ROOT=Path(__file__).resolve().parents[1]


def package():
    study=ROOT/'build/fitted-mallet-bridge-v2'
    frozen=verify_archive(ROOT/'build/mallet-transfer-v2')
    report=json.loads((study/'report.json').read_text())
    require(report['accepted'] is True and report['freeze_sha256']==frozen['freeze_sha256'],
            'Bridge must have accepted frozen evidence')
    expected={(pitch,mallet) for pitch in range(65,84) for mallet in ('hardrubber','rosewood')}
    rows=[r for r in report['rows'] if r['kind']=='empirical-tilt' and r['scope']=='core']
    require(len(rows)==38 and {(r['pitch'],r['mallet']) for r in rows}==expected and all(r['passed'] for r in rows),
            'Incomplete accepted empirical-tilt domain')
    hits=[]
    for row in rows:
        name=f"empirical-tilt-{row['pitch']}-{row['mallet']}"
        wire=json.loads((study/'sequences'/f'{name}.json').read_text())
        song=SongData.from_dict(wire)
        rendered=Studio(StudioDefinition.modal()).session(song).render_audio()
        require(sha256(rendered).hexdigest()==row['wav_sha256'],'Accepted recipe changed')
        recipe=wire['assets']['fitted'][0]['recipe']
        hits.append(dict(pitch=row['pitch'],mallet=row['mallet'],recipe=recipe,
                         recipeSha256=canonical_hash(recipe),wavSha256=row['wav_sha256']))
    parameters=frozen['fit']['candidates']['empirical-tilt']['parameters']
    data=dict(format='submediant.pinned-xylophone-profile',version=1,id='effective-tilt-v2',
              candidate='empirical-tilt',freezeSha256=frozen['freeze_sha256'],
              bridgeReportSha256=sha256((study/'report.json').read_bytes()).hexdigest(),
              compiler=report['implementation'],parameters=parameters,
              parameterIdentity=identity(ResponseParameters(**parameters)),hits=hits,
              qualification='Synthetic effective-profile recipes, not recorded samples. Unknown geometry, strike force, capture and dataset licensing qualifications remain open. Unit response only; native velocity is authored linear scaling.')
    destination=ROOT/'src/submediant/data/xylophone/effective-tilt-v2.json'
    payload=json.dumps(data,indent=2,allow_nan=False)+'\n'
    if destination.exists(): require(destination.read_text()==payload,'Refusing to replace a different pinned profile')
    else:
        destination.parent.mkdir(parents=True,exist_ok=True);destination.write_text(payload)
    print(destination)


if __name__=='__main__':package()
