"""
Window style generation — builds a recursive WindowSpec tree from
high-level parameters.
"""

import math
import dataclasses
import sys
from typing import List, Tuple, Optional, Dict, Any
from .geometry import Point, Arc, circle_intersection, generate_pane_cusps
from .debug import DebugRecorder
from .types import WindowGeometry, ComposedWindow, WindowPane, RosetteInstance
from .shapes import ArchShape, PointedArch
from .rosettes import (RosetteGenerator, RosetteLayout,
                        MultiFoilRosette, CentralRosetteLayout,
                        ConvexTriangleRosette, ConvexTriangleLayout)

# 2-3-smooth numbers up to a reasonable maximum for random selection.
_RANDOM_SUBWINDOW_CHOICES = [2, 3, 4, 6, 8, 9, 12, 16, 18, 24]


def _is_2_3_smooth(n: int) -> bool:
    """Return True if n is a 2-3-smooth number (n = 2^a * 3^b)."""
    if n < 1:
        return False
    while n % 2 == 0:
        n //= 2
    while n % 3 == 0:
        n //= 3
    return n == 1


def _validate_subwindows(n):
    """Accept only 2-3-smooth numbers (1 included for single-pane flag)."""
    if n == 1:
        return True
    return _is_2_3_smooth(n) and n >= 2


# ── Rosette config helpers ────────────────────────────────────────────────

def _make_rosette_tools(cfg: Optional[Dict[str, Any]]):
    """Create (RosetteGenerator, RosetteLayout) from a config dict, or
    (None, None) if cfg is None or n_foils <= 0."""
    if cfg is None:
        return None, None
    rtype = cfg.get('type', 'circle')
    n_foils = cfg.get('n_foils', 3)
    if n_foils <= 0:
        return None, None
    orientation = cfg.get('orientation', 'standing')
    foil_radius_ratio = cfg.get('foil_radius_ratio', 0.5)

    if rtype == 'triangle':
        return (ConvexTriangleRosette(n_foils, foil_radius_ratio=foil_radius_ratio,
                                       orientation=orientation),
                ConvexTriangleLayout())
    return (MultiFoilRosette(n_foils, foil_radius_ratio=foil_radius_ratio,
                              orientation=orientation),
            CentralRosetteLayout())


def _ros_cfg_defaults(cfg: Optional[Dict]) -> Optional[Dict]:
    """Return a rosette config dict with all keys filled."""
    if cfg is None:
        return None
    return {
        'type': cfg.get('type', 'circle'),
        'n_foils': cfg.get('n_foils', 3),
        'foil_radius_ratio': cfg.get('foil_radius_ratio', 0.5),
        'orientation': cfg.get('orientation', 'standing'),
    }


def _random_rosette_cfg(rng, foil_radius_ratio=0.5, orientation='standing'):
    """Generate a random rosette config dict for a single level."""
    rtype = rng.choice(['circle', 'triangle'])
    if rtype == 'triangle':
        return {
            'type': 'triangle', 'n_foils': 3,
            'foil_radius_ratio': foil_radius_ratio,
            'orientation': 'standing',
        }
    n_foils = rng.choice([3, 4, 6, 8])
    return {
        'type': 'circle', 'n_foils': n_foils,
        'foil_radius_ratio': foil_radius_ratio,
        'orientation': orientation,
    }


# ── Leaf pane building ──────────────────────────────────────────────────

