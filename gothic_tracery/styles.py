"""
Window style generation — builds a recursive WindowSpec tree from
high-level parameters.
"""

import math
import sys
from typing import List, Tuple, Optional
from .geometry import Point, Arc, circle_intersection, pointed_arch, generate_pane_cusps
from .debug import DebugRecorder
from .types import WindowGeometry, ComposedWindow, WindowPane
from .shapes import ArchShape, PointedArch
from .rosettes import (RosetteGenerator, RosetteLayout,
                        MultiFoilRosette, CentralRosetteLayout,
                        ConvexTriangleRosette, ConvexTriangleLayout)

# Pool of reasonable n_subwindows values for random selection.
# The validator accepts any even number; this caps the random draw.
_RANDOM_SUBWINDOW_CHOICES = [1, 2, 3, 4, 6, 8]


def _validate_subwindows(n):
    """Valid per user spec: 1 (single pane), 3, or any even number."""
    return n == 1 or n == 3 or (n % 2 == 0 and n > 0)


def resolve_window_params(
    rosette_type=None, n_foils=None, n_subwindows=None,
    no_rosette=False,
    width=4.0, height=6.0, excess=1.0,
    foil_type='round', pointedness=1.15, orientation='standing',
    n_cusps=3,
    randomize_missing=False, rng=None,
):
    """Normalize and/or randomize window parameters.

    When *randomize_missing* is True, unspecified parameters
    (rosette_type, n_foils, n_subwindows) are filled with random
    choices.  Otherwise explicit defaults are used.

    Returns a dict suitable for ``**build_window()``, plus the extra
    key ``user_subwindows`` (the user-facing count, where 1 = single
    pane).  Raises ValueError on invalid combinations.

    *rng* may be a ``random.Random`` instance; defaults to the module.
    """
    if rng is None:
        import random as rng

    # ── Detect whether the caller explicitly requested rosette features ──
    rosette_explicit = not no_rosette and (
        rosette_type is not None or n_foils is not None
    )

    # ── n_subwindows ─────────────────────────────────────────────────
    if n_subwindows is None:
        if randomize_missing:
            if rosette_explicit:
                choices = [v for v in _RANDOM_SUBWINDOW_CHOICES if v != 1]
            else:
                choices = _RANDOM_SUBWINDOW_CHOICES
            n_subwindows = rng.choice(choices)
        else:
            n_subwindows = 2  # default
    elif not _validate_subwindows(n_subwindows):
        raise ValueError(
            f"n_subwindows={n_subwindows} is not valid. "
            f"Use 1 (single pane), 3, or any even number."
        )

    user_subwindows = n_subwindows
    if n_subwindows == 1:
        n_subwindows = 0

    # ── Single-pane windows never have rosettes ──────────────────────
    if n_subwindows == 0:
        if rosette_explicit:
            print("Warning: single-pane windows cannot host rosettes; "
                  "rosette suppressed.", file=sys.stderr)
        return _build_result('circle', 0, 0, user_subwindows,
                             width, height, excess,
                             foil_type, pointedness, orientation, n_cusps)

    if no_rosette:
        return _build_result('circle', 0, n_subwindows, user_subwindows,
                             width, height, excess,
                             foil_type, pointedness, orientation, n_cusps)

    # ── rosette_type ─────────────────────────────────────────────────
    if rosette_type is None:
        if randomize_missing:
            r_choices = ['circle', 'triangle']
            if n_foils is not None and n_foils != 3:
                r_choices = ['circle']
            rosette_type = rng.choice(r_choices)
        else:
            rosette_type = 'circle'

    # ── Warn about pointless params for triangle rosettes ────────────
    if rosette_type == 'triangle':
        if n_foils is not None and n_foils != 3:
            print(f"Warning: triangle rosette uses 3 foils; "
                  f"ignoring n_foils={n_foils}.", file=sys.stderr)
        if foil_type != 'round':
            print(f"Warning: triangle rosettes only support round foils; "
                  f"ignoring foil_type='{foil_type}'.", file=sys.stderr)
        if orientation != 'standing':
            print(f"Warning: triangle rosettes use standing orientation; "
                  f"ignoring orientation='{orientation}'.", file=sys.stderr)
        n_foils = 3
        return _build_result(rosette_type, n_foils, n_subwindows, user_subwindows,
                             width, height, excess,
                             'round', pointedness, 'standing', n_cusps)

    # ── Circle rosette: n_foils ──────────────────────────────────────
    if n_foils is None:
        if randomize_missing:
            n_foils = rng.choice([3, 4, 6, 8])
        else:
            n_foils = 3
    elif n_foils not in (3, 4, 6, 8):
        print(f"Warning: n_foils={n_foils} not supported for circle "
              f"rosette; using 3.", file=sys.stderr)
        n_foils = 3

    return _build_result(rosette_type, n_foils, n_subwindows, user_subwindows,
                         width, height, excess,
                         foil_type, pointedness, orientation, n_cusps)


