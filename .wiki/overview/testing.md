---
title: "Testing"
type: "overview"
status: "active"
language: "default"
source_paths:
  - "tests/test_smoke.py"
  - ".github/workflows/python-package.yml"
updated_at: "2026-07-10"
---

# Testing

Smoke tests in `tests/test_smoke.py`. Run via pytest in CI (`.github/workflows/python-package.yml`), also runnable directly with `ruff` lint.

## Test coverage

| Test | What it checks |
|------|----------------|
| `test_cli_generates_svg` | Full CLI pipeline with seed 42; verifies SVGs exist, are non-empty, contain `<svg>` and close with `</svg>` |
| `test_build_window_returns_window_geometry` | `build_window()` returns a `WindowGeometry` with correct default dimensions |
| `test_build_window_n_subwindows` | Builds windows with n=2, 3, 4 and verifies root span |
| `test_2_3_smooth_validation` | `_is_2_3_smooth()` accepts 1, 2, 3, 4, 6, 8, 9, 12, 16, 18, 24; rejects 0, 5, 7, 10, 14, 15 |
| `test_recursive_n4_structure` | n=4 produces 2 intermediate `ComposedWindow`s, each with 2 leaf `WindowPane`s (depth 2) |
| `test_recursive_n8_structure` | n=8 produces depth-3 tree |
| `test_recursive_n6_structure` | n=6 with group_factor=3 groups at root, then 2 leaf panes each |

## Related pages

- [[two-layer-architecture]] — the architecture the tests validate