def _build_leaf_panes(n: int, x_left: float, x_right: float,
                      height: float, n_cusps: int,
                      debug_recorder,
                      cusp_radius_ratio: float = 0.5) -> List[WindowPane]:
    """Create n equilateral-arch leaf panes spanning [x_left, x_right]."""
    sw_width = (x_right - x_left) / n
    panes = []
    for i in range(n):
        xx_left = x_left + i * sw_width
        xx_right = xx_left + sw_width
        span = sw_width
        q1, q2 = circle_intersection(Point(xx_left, 0), span,
                                      Point(xx_right, 0), span)
        tip_tri = q1 if q1.y < q2.y else q2
        sw_arch = [Arc(Point(xx_left, 0), Point(xx_right, 0), tip_tri, long_way=False),
                   Arc(tip_tri, Point(xx_left, 0), Point(xx_right, 0), long_way=False)]
        if debug_recorder.active:
            grp = f'leaf_{i}'
            debug_recorder.circle(tip_tri, span, grp)
            debug_recorder.line(Point(xx_left, 0), Point(xx_right, 0), grp)
            debug_recorder.point('tip_tri', tip_tri, grp)
        _cutouts, _cgeom = generate_pane_cusps(sw_arch, xx_left, xx_right, n_cusps,
                                                 cusp_radius_ratio=cusp_radius_ratio,
                                                 debug=debug_recorder,
                                                 debug_group=f'cusps_{i}')
        panes.append(WindowPane(
            x_left=xx_left, x_right=xx_right,
            arch=sw_arch,
            cutouts=_cutouts,
            sill_y=height,
            cusp_geometry=_cgeom,
        ))
    return panes


# ── Coordinate translation helpers ──────────────────────────────────────

def _translate_point(p: Point, dy: float) -> Point:
    return Point(p.x, p.y + dy)


def _translate_arc(a: Arc, dy: float) -> Arc:
    return Arc(_translate_point(a.start, dy),
               _translate_point(a.center, dy),
               _translate_point(a.end, dy), a.long_way)


def _translate_ri(ri: RosetteInstance, dy: float) -> RosetteInstance:
    return RosetteInstance(
        center=_translate_point(ri.center, dy), radius=ri.radius,
        arcs=[_translate_arc(a, dy) for a in ri.arcs], tag=ri.tag,
        boundary_arcs=[_translate_arc(a, dy) for a in ri.boundary_arcs],
        cutout_path=[_translate_arc(a, dy) for a in ri.cutout_path],
        cutout_radius=ri.cutout_radius,
        foil_radius_ratio=ri.foil_radius_ratio,
    )


def _translate_node(node, dy):
    """Recursively translate all geometry in a subtree by dy."""
    if isinstance(node, WindowPane):
        return WindowPane(
            x_left=node.x_left, x_right=node.x_right,
            arch=[_translate_arc(a, dy) for a in node.arch],
            cutouts=[[_translate_arc(a, dy) for a in cusp] for cusp in node.cutouts],
            sill_y=node.sill_y,
        )
    return ComposedWindow(
        x_left=node.x_left, x_right=node.x_right,
        outer_arch=[_translate_arc(a, dy) for a in node.outer_arch],
        children=[_translate_node(c, dy) for c in node.children],
        rosette_instances=[_translate_ri(ri, dy) for ri in node.rosette_instances],
        sill_y=node.sill_y,
    )


def _lower_central_pane(children: List, ri: RosetteInstance,
                        n_cusps: int, debug_recorder,
                        arch_shape: ArchShape, excess: float,
                        cusp_radius_ratio: float = 0.5):
    """Lower the middle child's arch to meet the rosette bottom.

    Works for both WindowPane and ComposedWindow children.
    """
    n = len(children)
    if n < 3 or n % 2 != 1:
        return
    mid = n // 2
    cp = children[mid]
    span = cp.x_right - cp.x_left
    half = span / 2.0

    if ri.boundary_arcs:
        bottom_arc = ri.boundary_arcs[0]
        target_tip_y = bottom_arc.center.y + bottom_arc.radius()
    else:
        target_tip_y = ri.center.y + ri.radius

    if target_tip_y > -0.01:
        target_tip_y = -0.01

    equil_tip_y = -math.sqrt(3.0) * half
    dy = target_tip_y - equil_tip_y
    if dy < 0:
        dy = 0.0

    if isinstance(cp, WindowPane):
        pL = Point(cp.x_left, dy)
        pR = Point(cp.x_right, dy)
        cx = (cp.x_left + cp.x_right) / 2.0
        new_tip = Point(cx, dy + equil_tip_y)
        new_arch = [
            Arc(pL, pR, new_tip, long_way=False),
            Arc(new_tip, pL, pR, long_way=False),
        ]
        new_cutouts, new_cgeom = generate_pane_cusps(new_arch, cp.x_left, cp.x_right,
                                                       n_cusps,
                                                       cusp_radius_ratio=cusp_radius_ratio,
                                                       debug=debug_recorder,
                                                       debug_group=f'cusps_{mid}')
        children[mid] = WindowPane(
            x_left=cp.x_left, x_right=cp.x_right,
            arch=new_arch,
            cutouts=new_cutouts,
            sill_y=cp.sill_y,
            cusp_geometry=new_cgeom,
        )
    else:
        pL = Point(cp.x_left, dy)
        pR = Point(cp.x_right, dy)
        new_outer = arch_shape.compute(pL, pR, excess,
                                        debug=debug_recorder,
                                        debug_group=f'lowered_arch_l{mid}')
        # Translate entire internal subtree by dy, then override outer_arch
        # with the freshly-computed one (already at y=dy)
        lowered = _translate_node(cp, dy)
        children[mid] = dataclasses.replace(lowered, outer_arch=new_outer)


