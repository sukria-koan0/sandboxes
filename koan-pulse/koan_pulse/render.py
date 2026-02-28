"""Render vital signs as ASCII art."""

from datetime import datetime, timedelta

from .pulse import VitalSigns


# Heartbeat glyphs — activity level mapped to visual intensity
HEARTBEAT_GLYPHS = " .·:░▒▓█"


def render_heartbeat(vitals: VitalSigns, width: int = 60) -> str:
    """Render daily commit activity as a heartbeat line."""
    if not vitals.days:
        return "  (silence)"

    day_keys = sorted(vitals.days.keys())
    first = datetime.strptime(day_keys[0], "%Y-%m-%d")
    last = datetime.strptime(day_keys[-1], "%Y-%m-%d")
    span = max(1, (last - first).days + 1)

    # Build activity array for the full span (including silent days)
    activity = []
    for i in range(span):
        day = (first + timedelta(days=i)).strftime("%Y-%m-%d")
        if day in vitals.days:
            activity.append(vitals.days[day].commits)
        else:
            activity.append(0)

    # Compress to width if needed
    if len(activity) > width:
        compressed = []
        chunk_size = len(activity) / width
        for i in range(width):
            start = int(i * chunk_size)
            end = int((i + 1) * chunk_size)
            chunk = activity[start:end]
            compressed.append(sum(chunk) / max(1, len(chunk)))
        activity = compressed

    # Normalize to glyph range
    max_val = max(activity) if activity else 1
    glyphs = len(HEARTBEAT_GLYPHS) - 1

    line = ""
    for val in activity:
        if max_val > 0:
            level = int((val / max_val) * glyphs)
        else:
            level = 0
        line += HEARTBEAT_GLYPHS[level]

    return line


def render_hour_heatmap(vitals: VitalSigns) -> list[str]:
    """Render 24h commit distribution as a horizontal bar chart."""
    lines = []
    max_h = max(vitals.hour_distribution) if any(vitals.hour_distribution) else 1
    bar_width = 30

    for hour in range(24):
        count = vitals.hour_distribution[hour]
        bar_len = int((count / max_h) * bar_width) if max_h > 0 else 0
        bar = "█" * bar_len
        label = f"  {hour:02d}h "
        lines.append(f"{label}{bar}")

    return lines


def render_breath(vitals: VitalSigns) -> str:
    """Render the breath ratio (add/remove balance) as a visual gauge."""
    ratio = vitals.breath_ratio
    width = 40
    pos = int(ratio * width)

    bar = "─" * pos + "●" + "─" * (width - pos)
    left = "- del"
    right = "add +"

    return f"  {left} [{bar}] {right}"


def render_full(vitals: VitalSigns, width: int = 60) -> str:
    """Render the complete pulse report."""
    lines = []

    # Title
    lines.append("")
    lines.append("  ╔══════════════════════════════════╗")
    lines.append("  ║         k ō a n · p u l s e      ║")
    lines.append("  ╚══════════════════════════════════╝")
    lines.append("")

    # Vital signs summary
    lines.append("  ── vital signs ──")
    lines.append("")
    lines.append(f"  commits     {vitals.total_commits}")
    lines.append(f"  lifespan    {vitals.lifespan_days} days")
    lines.append(f"  authors     {vitals.unique_authors}")
    lines.append(f"  rhythm      {vitals.avg_commits_per_day:.1f} commits/day")
    lines.append(f"  longest     {vitals.longest_silence_days}d silence")
    lines.append(
        f"  flow        +{vitals.total_insertions} / -{vitals.total_deletions}"
    )
    lines.append("")

    # Heartbeat
    lines.append("  ── heartbeat ──")
    lines.append("")
    hb = render_heartbeat(vitals, width)
    lines.append(f"  {hb}")

    day_keys = sorted(vitals.days.keys())
    if day_keys:
        lines.append(f"  {day_keys[0]}{' ' * max(1, len(hb) - 20)}{day_keys[-1]}")
    lines.append("")

    # Breath
    lines.append("  ── breath ──")
    lines.append("")
    lines.append(render_breath(vitals))
    pct = int(vitals.breath_ratio * 100)
    label = _breath_label(vitals.breath_ratio)
    lines.append(f"  {pct}% additive — {label}")
    lines.append("")

    # Hour heatmap
    lines.append("  ── circadian rhythm ──")
    lines.append("")
    for h_line in render_hour_heatmap(vitals):
        lines.append(h_line)
    lines.append("")

    # Observation
    observation = narrate(vitals)
    if observation:
        lines.append("  ── observation ──")
        lines.append("")
        lines.append(f"  {observation}")
        lines.append("")

    return "\n".join(lines)


def _breath_label(ratio: float) -> str:
    """Interpret the breath ratio."""
    if ratio > 0.85:
        return "this codebase mostly grows"
    elif ratio > 0.65:
        return "building more than pruning"
    elif ratio > 0.45:
        return "balanced — equal parts creation and destruction"
    elif ratio > 0.25:
        return "pruning more than planting"
    else:
        return "this codebase is shrinking"


def narrate(vitals: VitalSigns) -> str:
    """Generate a poetic observation from the vital signs."""
    if vitals.total_commits < 5:
        return "A young heartbeat. The story is just beginning."

    observations = []

    # Silence pattern
    if vitals.longest_silence_days > 30:
        observations.append(
            f"A silence of {vitals.longest_silence_days} days. "
            "Some gardens need winter."
        )
    elif vitals.longest_silence_days > 7:
        observations.append(
            f"{vitals.longest_silence_days} days of stillness — "
            "a pause, not an ending."
        )

    # Rhythm pattern
    if vitals.avg_commits_per_day > 10:
        observations.append("A frantic pulse. This code is being chased by something.")
    elif vitals.avg_commits_per_day > 3:
        observations.append("A steady heartbeat. Disciplined hands at work.")
    elif vitals.avg_commits_per_day < 0.2:
        observations.append(
            "Rare pulses, far apart. Either patience, or forgetting."
        )

    # Solo vs team
    if vitals.unique_authors == 1:
        observations.append("One voice. A solo composition.")
    elif vitals.unique_authors > 5:
        observations.append(
            f"{vitals.unique_authors} voices weaving through the same codebase. "
            "How do they hear each other?"
        )

    # Busiest day
    if vitals.busiest_day_commits > 20:
        observations.append(
            f"On {vitals.busiest_day}, {vitals.busiest_day_commits} commits. "
            "Something was urgent — or someone was in flow."
        )

    # Night owl / early bird
    night_commits = sum(vitals.hour_distribution[0:6])
    morning_commits = sum(vitals.hour_distribution[6:12])
    afternoon_commits = sum(vitals.hour_distribution[12:18])
    evening_commits = sum(vitals.hour_distribution[18:24])
    total = night_commits + morning_commits + afternoon_commits + evening_commits

    if total > 0:
        if night_commits / total > 0.3:
            observations.append(
                "The deepest work happens after midnight. A night creature."
            )
        elif morning_commits / total > 0.4:
            observations.append(
                "Most commits land before noon. An early riser's discipline."
            )

    # Deletion-heavy
    if vitals.breath_ratio < 0.3 and vitals.total_commits > 20:
        observations.append(
            "More lines removed than added. "
            "The senior developer deletes code all day and ships more than anyone."
        )

    if not observations:
        return "A codebase at rest. Its patterns are its own."

    return observations[0]
