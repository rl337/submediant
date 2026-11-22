"""Build an auditable result summary from frozen JSON; no audio decoding or fitting."""
import argparse
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[1]
GROUPS=(('temporal',slice(0,6)),('absolute',slice(6,17)),('relative',slice(17,28)),('level',slice(28,29)))


def group_losses(row):
    residual=row['contrast_residual']
    return {name:.25*statistics.mean(value*value for value in residual[span]) for name,span in GROUPS}


def generate(directory):
    directory=directory.resolve()
    if not directory.is_relative_to((ROOT/'build').resolve()):raise ValueError('Reports belong under build/')
    frozen=json.loads((directory/'fit.freeze.json').read_text())
    evaluation=json.loads((directory/'evaluation.json').read_text())
    if frozen['freeze_sha256']!=evaluation['freeze_sha256']:raise ValueError('Evaluation belongs to another freeze')
    candidates={}
    for kind,result in evaluation.get('candidates',{}).items():
        if 'error' in result:
            candidates[kind]=dict(error=result['error']);continue
        groups=[group_losses(row) for row in result['rows']]
        for row,parts in zip(result['rows'],groups):
            if abs(sum(parts.values())-row['contrast_loss'])>1e-10:raise ValueError('Feature-group accounting failed')
        fitted=frozen['fit']['candidates'][kind]
        candidates[kind]=dict(mean_contrast_loss=result['mean_contrast_loss'],median_contrast_loss=result['median_contrast_loss'],
            mean_rendition_loss=result['mean_rendition_loss'],
            mean_group_contributions={name:statistics.mean(row[name] for row in groups) for name,_ in GROUPS},
            per_pitch=[dict(pitch=row['pitch'],loss=row['contrast_loss'],groups=parts) for row,parts in zip(result['rows'],groups)],
            optimizer_converged=fitted['converged'],nfev=fitted['nfev'],
            parameter_bound_indices=[row['index'] for row in fitted['parameter_bounds'] if row['at_bound']],
            seconds_per_hit=result['seconds_per_hit'])
    summary=dict(protocol=frozen['protocol']['version'],freeze_sha256=frozen['freeze_sha256'],
        outcome=evaluation['outcome'],test_pitches=evaluation['evaluation_pitches'],quality_failures=evaluation['quality_failures'],
        candidates=candidates,paired_comparisons=evaluation.get('paired_comparisons',{}),
        qualification='Post-evaluation descriptive breakdown; the primary objective and all fitted models remain frozen.',
        prior_trial=evaluation.get('prior_trial'),limitations=evaluation['limitations'])
    target=directory/'analysis-summary.json';target.write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    lines=['# Frozen mallet-transfer experiment','',f"Protocol: `{summary['protocol']}`.",
           f"Outcome: `{summary['outcome']}`.",'',f"Freeze: `{summary['freeze_sha256']}`.",'',
           'Primary measure: error in the predicted rosewood-minus-hardrubber feature contrast. Lower is better.',
           'The temporal, absolute-spectrum, note-relative-spectrum and scaled RMS-level groups each have total weight 0.25.','']
    for kind,item in candidates.items():
        if 'error' in item:lines.extend((f"- {kind}: unavailable — {item['error']}",''));continue
        parts=', '.join(f'{name} {value:.6f}' for name,value in item['mean_group_contributions'].items())
        lines.extend((f"- {kind}: mean {item['mean_contrast_loss']:.6f}; median {item['median_contrast_loss']:.6f}.",
                      f"  Group contributions: {parts}.",f"  Parameter bounds reached: {item['parameter_bound_indices']}.",''))
    lines.extend(('## Paired pitch results',''))
    for alternative,item in summary['paired_comparisons'].items():
        lines.extend((f"Contact minus {alternative}: mean {item['mean_difference']:+.6f}; median {item['median_difference']:+.6f}; "
                      f"contact favored on {item['pitches_favoring_contact']}/{item['pitches']} pitches.",''))
        for row in item['per_pitch']:lines.append(f"- MIDI {row['pitch']}: {row['contact_minus_alternative']:+.6f}")
        lines.append('')
    lines.extend(('## Interpretation limits','',
        'This is one instrument/session with unmatched striking force and unknown specimen geometry. The reference contact pulse is assumed, not measured.',
        'The original C6 trial remains inconclusive after its quality-gate failure. This result concerns the separately reserved F4–B4 cohort.',
        'Bound saturation and the small correlated pitch sample limit physical interpretation. No post-test tuning or production-default change was made.',''))
    (directory/'report.md').write_text('\n'.join(lines))
    print(json.dumps(dict(report=str(directory/'report.md'),summary=str(target),
                         mean_losses={k:v.get('mean_contrast_loss') for k,v in candidates.items()},
                         group_contributions={k:v.get('mean_group_contributions') for k,v in candidates.items()}),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('run',type=Path)
    generate(parser.parse_args().run)