# ── Recursive tree builder ──────────────────────────────────────────────

def _choose_group_factor(n: int, group_factor: Optional[int]) -> int:
    """Choose a grouping factor k ∈ {2, 3} for splitting n panes."""
    if group_factor is not None:
        return group_factor
    if n % 2 == 0 and n % 3 == 0:
        import random
        return random.choice([2, 3])
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    raise ValueError(f"n={n} is not 2-3-smooth; cannot group.")


def _build_composed_window(
    n: int,
    x_left: float, x_right: float,
    arch_shape: ArchShape, excess: float,
    height: float, n_cusps: int,
    rosette_cfg: Optional[Dict],    # config for THIS level
    sub_rosette_cfg: Optional[Dict],  # config for sub-levels
    group_factor: Optional[int],
    debug_recorder,
    level: int = 0,
    rng=None,
    cusp_radius_ratio: float = 0.5,
) -> ComposedWindow:
    """Recursively build a ComposedWindow (or subtree) containing n leaf panes.

    * n ≤ 3    → build n leaf WindowPanes directly.
    * n > 3    → split into k groups of n/k each, recurse.
    """
    outer_arch = arch_shape.compute(
        Point(x_left, 0), Point(x_right, 0), excess,
        debug=debug_recorder,
        debug_group=f'outer_arch_l{level}' if level > 0 else 'outer_arch',
    )

    if n <= 3:
        children: List = _build_leaf_panes(n, x_left, x_right,
                                             height, n_cusps, debug_recorder,
                                             cusp_radius_ratio=cusp_radius_ratio)
    else:
        k = _choose_group_factor(n, group_factor)
        group_size = n // k
        sw_width = (x_right - x_left) / k
        children = []
        if rng is not None:
            base_ratio = (rosette_cfg.get('foil_radius_ratio', 0.5)
                          if rosette_cfg else 0.5)
            base_orient = (rosette_cfg.get('orientation', 'standing')
                           if rosette_cfg else 'standing')
            child_ros_cfg = _random_rosette_cfg(rng, base_ratio, base_orient)
        else:
            child_ros_cfg = sub_rosette_cfg if sub_rosette_cfg is not None else rosette_cfg
        for i in range(k):
            cx_left = x_left + i * sw_width
            cx_right = cx_left + sw_width
            child = _build_composed_window(
                group_size, cx_left, cx_right,
                arch_shape, excess, height, n_cusps,
                child_ros_cfg, sub_rosette_cfg,
                group_factor, debug_recorder, level + 1,
                rng=rng,
                cusp_radius_ratio=cusp_radius_ratio,
            )
            children.append(child)

    # ── Rosette placement for this level ─────────────────────────────
    rosette_instances: List[RosetteInstance] = []
    _rg, _rl = _make_rosette_tools(rosette_cfg)
    if _rg is not None and _rl is not None and len(children) >= 2:
        rosette_instances = _rl.place(outer_arch, children, _rg, {},
                                       debug=debug_recorder)

    # ── Central pane lowering for 3+ odd children ────────────────────
    if len(children) >= 3 and len(children) % 2 == 1 and rosette_instances:
        _lower_central_pane(children, rosette_instances[0],
                            n_cusps, debug_recorder,
                            arch_shape, excess,
                            cusp_radius_ratio=cusp_radius_ratio)

    return ComposedWindow(
        x_left=x_left, x_right=x_right,
        outer_arch=outer_arch,
        children=children,
        rosette_instances=rosette_instances,
        sill_y=height,
    )


