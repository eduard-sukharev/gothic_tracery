"""
Rosette generators and placement layouts for Gothic window tracery.
"""

import math
from dataclasses import dataclass
from typing import List

from .geometry import Point, Arc, ellipse_line_intersection, multi_foil_rosette
from .types import RosetteInstance


# ── RosetteGenerator protocol ──────────────────────────────────────────────

class RosetteGenerator:
    """Generates rosette foil geometry and border-plane hole boundaries."""

    def generate(self, center: Point, radius: float,
                 tag: str = '', **params) -> RosetteInstance:
        raise NotImplementedError


# ── MultiFoilRosette ───────────────────────────────────────────────────────

class MultiFoilRosette(RosetteGenerator):
    """Multi-foil rosette (trefoil, quatrefoil, hexafoil, …)."""

    def __init__(self, n_foils=3, foil_type='round',
                 pointedness=1.15, orientation='standing'):
        self.n_foils = n_foils
        self.foil_type = foil_type
        self.pointedness = pointedness
        self.orientation = orientation

    def generate(self, center: Point, radius: float,
                  tag: str = '', **params) -> RosetteInstance:
        arcs = multi_foil_rosette(center, radius,
                                    self.n_foils, self.foil_type,
                                    self.pointedness, self.orientation)
        return RosetteInstance(center, radius, arcs, tag)


# ── RosetteLayout protocol ─────────────────────────────────────────────────

class RosetteLayout:
    """Determines where rosettes are placed in the window."""

    def place(self, outer_arch, sub_windows, generator, params) -> List[RosetteInstance]:
        raise NotImplementedError


# ── CentralRosetteLayout ───────────────────────────────────────────────────

class CentralRosetteLayout(RosetteLayout):
    """Single rosette centred in the largest spandrel space.
    This is the classic behaviour for 2-sub-window arrangements."""

    def place(self, outer_arch, sub_windows, generator, params) -> List[RosetteInstance]:
        if not sub_windows:
            return []
        ro = outer_arch[-1] if len(outer_arch) > 1 else outer_arch[0]
        ls = sub_windows[-1].arch[0]
        center = ellipse_line_intersection(ro.center, ls.center,
                                            ro.radius() + ls.radius(), 0)
        if center is None:
            width = abs(outer_arch[0].start.x - outer_arch[-1].end.x)
            center = Point(0, -width * 0.3)
        r_circle = ro.radius() - center.dist(ro.center)
        r_circle = max(0.01, r_circle)
        config = params.get('rosette_config', {})
        return [generator.generate(center, r_circle, 'center', **config)]


# ── PerSubWindowLayout ─────────────────────────────────────────────────────

class PerSubWindowLayout(RosetteLayout):
    """One rosette above each sub-window.
    Supports per-position config via the *rosette_configs* param dict::

        rosette_configs={
            'default': {'n_foils': 3},
            'center':  {'n_foils': 6, 'foil_type': 'pointed'},
            'side':    {'n_foils': 3},
        }
    """

    def place(self, outer_arch, sub_windows, generator, params) -> List[RosetteInstance]:
        configs = params.get('rosette_configs', {})
        default_cfg = configs.get('default', {})
        center_cfg = configs.get('center', default_cfg)
        side_cfg = configs.get('side', default_cfg)

        n = len(sub_windows)
        instances = []
        for i, sw in enumerate(sub_windows):
            if n % 2 == 1 and i == n // 2:
                tag = 'center'
                cfg = center_cfg
            else:
                tag = 'side'
                cfg = side_cfg

            cx = (sw.x_left + sw.x_right) / 2.0
            # Rosette centre above the sub-window's arch tip
            sub_tip_y = sw.arch[len(sw.arch) // 2].start.y
            cy = sub_tip_y * 0.5
            sw_width = sw.x_right - sw.x_left
            radius = sw_width * 0.35

            instances.append(generator.generate(Point(cx, cy), radius, tag, **cfg))
        return instances


# ── ConvexTriangleRosette ──────────────────────────────────────────────────

class ConvexTriangleRosette(RosetteGenerator):
    """Convex triangle rosette — curved triangle between adjacent sub-arches
    with a trefoil (3 foils) inscribed in its three corners."""

    def __init__(self, n_foils=3, foil_type='round',
                 pointedness=1.15, orientation='standing'):
        self.n_foils = n_foils
        self.foil_type = foil_type
        self.pointedness = pointedness
        self.orientation = orientation

    def generate_from_triangle(self, mt, pt_left, pt_right,
                                side_length, tag='') -> RosetteInstance:
        from .geometry import convex_triangle_rosette
        boundary, foil_arcs, center, radius = convex_triangle_rosette(
            mt, pt_left, pt_right, side_length,
        )
        return RosetteInstance(center, radius, foil_arcs, tag,
                               boundary_arcs=boundary)


# ── ConvexTriangleLayout ───────────────────────────────────────────────────

class ConvexTriangleLayout(RosetteLayout):
    """Places convex triangle rosettes between adjacent sub-arches.
    For exactly 2 sub-windows, places one triangle.
    For >2 sub-windows, places a triangle between each adjacent pair."""

    def place(self, outer_arch, sub_windows, generator, params) -> List[RosetteInstance]:
        if not isinstance(generator, ConvexTriangleRosette):
            return []
        n = len(sub_windows)
        if n < 2:
            return []

        mt = outer_arch[0].end
        instances = []
        for i in range(n - 1):
            left_sw = sub_windows[i]
            right_sw = sub_windows[i + 1]
            pt_left = left_sw.arch[len(left_sw.arch) // 2].start
            pt_right = right_sw.arch[len(right_sw.arch) // 2].start
            side_length = abs(pt_left.x - pt_right.x)
            tag = f'pair_{i}_{i+1}'
            instances.append(
                generator.generate_from_triangle(mt, pt_left, pt_right, side_length, tag)
            )
        return instances


# ── Layout registry ────────────────────────────────────────────────────────

_LAYOUTS = {
    'central': CentralRosetteLayout,
    'per_sub_window': PerSubWindowLayout,
    'convex_triangle': ConvexTriangleLayout,
}


def layout_from_name(name: str, **kwargs) -> RosetteLayout:
    cls = _LAYOUTS.get(name)
    if cls is None:
        raise ValueError(f"Unknown layout: {name!r} (choices: {list(_LAYOUTS)})")
    return cls(**kwargs)
