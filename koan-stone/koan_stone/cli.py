"""CLI for koan-stone — decision journal with spaced revisitation."""

import argparse
import sys
from pathlib import Path

from .render import (
    render_decision,
    render_due_summary,
    render_revisit_prompt,
    render_stats,
)
from .stone import Decision, Stone


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="stone",
        description="A decision journal. Record, revisit, reflect.",
    )
    parser.add_argument(
        "--store",
        type=Path,
        default=None,
        help="Path to decisions file (default: ~/.koan-stone/decisions.json)",
    )
    sub = parser.add_subparsers(dest="command")

    # record
    rec = sub.add_parser("record", help="Record a new decision")
    rec.add_argument("title", help="What you decided")
    rec.add_argument("reasoning", help="Why you decided it")
    rec.add_argument("--tag", action="append", default=[], help="Tag (repeatable)")
    rec.add_argument("--revisit", type=int, default=None, help="Days until first revisit")

    # due
    sub.add_parser("due", help="Show decisions due for revisiting")

    # list
    ls = sub.add_parser("list", help="List all decisions")
    ls.add_argument("--tag", default=None, help="Filter by tag")
    ls.add_argument("--verdict", default=None, help="Filter by verdict")
    ls.add_argument("-v", "--verbose", action="store_true", help="Show reasoning")

    # show
    sh = sub.add_parser("show", help="Show a specific decision")
    sh.add_argument("id", help="Decision ID (or prefix)")

    # revisit
    rev = sub.add_parser("revisit", help="Revisit a due decision")
    rev.add_argument("id", nargs="?", default=None, help="Decision ID (or next due)")
    rev.add_argument("--verdict", choices=["held", "wrong", "evolved"], help="Verdict")
    rev.add_argument("--reflection", default=None, help="Your reflection")

    # stats
    sub.add_parser("stats", help="Journal statistics")

    # remove
    rm = sub.add_parser("remove", help="Remove a decision")
    rm.add_argument("id", help="Decision ID (or prefix)")

    args = parser.parse_args(argv)
    store = Stone(args.store)

    if args.command is None:
        return _cmd_default(store)
    if args.command == "record":
        return _cmd_record(store, args)
    if args.command == "due":
        return _cmd_due(store)
    if args.command == "list":
        return _cmd_list(store, args)
    if args.command == "show":
        return _cmd_show(store, args)
    if args.command == "revisit":
        return _cmd_revisit(store, args)
    if args.command == "stats":
        return _cmd_stats(store)
    if args.command == "remove":
        return _cmd_remove(store, args)

    parser.print_help()
    return 0


def _cmd_default(store: Stone) -> int:
    """Default: show due decisions or stats."""
    due = store.due()
    if due:
        print(render_due_summary(due))
    else:
        stats = store.stats()
        if stats["total"] == 0:
            print("  Your journal is empty. Use 'stone record' to begin.")
        else:
            print(render_due_summary([]))
            print()
            print(render_stats(stats))
    return 0


def _cmd_record(store: Stone, args: argparse.Namespace) -> int:
    d = Decision.create(
        title=args.title,
        reasoning=args.reasoning,
        tags=args.tag,
        revisit_days=args.revisit,
    )
    store.record(d)
    print(f"  Recorded [{d.id}]: {d.title}")
    print(f"  First revisit: {d.revisit_on}")
    return 0


def _cmd_due(store: Stone) -> int:
    print(render_due_summary(store.due()))
    return 0


def _cmd_list(store: Stone, args: argparse.Namespace) -> int:
    if args.tag:
        decisions = store.by_tag(args.tag)
    elif args.verdict:
        decisions = store.by_verdict(args.verdict)
    else:
        decisions = store.all()

    if not decisions:
        print("  No decisions found.")
        return 0

    for d in decisions:
        print(render_decision(d, verbose=args.verbose))
        print()
    return 0


def _cmd_show(store: Stone, args: argparse.Namespace) -> int:
    d = store.get(args.id)
    if not d:
        print(f"  Decision '{args.id}' not found.", file=sys.stderr)
        return 1
    print(render_decision(d, verbose=True))
    return 0


def _cmd_revisit(store: Stone, args: argparse.Namespace) -> int:
    if args.id:
        d = store.get(args.id)
        if not d:
            print(f"  Decision '{args.id}' not found.", file=sys.stderr)
            return 1
    else:
        due = store.due()
        if not due:
            print("  No decisions due for revisiting.")
            return 0
        d = due[0]

    if not args.verdict or not args.reflection:
        print(render_revisit_prompt(d))
        if not args.verdict:
            print("  Use: stone revisit [id] --verdict held|wrong|evolved --reflection '...'")
            return 0

    d.record_revisit(args.reflection or "", args.verdict)
    store._save()
    print(f"  Revisited [{d.id}]: {d.title}")
    print(f"  Verdict: {args.verdict}")
    print(f"  Next revisit: {d.revisit_on}")
    return 0


def _cmd_stats(store: Stone) -> int:
    stats = store.stats()
    if stats["total"] == 0:
        print("  No decisions recorded yet.")
        return 0
    print(render_stats(stats))
    return 0


def _cmd_remove(store: Stone, args: argparse.Namespace) -> int:
    if store.remove(args.id):
        print(f"  Removed decision '{args.id}'.")
        return 0
    print(f"  Decision '{args.id}' not found.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
