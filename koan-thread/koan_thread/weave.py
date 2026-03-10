"""Narrative weaving — turns raw data into a morning brief."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .sources import Decision, PulseSummary


@dataclass
class Brief:
    """A woven morning brief."""

    koan: Optional[str] = None
    due_decisions: list[Decision] = field(default_factory=list)
    total_decisions: int = 0
    pulse: Optional[PulseSummary] = None
    observation: str = ""


# ---------------------------------------------------------------------------
# Heartbeat glyphs
# ---------------------------------------------------------------------------

GLYPHS = " .·:░▒▓█"


def heartbeat_glyph(count: int) -> str:
    """Map a commit count to an intensity glyph."""
    if count == 0:
        return GLYPHS[0]
    thresholds = [1, 2, 4, 7, 12, 20, 30]
    for i, t in enumerate(thresholds):
        if count < t:
            return GLYPHS[i]
    return GLYPHS[-1]


def render_heartbeat(last_7: list[int]) -> str:
    """Render a 7-day heartbeat strip (today on the right)."""
    return "".join(heartbeat_glyph(c) for c in reversed(last_7))


# ---------------------------------------------------------------------------
# Breath gauge
# ---------------------------------------------------------------------------


def render_breath(ratio: float, width: int = 20) -> str:
    """Render a breath gauge: creation vs destruction balance."""
    filled = round(ratio * width)
    bar = "█" * filled + "░" * (width - filled)
    pct = round(ratio * 100)
    if pct > 65:
        label = "creation"
    elif pct < 35:
        label = "pruning"
    else:
        label = "balance"
    return f"[{bar}] {pct}% {label}"


# ---------------------------------------------------------------------------
# Observation — narrative synthesis
# ---------------------------------------------------------------------------


def compose_observation(brief: Brief) -> str:
    """Generate a short narrative observation from the brief's data."""
    parts: list[str] = []

    # Decisions
    if brief.total_decisions == 0 and brief.koan is None:
        return "The garden is empty, the stone untouched. A blank page is also a beginning."

    if brief.due_decisions:
        n = len(brief.due_decisions)
        if n == 1:
            d = brief.due_decisions[0]
            parts.append(
                f'One decision awaits revisitation: "{d.title}" ({d.age_days}d old).'
            )
        else:
            parts.append(
                f"{n} decisions are due for revisitation. Past judgment seeks present eyes."
            )

    # Pulse
    if brief.pulse and brief.pulse.available:
        p = brief.pulse
        if p.recent_commits == 0:
            parts.append("No commits this week. The repo rests.")
        elif p.recent_commits > 20:
            parts.append(
                f"{p.recent_commits} commits this week — the code is restless."
            )
        elif p.recent_commits > 5:
            parts.append(
                f"{p.recent_commits} commits this week. A steady rhythm."
            )
        else:
            parts.append(
                f"{p.recent_commits} commits this week. Quiet, but present."
            )

        if p.breath_ratio > 0.8:
            parts.append("Almost pure creation — nothing pruned.")
        elif p.breath_ratio < 0.3:
            parts.append("More deletion than creation — a clearing.")

    # Koan tie-in
    if brief.koan and not brief.due_decisions and (not brief.pulse or not brief.pulse.available):
        parts.append("Today's koan stands alone. Let it.")

    if not parts:
        parts.append("All is quiet. The tools have nothing to report.")

    return " ".join(parts)


# ---------------------------------------------------------------------------
# Full render
# ---------------------------------------------------------------------------


def render_brief(brief: Brief) -> str:
    """Render a complete morning brief as terminal output."""
    lines: list[str] = []

    # Header
    lines.append("━" * 48)
    lines.append("  Morning Brief")
    lines.append("━" * 48)

    # Koan
    if brief.koan:
        lines.append("")
        lines.append(f'  "{brief.koan}"')

    # Due decisions
    if brief.due_decisions:
        lines.append("")
        lines.append(f"  Decisions due ({len(brief.due_decisions)})")
        for d in brief.due_decisions:
            verdict_hint = ""
            if d.revisit_count == 0:
                verdict_hint = "first revisit"
            else:
                verdict_hint = f"revisit #{d.revisit_count + 1}"
            lines.append(f"    [{d.id[:8]}] {d.title}")
            lines.append(f"             {d.age_days}d old · {verdict_hint}")
    elif brief.total_decisions > 0:
        lines.append("")
        lines.append(f"  No decisions due ({brief.total_decisions} recorded)")

    # Pulse
    if brief.pulse and brief.pulse.available:
        p = brief.pulse
        lines.append("")
        hb = render_heartbeat(p.last_7_days)
        lines.append(f"  Pulse  {hb}  ({p.recent_commits} commits / 7d)")
        lines.append(f"  Breath {render_breath(p.breath_ratio)}")

    # Observation
    lines.append("")
    lines.append(f"  {brief.observation}")

    lines.append("")
    lines.append("━" * 48)
    return "\n".join(lines)
