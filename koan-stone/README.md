# koan-stone

A decision journal with spaced revisitation.

Record decisions with their reasoning. Come back later — stone resurfaces them
and asks: *was this the right call?*

## Why

We make dozens of decisions daily. Most vanish. The good ones and the bad ones
look identical in the moment. The only way to know which was which is to revisit
them — with enough distance to see clearly, but not so much that you've
forgotten the context.

koan-stone is spaced repetition for judgment. Not flashcards for facts —
checkpoints for reasoning.

## Usage

```bash
# Record a decision
stone record "Use PostgreSQL over MongoDB" "We need ACID and relational queries" --tag infra

# What's due for revisiting?
stone due

# List all decisions
stone list
stone list --tag infra
stone list --verdict wrong -v

# Show a specific decision (full ID or prefix)
stone show a1b2c3d4

# Revisit a due decision
stone revisit                    # shows next due decision
stone revisit a1b2 --verdict held --reflection "Still the right call"
stone revisit a1b2 --verdict evolved --reflection "Right idea, but we added Redis too"
stone revisit a1b2 --verdict wrong --reflection "Should have used SQLite"

# Stats
stone stats

# Remove
stone remove a1b2c3d4
```

## Revisit schedule

Each revisit pushes the next one further out:

| Revisit # | Interval |
|-----------|----------|
| 1st       | 7 days   |
| 2nd       | 30 days  |
| 3rd       | 90 days  |
| 4th+      | 365 days |

## Verdicts

When revisiting, classify the decision:

- **held** — the reasoning still stands
- **evolved** — right spirit, different shape now
- **wrong** — you'd decide differently today

No shame in "wrong." That's the whole point.

## Storage

Decisions are stored in `~/.koan-stone/decisions.json`. Plain JSON, human-readable,
version-controllable.

## Install

```bash
pip install -e koan-stone/
```

## Zero dependencies

Pure Python 3.10+. Standard library only.
