"""Smoke test: generates configs and verifies output SVGs exist and have content."""

import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from gothic_tracery.cli import main as cli_main
from gothic_tracery.styles import build_window, _is_2_3_smooth, resolve_window_params
from gothic_tracery.renderers import SVGRenderer
from gothic_tracery.types import WindowGeometry, ComposedWindow, WindowPane


def _depth(node):
    if isinstance(node, WindowPane):
        return 0
    max_d = 0
    for c in node.children:
        max_d = max(max_d, _depth(c))
    return 1 + max_d


def test_cli_generates_svg():
    """Run the full CLI pipeline with a seed and check generated SVGs."""
    orig_dir = os.getcwd()
    with tempfile.TemporaryDirectory() as tmpdir:
        os.chdir(tmpdir)
        try:
            cli_main(argv=['--seed', '42'])
            svgs = [f for f in os.listdir('.') if f.endswith('.svg')]
            assert len(svgs) >= 1, "No SVGs generated"
            for name in svgs:
                size = os.path.getsize(name)
                assert size > 0, f"Empty file: {name} ({size} bytes)"
                with open(name) as f:
                    content = f.read()
                    assert '<svg' in content, f"{name}: not an SVG"
                    assert content.strip().endswith('</svg>'), f"{name}: malformed SVG"
            print(f"{len(svgs)} SVGs generated and validated in {tmpdir}")
        finally:
            os.chdir(orig_dir)


def test_build_window_returns_window_geometry():
    """build_window() returns a WindowGeometry instance."""
    win = build_window()
    assert isinstance(win, WindowGeometry)
    assert win.width == 4.0
    assert win.height == 6.0


def test_build_window_n_subwindows():
    """build_window() supports N sub-windows (2-3-smooth)."""
    for n in [2, 3, 4]:
        win = build_window(n_subwindows=n)
        hw = win.width / 2
        # Root has children with correct span
        root = win.root
        assert abs(root.x_left + hw) < 1e-10
        assert abs(root.x_right - hw) < 1e-10


def test_2_3_smooth_validation():
    """2-3-smooth numbers pass; others raise ValueError."""
    assert _is_2_3_smooth(1)
    assert _is_2_3_smooth(2)
    assert _is_2_3_smooth(3)
    assert _is_2_3_smooth(4)
    assert _is_2_3_smooth(6)
    assert _is_2_3_smooth(8)
    assert _is_2_3_smooth(9)
    assert _is_2_3_smooth(12)
    assert _is_2_3_smooth(16)
    assert _is_2_3_smooth(18)
    assert _is_2_3_smooth(24)
    assert not _is_2_3_smooth(0)
    assert not _is_2_3_smooth(5)
    assert not _is_2_3_smooth(7)
    assert not _is_2_3_smooth(10)
    assert not _is_2_3_smooth(14)
    assert not _is_2_3_smooth(15)


def test_recursive_n4_structure():
    """n=4 produces 2 intermediate ComposedWindows, each with 2 leaf panes."""
    win = build_window(n_subwindows=4)
    root = win.root
    assert isinstance(root, ComposedWindow)
    assert len(root.children) == 2
    assert isinstance(root.children[0], ComposedWindow)
    assert len(root.children[0].children) == 2
    assert isinstance(root.children[0].children[0], WindowPane)
    assert isinstance(root.children[0].children[1], WindowPane)


def test_recursive_n8_structure():
    """n=8 produces depth-3 tree."""
    win = build_window(n_subwindows=8)
    assert _depth(win.root) == 3


def test_recursive_n6_structure():
    """n=6 groups at root level (factor=3), then 2 leaf panes each."""
    win = build_window(n_subwindows=6, group_factor=3)
    root = win.root
    assert len(root.children) == 3
    for child in root.children:
        assert isinstance(child, ComposedWindow)
        assert len(child.children) == 2


if __name__ == '__main__':
    test_cli_generates_all_svgs()
    test_build_window_returns_window_geometry()
    test_build_window_n_subwindows()
    test_2_3_smooth_validation()
    test_recursive_n4_structure()
    test_recursive_n8_structure()
    test_recursive_n6_structure()
    print("All smoke tests passed.")
