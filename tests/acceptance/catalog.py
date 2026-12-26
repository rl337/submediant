"""Read authored stages, preserve archive provenance and generate the guide."""
from dataclasses import dataclass
import json
from math import isfinite
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests/fixtures/acceptance"
GUIDE = ROOT / "docs/guides/luthier2-acceptance.md"
ARCHIVE = ROOT / "docs/requirements/stories/luthier2-experiments.md"
SLUG = re.compile(r"[a-z][a-z0-9_]*")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field {key}")
        result[key] = value
    return result


def number(value):
    return type(value) in (int, float) and isfinite(value)


def scalar(value):
    return type(value) in (str, bool) or number(value)


@dataclass(frozen=True)
class Step:
    verb: str
    arguments: dict
    expectations: dict

    @classmethod
    def parse(cls, row):
        if not isinstance(row, dict) or set(row) != {"do", "with", "expect"}:
            raise ValueError("step requires do, with, expect")
        verb, args, expectations = row["do"], row["with"], row["expect"]
        if not isinstance(verb, str) or not SLUG.fullmatch(verb) or not isinstance(args, dict):
            raise ValueError("invalid operation or arguments")
        if not isinstance(expectations, dict) or not expectations:
            raise ValueError("missing expectations")
        for metric, rule in expectations.items():
            if not metric or not isinstance(rule, dict) or len(rule) != 1:
                raise ValueError(f"expected one comparison for {metric}")
            [(op, target)] = rule.items()
            if op not in ("eq", "gt", "gte", "lt", "lte") or not scalar(target):
                raise ValueError(f"invalid expectation {metric} {rule}")
            if op != "eq" and not number(target):
                raise ValueError(f"expected numeric bound for {metric}")
        return cls(verb, args, expectations)


@dataclass(frozen=True)
class Story:
    path: Path
    id: str
    archive: str | None
    requirement: str | None
    persona: str
    title: str
    description: str
    implementation: str
    validation: str
    sources: tuple[str, ...]
    control: str
    steps: tuple[Step, ...]


def archive_entries():
    entries = {}
    for section in ARCHIVE.read_text(encoding="utf-8").split("\n## "):
        match = re.search(r"\*\*Story\*\* `(\w+)`", section)
        if match:
            evidence = re.search(r"\[Protocol and evidence\]\(([^)]+)\)", section)[1]
            entries[match[1]] = (section.splitlines()[0], evidence.replace("../../", "../"))
    return entries


def personas():
    text = (ROOT / "docs/personas.md").read_text(encoding="utf-8")
    return {name.lower().replace(" ", "_"): name for name in re.findall(r"^## (.+?) — ", text, re.M)}


def requirements():
    text = (ROOT / "docs/requirements/luthier.md").read_text(encoding="utf-8")
    return {key: title for key, title in re.findall(r"^### (LUT-[0-9]+) — (.+)$", text, re.M)}


def read_stories(folder=FIXTURES):
    people, entries = personas(), archive_entries()
    current = requirements()
    stories = []
    ids = set()
    for path in sorted(folder.rglob("*.json")):
        try:
            if path.parent.parent != folder:
                raise ValueError("expected <suite>/<stage>.json")
            row = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
            # Also reject overflow and non-finite numbers inside operation arguments.
            json.dumps(row, allow_nan=False)
            if not isinstance(row, dict) or len({"archive", "requirement"} & row.keys()) != 1:
                raise ValueError("expected exactly one archive or requirement ID")
            owner = "archive" if "archive" in row else "requirement"
            if set(row) != (set(Story.__annotations__) - {"path", "archive", "requirement"}) | {owner}:
                raise ValueError("incorrect story fields")
            sources = row.pop("sources")
            if not isinstance(sources, list) or not sources:
                raise ValueError("expected nonempty sources array")
            for source in sources:
                if (not isinstance(source, str)
                        or not re.fullmatch(r"src/submediant/(?:[a-zA-Z0-9_]+/)*[a-zA-Z0-9_]+[.]py", source)
                        or not (ROOT / source).is_file()
                        or not (ROOT / source).resolve().is_relative_to(ROOT / "src/submediant")):
                    raise ValueError(f"invalid product source {source!r}")
            if len(set(sources)) != len(sources):
                raise ValueError("duplicate product source")
            steps = row.pop("steps")
            if not isinstance(steps, list) or not steps:
                raise ValueError("missing steps")
            if not all(isinstance(s, str) and s.strip() for s in row.values()):
                raise ValueError("empty story field")
            if not SLUG.fullmatch(row["id"]) or row["id"] in ids:
                raise ValueError(f"invalid or duplicate story ID {row['id']}")
            if row["persona"] not in people or row[owner] not in (entries if owner == "archive" else current):
                raise ValueError("unknown persona, archive or requirement")
            row.setdefault("archive", None)
            row.setdefault("requirement", None)
            ids.add(row["id"])
            stories.append(Story(path, **row, sources=tuple(sources), steps=tuple(map(Step.parse, steps))))
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
    if not stories:
        raise ValueError("no stories found")
    return stories


def guide(stories):
    people, entries = personas(), archive_entries()
    current = requirements()
    linked = {s.archive for s in stories if s.archive}
    archived = sum(bool(s.archive) for s in stories)

    def count(n):
        return f"{n} stage" if n == 1 else f"{n} stages"

    lines = ["# Luthier2 acceptance stories", "",
             "Generated from [authored stages](../../tests/fixtures/acceptance). "
             "Run `PYTHONPATH=src:tests python -m acceptance sync` to regenerate.", "",
             f"The suite contains {count(len(stories))}. New claims account for {count(len(stories)-archived)}. "
             f"Historical comparisons account for {count(archived)} from {len(linked)} of "
             f"{len(entries)} [historical entries](../requirements/stories/luthier2-experiments.md). "
             "Passing a stage establishes only its stated claim. Historical verdicts remain separate.", "",
             "See the [partial migration checklist](luthier2-partial-migrations.md) for review status and evidence limits.", "",
             "Run `PYTHONPATH=src:tests python -m acceptance run` to exercise all stages. "
             "Append a stage ID to select one.", ""]
    for story in stories:
        if story.archive:
            title, evidence = entries[story.archive]
        else:
            title = current[story.requirement]
            anchor = re.sub(r"[^a-z0-9 -]", "", f"{story.requirement} — {title}".lower()).replace(" ", "-")
            evidence = f"../requirements/luthier.md#{anchor}"
        lines.extend([f"## {story.title}", "",
                      f"{people[story.persona]} · [`{story.id}`](../../{story.path.relative_to(ROOT).as_posix()}) "
                      f"· [{title}]({evidence}) · `{story.archive or story.requirement}`", ""])
        for label in ("description", "implementation", "validation"):
            lines.extend([f"### {label.title()}", "", getattr(story, label), ""])
            if label == "implementation":
                lines.extend([" · ".join(f"[`{Path(src).name}`](../../{src})" for src in story.sources), ""])
        lines.extend([f"**Control** — {story.control}", ""])
    lines.extend(["## Archive entries awaiting a first stage", ""])
    if linked == set(entries):
        lines.append("Every historical entry has a first stage. See the [partial migration checklist]"
                     "(luthier2-partial-migrations.md) for comparison details.")
    for key, (title, evidence) in entries.items():
        if key not in linked:
            lines.append(f"- [ ] [{title}]({evidence}) · `{key}`")
    return "\n".join(lines).rstrip() + "\n"
