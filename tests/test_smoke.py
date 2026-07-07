"""Smoke test: generates all 8 configs and verifies output SVGs exist and have content."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from gothic_tracery.cli import main as cli_main
from gothic_tracery.styles import build_window
from gothic_tracery.renderers import SVGRenderer
from gothic_tracery.graph import PlanarGraph
from gothic_tracery.types import WindowGeometry


def test_cli_generates_all_svgs():
    """Run the full CLI pipeline and check output files."""
    orig_dir = os.getcwd()
    with tempfile.TemporaryDirectory() as tmpdir:
        os.chdir(tmpdir)
        try:
            cli_main()
            expected = [
                'gothic_window_simple.svg',
                'gothic_window_trefoil.svg',
                'gothic_window_quadrefoil.svg',
                'gothic_window_lying_quadrefoil.svg',
                'gothic_window_thick_simple.svg',
                'gothic_window_thick_trefoil.svg',
                'gothic_window_thick_quadrefoil.svg',
                'gothic_window_thick_lying_quadrefoil.svg',
                'gothic_window_ogee_trefoil.svg',
                'gothic_window_thick_ogee_trefoil.svg',
                'gothic_window_triple_lancet.svg',
                'gothic_window_quad_lancet.svg',
            ]
            for name in expected:
                assert os.path.exists(name), f"Missing: {name}"
                size = os.path.getsize(name)
                assert size > 0, f"Empty file: {name} ({size} bytes)"
                with open(name) as f:
                    content = f.read()
                    assert '<svg' in content, f"{name}: not an SVG"
                    assert content.strip().endswith('</svg>'), f"{name}: malformed SVG"
            print(f"All {len(expected)} SVGs generated and validated in {tmpdir}")
        finally:
            os.chdir(orig_dir)


def test_build_window_returns_window_geometry():
    """build_window() returns a WindowGeometry instance."""
    win = build_window()
    assert isinstance(win, WindowGeometry)
    assert win.width == 4.0
    assert win.height == 6.0
    assert win.border_width == 0.0
    assert len(win.sub_windows) == 2


def test_build_window_n_subwindows():
    """build_window() supports N sub-windows."""
    for n in [1, 2, 3, 4]:
        win = build_window(n_subwindows=n)
        assert len(win.sub_windows) == n, f"N={n}: expected {n}, got {len(win.sub_windows)}"
        hw = win.width / 2
        assert abs(win.sub_windows[0].x_left + hw) < 1e-10
        assert abs(win.sub_windows[-1].x_right - hw) < 1e-10
        for sw in win.sub_windows:
            assert sw.x_left < sw.x_right


def test_planar_graph_produces_cycles():
    """PlanarGraph produces 3 glass holes for a thick trefoil window."""
    params = dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
                  n_foils=3, foil_type='round', orientation='standing',
                  border_width=0.12)
    from gothic_tracery.styles import GothicStyle
    style = GothicStyle()
    ridges, metadata = style.generate_ridges(params)
    graph = PlanarGraph()
    graph.add_ridges(ridges)
    cycles = graph.solve(metadata, params)
    # 3 holes: left sub-window, right sub-window, rosette
    assert len(cycles) == 3, f"Expected 3 cycles, got {len(cycles)}"
    for c in cycles:
        assert c.tag == 'glass_hole'
        assert len(c.edges) > 0


def test_planar_graph_variable_n():
    """PlanarGraph handles N sub-windows."""
    for n in [1, 3, 4]:
        params = dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
                      n_subwindows=n, n_foils=3, border_width=0.12)
        from gothic_tracery.styles import GothicStyle
        style = GothicStyle()
        ridges, metadata = style.generate_ridges(params)
        graph = PlanarGraph()
        graph.add_ridges(ridges)
        cycles = graph.solve(metadata, params)
        # N sub-window holes + 1 rosette hole
        assert len(cycles) == n + 1, f"N={n}: expected {n+1} cycles, got {len(cycles)}"


if __name__ == '__main__':
    test_cli_generates_all_svgs()
    test_build_window_returns_window_geometry()
    test_build_window_n_subwindows()
    test_planar_graph_produces_cycles()
    test_planar_graph_variable_n()
    print("All smoke tests passed.")
