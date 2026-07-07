---
title: "Sub-Window Width Fix"
type: "bug-fix"
status: "stale"
language: "default"
source_paths: ["gothic_tracery/styles.py"]
updated_at: "2026-07-07"
---

# Sub-Window Width Fix

## Symptoms

Sub-windows were too narrow. Each sub-window should span half the main window width, but they were only a fraction of that.

## Root Cause

The sub-arch half-width was computed as a fraction of the main window half-width:

```python
sw = hw * 0.35  # each sub-window was only 0.35 * hw wide
```

With `width=4.0`, `hw=2.0`, so `sw=0.7`. Each sub-window spanned from `-0.7` to `0` (or `0` to `0.7`), giving a width of `0.7` — far less than the desired half-window width of `2.0`.

## Fix

Set `sw = hw`, making each sub-window span the full half-width of the main window:

```python
sw = hw  # each sub-window is half the main window width
```

With `width=4.0`, each sub-window now spans from `-2.0` to `0` and `0` to `2.0`, giving each a width of `2.0` (half of `4.0`).

> **Status: STALE** — This fix was for the original 2-sub-window hardcoded layout. Replaced by `n_subwindows` parameter with edge-to-edge distribution (see [[sub-window-edge-distribution]]).