# ── Public API ──────────────────────────────────────────────────────────

def resolve_window_params(
    rosette_type=None, n_foils=None, n_subwindows=None,
    no_rosette=False,
    width=4.0, height=6.0, excess=1.0,
    foil_type='round', pointedness=1.15, orientation='standing',
    n_cusps=3,
    sub_rosette_type=None, sub_n_foils=None,
    group_factor=None,
    randomize_missing=False, rng=None,
    foil_radius_ratio=0.5,
    cusp_radius_ratio=0.5,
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
            f"Must be a 2-3-smooth number (1, 2, 3, 4, 6, 8, 9, 12, ...)."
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
                             foil_type, pointedness, orientation, n_cusps,
                             sub_rosette_type, sub_n_foils, group_factor,
                             foil_radius_ratio=foil_radius_ratio,
                             cusp_radius_ratio=cusp_radius_ratio)

    if no_rosette:
        return _build_result('circle', 0, n_subwindows, user_subwindows,
                             width, height, excess,
                             foil_type, pointedness, orientation, n_cusps,
                             sub_rosette_type, sub_n_foils, group_factor,
                             foil_radius_ratio=foil_radius_ratio,
                             cusp_radius_ratio=cusp_radius_ratio)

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
                             'round', pointedness, 'standing', n_cusps,
                             sub_rosette_type, sub_n_foils, group_factor,
                             foil_radius_ratio=foil_radius_ratio,
                             cusp_radius_ratio=cusp_radius_ratio)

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
                         foil_type, pointedness, orientation, n_cusps,
                         sub_rosette_type, sub_n_foils, group_factor,
                         foil_radius_ratio=foil_radius_ratio,
                         cusp_radius_ratio=cusp_radius_ratio)


def _build_result(rosette_type, n_foils, n_subwindows, user_subwindows,
                  width, height, excess,
                  foil_type, pointedness, orientation, n_cusps,
                  sub_rosette_type=None, sub_n_foils=None,
                  group_factor=None,
                  foil_radius_ratio=0.5,
                  cusp_radius_ratio=0.5):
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
        'sub_rosette_type': sub_rosette_type,
        'sub_n_foils': sub_n_foils,
        'group_factor': group_factor,
        'foil_radius_ratio': foil_radius_ratio,
        'cusp_radius_ratio': cusp_radius_ratio,
    }


