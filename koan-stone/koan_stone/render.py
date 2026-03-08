"""Terminal rendering for decision journal."""

from datetime import date

from .stone import Decision


def render_decision(d: Decision, verbose: bool = False) -> str:
    """Render a single decision for terminal display."""
    lines = []
    status = _status_icon(d)
    age = _age_label(d.age_days)

    lines.append(f"  {status} [{d.id}] {d.title}")
    lines.append(f"    decided {d.decided_on} ({age})")

    if d.tags:
        lines.append(f"    tags: {', '.join(d.tags)}")

    if d.verdict:
        lines.append(f"    verdict: {_verdict_label(d.verdict)}")

    revisit_label = "overdue" if d.is_due else f"next revisit {d.revisit_on}"
    lines.append(f"    {revisit_label} (revisited {d.revisit_count}x)")

    if verbose:
        lines.append("")
        lines.append(f"    Reasoning:")
        for line in d.reasoning.splitlines():
            lines.append(f"      {line}")
        if d.reflections:
            lines.append("")
            lines.append(f"    Reflections:")
            for r in d.reflections:
                lines.append(f"      {r}")

    return "\n".join(lines)


def render_due_summary(decisions: list[Decision]) -> str:
    """Render a summary of decisions due for revisiting."""
    if not decisions:
        return "  No decisions due for revisiting. Your stones rest quietly."

    lines = [f"  {len(decisions)} decision(s) awaiting revisitation:\n"]
    for d in decisions:
        overdue_days = (date.today() - date.fromisoformat(d.revisit_on)).days
        urgency = f"{overdue_days}d overdue" if overdue_days > 0 else "due today"
        lines.append(f"  [{d.id}] {d.title} — {urgency}")
    return "\n".join(lines)


def render_stats(stats: dict) -> str:
    """Render journal statistics."""
    lines = [
        f"  Decisions recorded: {stats['total']}",
        f"  Due for revisit:    {stats['due']}",
        f"  Revisited:          {stats['revisited']}",
    ]
    if stats["verdicts"]:
        parts = []
        for v, count in sorted(stats["verdicts"].items()):
            parts.append(f"{_verdict_label(v)}: {count}")
        lines.append(f"  Verdicts:           {', '.join(parts)}")
    if stats["oldest_days"] > 0:
        lines.append(f"  Oldest decision:    {stats['oldest_days']} days ago")
    return "\n".join(lines)


def render_revisit_prompt(d: Decision) -> str:
    """Render the revisit prompt for a decision."""
    lines = [
        "",
        f"  Revisiting: {d.title}",
        f"  Decided on: {d.decided_on} ({d.age_days} days ago)",
        "",
        f"  Original reasoning:",
    ]
    for line in d.reasoning.splitlines():
        lines.append(f"    {line}")

    if d.reflections:
        lines.append("")
        lines.append(f"  Previous reflections:")
        for r in d.reflections:
            lines.append(f"    {r}")

    lines.append("")
    lines.append("  Was this the right call?")
    lines.append("  [h]eld — the reasoning still stands")
    lines.append("  [e]volved — right spirit, different shape")
    lines.append("  [w]rong — I'd decide differently now")
    lines.append("")
    return "\n".join(lines)


def _status_icon(d: Decision) -> str:
    if d.is_due:
        return "?"
    if d.verdict == "held":
        return "+"
    if d.verdict == "wrong":
        return "x"
    if d.verdict == "evolved":
        return "~"
    return "."


def _age_label(days: int) -> str:
    if days == 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 7:
        return f"{days} days ago"
    if days < 30:
        weeks = days // 7
        return f"{weeks} week{'s' if weeks > 1 else ''} ago"
    if days < 365:
        months = days // 30
        return f"{months} month{'s' if months > 1 else ''} ago"
    years = days // 365
    return f"{years} year{'s' if years > 1 else ''} ago"


def _verdict_label(verdict: str) -> str:
    labels = {
        "held": "held (still true)",
        "wrong": "wrong (would change)",
        "evolved": "evolved (right spirit, new shape)",
    }
    return labels.get(verdict, verdict)