def _build_result(rosette_type, n_foils, n_subwindows, user_subwindows,
                  width, height, excess,
                  foil_type, pointedness, orientation, n_cusps):
    return {
        'rosette_type': rosette_type,
        'n_foils': n_foils,
        'n_subwindows': n_subwindows,
        'user_subwindows': user_subwindows,
        'width': width,
        'height': height,
        'excess': excess,
        'foil_type': foil_type,
        'pointedness': pointedness,
        'orientation': orientation,
        'n_cusps': n_cusps,
    }


def build_window(width=4.0, height=6.0, excess=1.0,
                 n_subwindows=2, n_foils=3, foil_type='round',
                 pointedness=1.15, orientation='standing',
                 arch_shape=None, sub_arch_shape=None,
                 rosette_generator=None, rosette_layout=None,
                 n_cusps=3,
                 rosette_type='circle',
                 debug=False):
    """
    Build a Gothic window as a recursive composition tree.

    Coordinate system: y=0 at arch base (top of vertical segments).
    Arch goes upward (negative y). Vertical segments go downward (positive y).

    n_subwindows: number of sub-windows (lancets). 0 produces a single
        WindowPane with cusps (thesis first subtype).
    n_cusps: number of cusps per WindowPane leaf (0 = none).
    """
    debug_recorder = DebugRecorder(active=debug)

    if arch_shape is None:
        arch_shape = PointedArch()
    if sub_arch_shape is None:
        sub_arch_shape = arch_shape

    hw = width / 2
    pL = Point(-hw, 0)
    pR = Point(hw, 0)
    outer_arch = arch_shape.compute(pL, pR, excess,
                                     debug=debug_recorder, debug_group='outer_arch')

    # ── Build child panes or windows ──────────────────────────────────────
    if n_subwindows == 0:
        # Single leaf pane — no cusps, just left/right triangle boundary arcs
        span = width
        q1, q2 = circle_intersection(pL, span, pR, span)
        tip_tri = q1 if q1.y < q2.y else q2
        pane_arch = [Arc(pL, pR, tip_tri, long_way=False),
                     Arc(tip_tri, pL, pR, long_way=False)]
        if debug_recorder.active:
            # Lower construction arc (pL→pR centered at tip_tri) for future cusp alignment
            debug_recorder.circle(tip_tri, span, 'pane_arch_lower')
            debug_recorder.line(pL, pR, 'pane_arch_lower')
            debug_recorder.arc(pL, pR, tip_tri, 'pane_arch_lower')
            debug_recorder.point('tip_tri', tip_tri, 'pane_arch_lower')
        pane = WindowPane(
            x_left=-hw, x_right=hw,
            arch=pane_arch,
            cutouts=generate_pane_cusps(pane_arch, -hw, hw, n_cusps,
                                         debug=debug_recorder,
                                         debug_group='cusps'),
            sill_y=height,
        )
        children = [pane]
    else:
        # Multiple sub-windows, each a leaf pane (sub_offset = 0 for core)
        sw_width = width / n_subwindows
        children = []
        for i in range(n_subwindows):
            x_left = -hw + i * sw_width
            x_right = x_left + sw_width
            span = sw_width
            q1, q2 = circle_intersection(Point(x_left, 0), span, Point(x_right, 0), span)
            tip_tri = q1 if q1.y < q2.y else q2
            sw_arch = [Arc(Point(x_left, 0), Point(x_right, 0), tip_tri, long_way=False),
                       Arc(tip_tri, Point(x_left, 0), Point(x_right, 0), long_way=False)]
            if debug_recorder.active:
                grp = f'sub_arch_{i}'
                debug_recorder.circle(tip_tri, span, grp)
                debug_recorder.line(Point(x_left, 0), Point(x_right, 0), grp)
                debug_recorder.arc(Point(x_left, 0), Point(x_right, 0), tip_tri, grp)
                debug_recorder.point('tip_tri', tip_tri, grp)
            children.append(WindowPane(
                x_left=x_left, x_right=x_right,
                arch=sw_arch,
                cutouts=generate_pane_cusps(sw_arch, x_left, x_right, n_cusps,
                                             debug=debug_recorder,
                                             debug_group=f'cusps_{i}'),
                sill_y=height,
            ))

    # ── Rosette generation ──────────────────────────────────────────────────
    rosette_instances: List[RosetteInstance] = []
    rosette_arcs: List[Arc] = []
    center = Point(0, -width * 0.3)
    r_circle = 0.01

    _rg = rosette_generator
    _rl = rosette_layout
    if _rg is None and _rl is None:
        if n_foils > 0 and n_subwindows > 0:
            if rosette_type == 'triangle' and n_subwindows >= 2:
                _rg = ConvexTriangleRosette(3, foil_type, pointedness, orientation)
                _rl = ConvexTriangleLayout()
            else:
                _rg = MultiFoilRosette(n_foils, foil_type, pointedness, orientation)
                _rl = CentralRosetteLayout()

    if _rg is not None and _rl is not None:
        rosette_instances = _rl.place(outer_arch, children, _rg, {},
                                       debug=debug_recorder)
        rosette_arcs = [arc for inst in rosette_instances for arc in inst.arcs]
        if rosette_instances:
            center = rosette_instances[0].center
            r_circle = rosette_instances[0].radius

    # ── Lower central pane for 3+ sub-windows ───────────────────────────
    if n_subwindows >= 3 and n_subwindows % 2 == 1 and rosette_instances:
        mid = n_subwindows // 2
        cp = children[mid]
        ri = rosette_instances[0]
        span = cp.x_right - cp.x_left
        half = span / 2.0

        if ri.boundary_arcs:
            # Triangle rosette: translate equilateral arch base points down
            # so the tip lands on the bottom boundary arc's lowest point.
            bottom_arc = ri.boundary_arcs[0]  # Arc(pt_left, mt, pt_right)
            target_tip_y = bottom_arc.center.y + bottom_arc.radius()
        else:
            # Circle rosette: translate equilateral arch base points down
            # so the tip lands on the rosette circle bottom.
            target_tip_y = ri.center.y + ri.radius

        if target_tip_y > -0.01:
            target_tip_y = -0.01

        # Translate equilateral arch base points so tip meets target
        equil_tip_y = -math.sqrt(3.0) * half
        dy = target_tip_y - equil_tip_y
        if dy < 0:
            dy = 0.0
        pL = Point(cp.x_left, dy)
        pR = Point(cp.x_right, dy)
        new_tip = Point(0.0, dy + equil_tip_y)
        new_arch = [
            Arc(pL, pR, new_tip, long_way=False),
            Arc(new_tip, pL, pR, long_way=False),
        ]

        new_cutouts = generate_pane_cusps(new_arch, cp.x_left, cp.x_right, n_cusps,
                                           debug=debug_recorder,
                                           debug_group=f'cusps_{mid}')
        children[mid] = WindowPane(
            x_left=cp.x_left, x_right=cp.x_right,
            arch=new_arch,
            cutouts=new_cutouts,
            sill_y=cp.sill_y,
        )

    root = ComposedWindow(
        x_left=-hw, x_right=hw,
        outer_arch=outer_arch,
        children=children,
        rosette_instances=rosette_instances,
    )

    return WindowGeometry(
        width=width,
        height=height,
        root=root,
        outer_arch=outer_arch,
        circle_center=center,
        circle_radius=r_circle,
        rosette=rosette_arcs,
        rosette_instances=rosette_instances,
        debug_info=debug_recorder.to_debug_info(),
    )