def build_window(width=4.0, height=6.0, excess=1.0,
                 n_subwindows=2, n_foils=3, foil_type='round',
                 pointedness=1.15, orientation='standing',
                 arch_shape=None, sub_arch_shape=None,
                 rosette_generator=None, rosette_layout=None,
                 n_cusps=3,
                 rosette_type='circle',
                 sub_rosette_type=None, sub_n_foils=None,
                 group_factor=None,
                 thickness=0.0,
                 debug=False,
                 rng=None,
                  foil_radius_ratio=0.5,
                  cusp_radius_ratio=0.5):
    """
    Build a Gothic window as a recursive composition tree.

    Coordinate system: y=0 at arch base (top of vertical segments).
    Arch goes upward (negative y). Vertical segments go downward (positive y).

    n_subwindows: number of leaf-window panes (lancets). 0 produces a single
        WindowPane with cusps (thesis first subtype). Must be 2-3-smooth.
    n_cusps: number of cusps per WindowPane leaf (0 = none).
    group_factor: preferred grouping factor (2 or 3); None = auto.
    sub_rosette_type / sub_n_foils: rosette config for sub-levels (None = same as root).
    """
    debug_recorder = DebugRecorder(active=debug)

    if arch_shape is None:
        arch_shape = PointedArch()

    hw = width / 2

    # ── Single pane (n_subwindows == 0) — direct leaf ────────────────
    if n_subwindows == 0:
        pL = Point(-hw, 0)
        pR = Point(hw, 0)
        outer_arch = arch_shape.compute(pL, pR, excess,
                                         debug=debug_recorder, debug_group='outer_arch')
        span = width
        q1, q2 = circle_intersection(pL, span, pR, span)
        tip_tri = q1 if q1.y < q2.y else q2
        pane_arch = [Arc(pL, pR, tip_tri, long_way=False),
                     Arc(tip_tri, pL, pR, long_way=False)]
        if debug_recorder.active:
            debug_recorder.circle(tip_tri, span, 'pane_arch_lower')
            debug_recorder.line(pL, pR, 'pane_arch_lower')
            debug_recorder.point('tip_tri', tip_tri, 'pane_arch_lower')
        _cutouts0, _cgeom0 = generate_pane_cusps(pane_arch, -hw, hw, n_cusps,
                                                   cusp_radius_ratio=cusp_radius_ratio,
                                                   debug=debug_recorder,
                                                   debug_group='cusps')
        pane = WindowPane(
            x_left=-hw, x_right=hw,
            arch=pane_arch,
            cutouts=_cutouts0,
            sill_y=height,
            cusp_geometry=_cgeom0,
        )
        root = ComposedWindow(
            x_left=-hw, x_right=hw,
            outer_arch=outer_arch,
            children=[pane],
            rosette_instances=[],
            sill_y=height,
        )
        return WindowGeometry(
            width=width, height=height,
            root=root,
            outer_arch=outer_arch,
            circle_center=Point(0, -width * 0.3),
            circle_radius=0.01,
            rosette=[],
            rosette_instances=[],
            excess=excess,
            thickness=thickness,
            debug_info=debug_recorder.to_debug_info(),
        )

    # ── Build rosette configs for all levels ──────────────────────────
    root_ros_cfg: Optional[Dict[str, Any]] = None
    if n_foils > 0 and n_subwindows > 0:
        if rosette_type == 'triangle':
            root_ros_cfg = {
                'type': 'triangle', 'n_foils': 3,
                'foil_radius_ratio': foil_radius_ratio,
                'orientation': 'standing',
            }
        else:
            root_ros_cfg = {
                'type': 'circle', 'n_foils': n_foils,
                'foil_radius_ratio': foil_radius_ratio,
                'orientation': orientation,
            }

    # Build sub-level rosette config only when:
    #  - user explicitly set sub_rosette_type, OR
    #  - no rng provided (backward compat — fall back to root type).
    # When neither holds, _build_composed_window will randomize each level independently.
    sub_ros_cfg: Optional[Dict[str, Any]] = None
    if sub_rosette_type is not None or rng is None:
        sub_rtype = sub_rosette_type if sub_rosette_type is not None else rosette_type
        sub_nf = sub_n_foils if sub_n_foils is not None else n_foils
        if sub_nf > 0 and n_subwindows > 0:
            if sub_rtype == 'triangle':
                sub_ros_cfg = {
                    'type': 'triangle', 'n_foils': 3,
                    'foil_radius_ratio': foil_radius_ratio,
                    'orientation': 'standing',
                }
            else:
                sub_ros_cfg = {
                    'type': 'circle', 'n_foils': sub_nf,
                    'foil_radius_ratio': foil_radius_ratio,
                    'orientation': orientation,
                }

    # ── Recursive build ───────────────────────────────────────────────
    root = _build_composed_window(
        n_subwindows, -hw, hw,
        arch_shape, excess, height, n_cusps,
        root_ros_cfg, sub_ros_cfg,
        group_factor, debug_recorder, level=0,
        rng=rng,
        cusp_radius_ratio=cusp_radius_ratio,
    )

    # Convenience fields for backward compatibility
    rosette_arcs = [arc for inst in root.rosette_instances for arc in inst.arcs]
    center = Point(0, -width * 0.3)
    r_circle = 0.01
    if root.rosette_instances:
        center = root.rosette_instances[0].center
        r_circle = root.rosette_instances[0].radius

    return WindowGeometry(
        width=width,
        height=height,
        root=root,
        outer_arch=root.outer_arch,
        circle_center=center,
        circle_radius=r_circle,
        rosette=rosette_arcs,
        rosette_instances=root.rosette_instances,
        excess=excess,
        thickness=thickness,
        debug_info=debug_recorder.to_debug_info(),
    )



