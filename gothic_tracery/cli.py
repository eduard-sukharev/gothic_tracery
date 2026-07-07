#!/usr/bin/env python3
"""
CLI entry point for Gothic Window Tracery generation.
"""

from .styles import GothicStyle
from .renderers import SVGRenderer
from .graph import PlanarGraph
from .shapes import PointedArch, OgeeArch, ArchShape
from .rosettes import MultiFoilRosette, CentralRosetteLayout, PerSubWindowLayout


def main():
    configs = [
        ("gothic_window_simple.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.0,
              n_foils=0)),
        ("gothic_window_trefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.0,
              n_foils=3, foil_type='round', orientation='standing')),
        ("gothic_window_quadrefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.0,
              n_foils=4, foil_type='round', orientation='standing')),
        ("gothic_window_lying_quadrefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.0,
              n_foils=4, foil_type='round', orientation='lying')),
        # With uniform border width
        ("gothic_window_thick_simple.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
              n_foils=0, border_width=0.12)),
        ("gothic_window_thick_trefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
              n_foils=3, foil_type='round', orientation='standing',
              border_width=0.12)),
        ("gothic_window_thick_quadrefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
              n_foils=4, foil_type='round', orientation='standing',
              border_width=0.12)),
        ("gothic_window_thick_lying_quadrefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
              n_foils=4, foil_type='round', orientation='lying',
              border_width=0.12)),
        # Ogee arch examples
        ("gothic_window_ogee_trefoil.svg",
         dict(width=4.0, height=6.0, excess=1.2, sub_offset=0.0,
              n_foils=3, arch_shape=OgeeArch())),
        ("gothic_window_thick_ogee_trefoil.svg",
         dict(width=4.0, height=6.0, excess=1.2, sub_offset=0.5,
              n_foils=3, border_width=0.12, arch_shape=OgeeArch())),
        # Variable sub-window examples
        ("gothic_window_triple_lancet.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.0,
              n_subwindows=3, n_foils=0)),
        ("gothic_window_quad_lancet.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.0,
              n_subwindows=4, n_foils=0)),
        # Multi-rosette: per-sub-window trefoils with larger center hexafoil
        # Multi-rosette: per-sub-window trefoils
        ("gothic_window_thick_triple_trefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
              n_subwindows=3, border_width=0.12,
              rosette_generator=MultiFoilRosette(3, 'round', 1.15, 'standing'),
              rosette_layout=PerSubWindowLayout())),
    ]

    style = GothicStyle()
    renderer = SVGRenderer()
    graph = PlanarGraph()

    for fname, kw in configs:
        print(f"Generating {fname} ...")
        ridges, metadata = style.generate_ridges(kw)

        if kw.get('border_width', 0) > 0:
            cycles = graph.solve(metadata, kw)
        else:
            cycles = []

        renderer.render(cycles, metadata, kw, fname)

    print("\nDone.")


if __name__ == '__main__':
    main()
