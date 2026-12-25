"""Synchronize, check or execute the authored stories."""
import argparse
from .catalog import GUIDE, guide, read_stories
from .config import new_runner


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sync", help="generate the acceptance guide")
    commands.add_parser("check", help="validate operations and detect a stale guide")
    run = commands.add_parser("run", help="execute all stages or one exact story ID")
    run.add_argument("story", nargs="?")
    args = parser.parse_args()
    stories = read_stories()
    if args.command == "run":
        selected = [s for s in stories if args.story is None or s.id == args.story]
        if not selected:
            parser.error(f"unknown story {args.story}")
        for story in selected:
            new_runner().run(story)
            print(f"PASS {story.id} (steps: {len(story.steps)})", flush=True)
        return
    runner = new_runner()
    for story in stories:
        for step in story.steps:
            runner.operation(step)
    expected = guide(stories)
    if args.command == "sync":
        GUIDE.write_text(expected, encoding="utf-8")
    elif not GUIDE.is_file() or GUIDE.read_text(encoding="utf-8") != expected:
        parser.error("stale guide, run python -m acceptance sync")


if __name__ == "__main__":
    main()
