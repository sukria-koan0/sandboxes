"""CLI entry point — zero dependencies, just argparse."""

import argparse
import sys
import time

from .garden import Garden


def cmd_random(garden: Garden, _args):
    print()
    print(f"  {garden.random()}")
    print()


def cmd_today(garden: Garden, _args):
    print()
    print(f"  {garden.today()}")
    print()


def cmd_add(garden: Garden, args):
    text = " ".join(args.text)
    if garden.add(text):
        print(f"Added. Garden now holds {len(garden)} koans.")
    else:
        print("This koan already exists in the garden.")


def cmd_list(garden: Garden, _args):
    for i, koan in enumerate(garden.koans):
        print(f"  [{i}] {koan}")
    print(f"\n  — {len(garden)} koans in the garden.")


def cmd_contemplate(garden: Garden, _args):
    """Show koans one at a time. Press Enter to continue, Ctrl+C to stop."""
    import random as rng

    koans = garden.koans[:]
    rng.shuffle(koans)

    print("\n  Contemplate. Press Enter for the next koan. Ctrl+C to stop.\n")
    try:
        for koan in koans:
            print(f"  {koan}")
            print()
            input("  ...")
            print()
    except (KeyboardInterrupt, EOFError):
        print("\n")


def main():
    parser = argparse.ArgumentParser(
        prog="koan",
        description="A minimalist garden of koans.",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("random", help="Show a random koan")
    sub.add_parser("today", help="Show the koan of the day")
    sub.add_parser("list", help="List all koans")
    sub.add_parser("contemplate", help="Interactive contemplation")

    p_add = sub.add_parser("add", help="Add a new koan")
    p_add.add_argument("text", nargs="+", help="The koan text")

    args = parser.parse_args()

    garden = Garden()

    commands = {
        "random": cmd_random,
        "today": cmd_today,
        "add": cmd_add,
        "list": cmd_list,
        "contemplate": cmd_contemplate,
    }

    if args.command is None:
        # Default: show today's koan
        cmd_today(garden, args)
    elif args.command in commands:
        commands[args.command](garden, args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
