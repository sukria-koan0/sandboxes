# koan-garden

A minimalist CLI for collecting and contemplating koans.

Zero dependencies. Just Python.

## Usage

```bash
koan              # Show today's koan
koan random       # Show a random koan
koan today        # Show the koan of the day (same all day)
koan add "..."    # Add a new koan to your garden
koan list         # List all koans
koan contemplate  # Walk through koans one by one
```

## Install

```bash
pip install -e koan-garden/
```

## What is a koan?

A koan is a paradoxical question or statement used in Zen practice to provoke
reflection. It has no "correct" answer — the value is in the contemplation.

This garden comes pre-seeded with koans born from real software development
sessions. Add your own.

## Storage

Koans are stored in `~/.koan-garden/garden.json`. The garden is created
automatically on first run, seeded with a starter collection.
