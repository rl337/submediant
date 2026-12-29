"""List ready Luthier2 investigations by remaining downstream reach."""
from graphlib import TopologicalSorter
from itertools import product
from pathlib import Path
import re


def dependencies(plan: str):
    tasks = re.findall(r"^- \[([ xX])\] (\S+) (.+)$", plan, re.MULTILINE)
    descriptions = {key: label for _, key, label in tasks}
    if not tasks or len(tasks) != len(descriptions):
        raise ValueError("Missing or duplicate task IDs")
    done = {key for mark, key, _ in tasks if mark.lower() == "x"}
    parents = {key: set() for key in descriptions}
    children = {key: set() for key in descriptions}
    table = plan.split("## Dependency order\n", 1)[1].split("\n## ", 1)[0]
    for row in table.splitlines():
        if not row.startswith("| ") or row.startswith("| Foundation |"):
            continue
        _, sources, targets, reason, _ = row.split("|")
        for source, target in product(sources.split(), targets.split()):
            if source not in parents or target not in parents:
                raise ValueError(f"Unknown dependency {source} -> {target}")
            parents[target].add(source)
            # Scheduling affects readiness and cycle checks, not scientific reuse.
            if reason.strip() != "Schedule only":
                children[source].add(target)
    order = tuple(TopologicalSorter(parents).static_order())
    return descriptions, done, parents, children, order


def retests(plan: str):
    descriptions, done, parents, _, _ = dependencies(plan)
    for key, label in descriptions.items():
        if key not in done and label.startswith("Revisit `"):
            yield key, sorted(parents[key] - done), label


def evidence_holds(plan: str):
    """Read the open obligations parked outside the ranked work list."""
    descriptions, done, *_ = dependencies(plan)
    return _holds(plan, descriptions, done)


def _holds(plan, descriptions, done):
    heading = "## Evidence holds\n"
    if plan.count(heading) > 1:
        raise ValueError("Duplicate evidence section")
    section = plan.partition(heading)[2].split("\n## ", 1)[0]
    holds = {}
    for row in section.splitlines():
        if not row.startswith("| ") or row.startswith("| IDs |"):
            continue
        _, ids, reason, _ = row.split("|")
        if not ids.strip() or not reason.strip():
            raise ValueError("Evidence hold needs IDs and a release condition")
        for key in ids.split():
            if key not in descriptions or key in done or key in holds:
                raise ValueError(f"Unknown, closed or duplicate evidence hold {key}")
            if descriptions[key].startswith("Revisit `"):
                raise ValueError(f"Track retry prerequisites in dependency order for {key}")
            holds[key] = reason.strip()
    return holds


def ready(plan: str):
    descriptions, done, parents, children, order = dependencies(plan)
    holds = _holds(plan, descriptions, done)
    downstream = {}
    for key in reversed(order):
        downstream[key] = children[key] - done
        for child in children[key]:
            downstream[key].update(downstream[child])
    available = [(key, len(downstream[key]), label) for key, label in descriptions.items()
                 if key not in done and key not in holds and parents[key] <= done]
    return sorted(available, key=lambda item: -item[1])


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "docs/inspiration/luthier2-plan.md"
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    views = parser.add_mutually_exclusive_group()
    views.add_argument("--evidence", action="store_true", help="List parked investigations and their release conditions")
    views.add_argument("--retests", action="store_true", help="Include pending retests and missing prerequisites")
    plan = path.read_text(encoding="utf-8")
    args = parser.parse_args()
    if args.evidence:
        for key, reason in evidence_holds(plan).items():
            print(f"{key:8} {reason}")
    elif args.retests:
        for key, missing, label in retests(plan):
            print(key, ", ".join(missing) if missing else "ready for review", label)
    else:
        for key, count, label in ready(plan):
            print(f"{key:8} {count:3}  {label}")
