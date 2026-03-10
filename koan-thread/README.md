# koan-thread

Morning brief that weaves [koan-garden](../koan-garden), [koan-stone](../koan-stone), and [koan-pulse](../koan-pulse) into a unified narrative.

## What it does

Reads from three sources:
- **Garden** (`~/.koan-garden/garden.json`) — today's koan
- **Stone** (`~/.koan-stone/decisions.json`) — decisions due for revisitation
- **Pulse** (git log) — repository heartbeat and breath

Renders a morning brief with ASCII art vitals and a narrative observation.

## Usage

```
thread                     # brief for current repo
thread --repo /path/to/repo
thread --quiet             # observation line only
thread --garden /path/to/garden.json
thread --stone /path/to/decisions.json
```

## Example output

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Morning Brief
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  "The tool that watches the watcher — who adjusts the lens?"

  Decisions due (1)
    [a1b2c3d4] Use zero dependencies
                 30d old · first revisit

  Pulse  ·:░▒░··  (12 commits / 7d)
  Breath [████████████████░░░░] 78% creation

  One decision awaits revisitation: "Use zero dependencies"
  (30d old). 12 commits this week. A steady rhythm.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## Install

```
pip install -e koan-thread/
```

## Dependencies

None. Standard library only.
