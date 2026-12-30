"""Guard the hand-maintained Luthier2 queue against omissions during research."""
from collections import Counter
from pathlib import Path
import re
import unittest


def research(name):
    folder = Path(__file__).resolve().parents[1] / "docs" / "inspiration"
    return (folder / f"luthier2-{name}.md").read_text(encoding="utf-8")


class InvestigationPlanTests(unittest.TestCase):
    def setUp(self):
        self.tasks = re.findall(
            r"^- \[[ xX]\] (\S+) (.+)$", research("plan"), re.MULTILINE
        )

    def test_unique_task_ids(self):
        ids = [key for key, _ in self.tasks]
        self.assertTrue(ids)
        self.assertCountEqual(ids, set(ids))

    def test_each_registered_gap_has_a_linked_task(self):
        projects = research("sources").split("## Reference data")[0]
        expected = Counter()
        for section in projects.split("\n### ")[1:]:
            title = section.splitlines()[0]
            anchor = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
            gaps = section.split("**Submediant gaps**")[1].split("**Next check.**")[0]
            count = gaps.count("\n* ")
            self.assertGreater(count, 0, title)
            expected[anchor] += count
        self.assertTrue(expected)
        actual = Counter()
        for key, task in self.tasks:
            if re.fullmatch(r"P\d+[a-z]+", key):
                link = re.search(r"\(luthier2-sources\.md#([^)]+)\)", task)
                self.assertIsNotNone(link, key)
                actual[link[1]] += 1
        self.assertEqual(actual, expected)

    def test_ranked_trials_and_wind_comparisons_are_tracked(self):
        for prefix, document, heading in (
            ("STR", "review-strings", "Ranked experiments"),
            ("HIT", "review-struck", "Ranked experiments"),
            ("AIR", "review-air", "Ranked experiments"),
            ("BODY", "review", "Shared mechanics and capture"),
            ("MOVE", "technique", "Technique comparisons"),
            ("WIND", "review-air", "First comparisons for brass and woodwinds"),
        ):
            with self.subTest(heading=heading, document=document):
                section = research(document).split("## " + heading)[1].split("\n## ")[0]
                rows = re.findall(r"^\| (\d+)[. ]", section, re.MULTILINE)
                self.assertTrue(rows)
                self.assertCountEqual(
                    [key for key, _ in self.tasks if key.startswith(prefix)],
                    [f"{prefix}{int(number):02}" for number in rows],
                )

    def test_dependency_order(self):
        from graphlib import CycleError
        from scripts.luthier2_queue import ready

        plan = research("plan")
        queue = ready(plan)
        from scripts.luthier2_queue import evidence_holds
        self.assertEqual(bool(queue or evidence_holds(plan)), "- [ ] " in plan)
        self.assertEqual([r[1] for r in queue], sorted((r[1] for r in queue), reverse=True))
        fixture = """## Dependency order
| A | B C | first |
| B | D | next |
| C | D | shared |
## Tasks
- [ ] A a
- [ ] B b
- [ ] C c
- [ ] D d
"""
        self.assertEqual(ready(fixture), [('A', 3, 'a')])
        self.assertEqual(ready(fixture.replace('[ ] A', '[x] A')), [('B', 1, 'b'), ('C', 1, 'c')])
        with self.assertRaises(CycleError):
            ready(fixture.replace('| C | D', '| C | A'))
        with self.assertRaisesRegex(ValueError, 'Unknown dependency'):
            ready(fixture.replace('| C | D', '| C | E'))

    def test_hold_keeps_scientific_prerequisites_and_release_is_not_completion(self):
        from scripts.luthier2_queue import evidence_holds, ready, retests

        fixture = """## Dependency order
| A | B | measurement |
## Evidence holds
| IDs | Release condition |
|---|---|
| A | calibrated input |
## Tasks
- [ ] A source
- [ ] B Revisit `trial`
- [x] C complete
"""
        self.assertEqual(evidence_holds(fixture), {'A': 'calibrated input'})
        self.assertEqual(ready(fixture), [])
        released = fixture.replace('| A | calibrated input |', '')
        self.assertEqual(ready(released), [('A', 1, 'source')])
        self.assertEqual(list(retests(released)), [('B', ['A'], 'Revisit `trial`')])
        self.assertEqual(ready(released.replace('[ ] A', '[x] A')), [('B', 0, 'Revisit `trial`')])
        for ids in ('A A', 'B', 'C', 'missing', ''):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                ready(fixture.replace('| A | calibrated', f'| {ids} | calibrated'))

    def test_review_precedes_pending_retries_without_changing_reuse_counts(self):
        from scripts.luthier2_queue import dependencies, ready, retests

        plan = research("plan")
        _, done, _, _, _ = dependencies(plan)
        if "ARCH01" not in done:
            for key, missing, _ in retests(plan):
                self.assertIn("ARCH01", missing, key)

        fixture = """## Dependency order
| A B | REVIEW | Schedule only |
| REVIEW | RETRY | Schedule only |
| A | RETRY | independent control |
## Tasks
- [ ] A first
- [ ] B second
- [ ] REVIEW check hierarchy
- [ ] RETRY Revisit `A` after review
"""
        self.assertEqual(ready(fixture), [('A', 1, 'first'), ('B', 0, 'second')])
        first = fixture.replace('[ ] A', '[x] A')
        self.assertEqual(ready(first), [('B', 0, 'second')])
        both = first.replace('[ ] B', '[x] B')
        self.assertEqual(ready(both), [('REVIEW', 0, 'check hierarchy')])
        reviewed = both.replace('[ ] REVIEW', '[x] REVIEW')
        self.assertEqual([key for key, _, _ in ready(reviewed)], ['RETRY'])

    def test_completed_negative_wind_results_cannot_unlock_forecasts(self):
        from scripts.luthier2_queue import dependencies, ready, retests

        plan = research("plan")
        _, done, parents, _, _ = dependencies(plan)
        waiting = {key: missing for key, missing, _ in retests(plan)}
        ranked = {key for key, _, _ in ready(plan)}
        for prerequisite, downstream in (
            ("RE53", ("RE43", "RE44")), ("RE54", ("RE40",)),
            ("RE60", ("RE43", "RE44")), ("RE61", ("RE40",)),
            ("RE64", ("RE43", "RE44")), ("RE65", ("RE40",)),
        ):
            for key in downstream:
                with self.subTest(key=key):
                    self.assertIn(prerequisite, parents[key])
                    if prerequisite not in done:
                        self.assertIn(prerequisite, waiting[key])
                        self.assertNotIn(key, ranked)

    def test_retests_keep_original_evidence_and_wait_for_prerequisites(self):
        from scripts.luthier2_queue import ready, retests
        plan = research("plan")
        for key, label in self.tasks:
            if '[Refuted]' in label or '[Inconclusive]' in label:
                self.assertTrue(any(other != key and description.startswith(f'Revisit `{key}`')
                                    for other, description in self.tasks) or
                                f'Retired `{key}`' in plan, key)
        fixture = """## Dependency order
| A | B | measurement |
| C | B | independent control |
## Tasks
- [x] A a
- [ ] C c
- [ ] B Revisit `A` with new evidence
"""
        self.assertEqual([(k, missing) for k,missing,_ in retests(fixture)], [('B',['C'])])
        self.assertEqual([k for k,_,_ in ready(fixture)], ['C'])
        unlocked = fixture.replace('[ ] C','[x] C')
        self.assertEqual(list(retests(unlocked))[0][1], [])
        self.assertEqual(list(retests(unlocked.replace('[ ] B','[x] B'))), [])


