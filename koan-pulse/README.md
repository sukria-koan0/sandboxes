# koan-pulse

A poetic heartbeat visualizer for git repositories.

Point it at any git repo and see its vital signs: commit rhythm, breath
(add/delete balance), circadian patterns, and a narrative observation.

## Usage

```bash
cd /path/to/any/git/repo
pulse
```

Or point it at a specific repo:

```bash
pulse /path/to/repo
pulse -n 1000        # limit to last 1000 commits
pulse -w 80          # set heartbeat width
```

## What it shows

- **Vital signs** — commits, lifespan, authors, rhythm, longest silence
- **Heartbeat** — daily activity rendered as ASCII intensity
- **Breath** — the balance between creation (+) and destruction (-)
- **Circadian rhythm** — 24h commit distribution
- **Observation** — a poetic reading of the repo's patterns

## Example output

```
  ╔══════════════════════════════════╗
  ║         k ō a n · p u l s e      ║
  ╚══════════════════════════════════╝

  ── vital signs ──

  commits     867
  lifespan    27 days
  rhythm      32.1 commits/day
  longest     1d silence
  flow        +157686 / -23625

  ── heartbeat ──

   ▒.·..░█:.·:. ..  ··    .
  2026-01-31         2026-02-28

  ── observation ──

  A frantic pulse. This code is being chased by something.
```

## Install

```bash
pip install -e koan-pulse/
```

## Zero dependencies

Standard library only. Python 3.10+.