class ReferenceCoverageTests(unittest.TestCase):
    def test_every_project_has_one_pinned_comparison_route(self):
        sections = research('sources').split('## Reference data')[0].split('\n### ')[1:]
        inventory = research('comparison-inventory')
        rows = [line.strip('|').split('|') for line in inventory.splitlines()
                if re.match(r'^\| P\d+ ', line)]
        self.assertEqual(len(rows), len(sections))
        for i, (section, row) in enumerate(zip(sections, rows, strict=True), 1):
            number, project, pin, route, terms, control = (v.strip() for v in row)
            title = section.splitlines()[0]
            self.assertEqual(number, f'P{i:02d}')
            anchor = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
            self.assertEqual(project, f'[{title}](luthier2-sources.md#{anchor})')
            self.assertRegex(pin, r'^`(?:[a-f0-9]{12}|\d+\.\d+\.\d+)`$')
            self.assertIn('/'+pin.strip('`'), section.split('**Submediant gaps**')[0])
            self.assertIn(route, ('Replay','Engine','Tool','Hold'))
            self.assertTrue(terms and control)

    def test_external_comparison_tasks_match_eligibility(self):
        targets = {}
        for line in research('comparison-inventory').splitlines():
            if re.match(r'^\| P\d+ ',line):
                project, link, _, route, _, _ = (s.strip() for s in line.strip('|').split('|'))
                if route != 'Hold':
                    key = ('NF' if route == 'Tool' else 'IR') + project[1:]
                    targets[key] = link
        rows = re.findall(r'^- \[[ x]\] ((?:NF|IR)\d+) (\[.*?\]\(.*?\))',research('plan'),re.MULTILINE)
        self.assertCountEqual(rows, targets.items())
