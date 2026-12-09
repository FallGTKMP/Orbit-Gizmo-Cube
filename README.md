# Orbit Gizmo Cube

**Author:** FALL GT KMP (KMP = Kreative Mechanic Project)  
**Version:** 1.19.1  
**License:** GNU GPL v3 or later (see [LICENSE](LICENSE))  
**Minimum Blender version:** 5.1.0  
**Repository:** https://github.com/FallGTKMP/Orbit-Gizmo-Cube  
**Bug reports and ideas:** https://github.com/FallGTKMP/Orbit-Gizmo-Cube/issues  
**Contact:** https://github.com/FallGTKMP

Orbit Gizmo Cube adds a crystal-gem viewport orbit gizmo (26 clickable views) and a compact toolbar to the 3D View. It also includes scene-unit conversion, viewport-grid controls, and a built-in selection toolkit (Select KMP).

## Features

### Orbit gizmo and toolbar

- Click a face, edge, or corner to orient the 3D View toward that direction.
- Drag the gem to orbit the view; the piece under the cursor glows orange.
- Use the toolbar to return to the home view, zoom, pan, toggle camera view, and switch between perspective and orthographic projection.
- Configure the cube's visibility, size, opacity, animation time, and related display options.

### Units and grid

- Change scene length units (mm, cm, m, km, in, ft, and mi).
- Keep the viewport grid synchronized with scene units, or configure the grid manually.
- Convert a length between supported units and copy the result.

### Selector (Select KMP)

- Press **A** in Edit Mode to open a radial selection menu with live icons.
- Double-click to select a continuous loop.
- Loop button that adapts to the current mode (vertex / edge) and asks for the loop direction.
- Alternating selection (one yes, one no) and pattern-based selection.
- Grow or shrink the selection with the mouse wheel.
- Detect fillets, chamfers, and similar features and select them in one step, instead of picking them by hand.

The selector is enabled by default. Turn it on or off, as a whole or by feature, in **Edit > Preferences > Add-ons > Orbit Gizmo Cube**.

## Installation

1. Download the latest ZIP from the [releases page](https://github.com/FallGTKMP/Orbit-Gizmo-Cube/releases) (or from the repository's **Code > Download ZIP** button).
2. In Blender, open **Edit > Preferences > Get Extensions** and choose **Install from Disk** in the top-right menu.
3. Select the ZIP archive and enable the extension if Blender does not enable it automatically.

Once it is published on the Blender Extensions platform, you can also search for **Orbit Gizmo Cube** in **Get Extensions**.

## Interface

Open the **3D Viewport**, press **N** to show the Sidebar, and select the **Orbit Gizmo Cube** tab.

The selector works in **Edit Mode** (press **A** for the radial menu). Its switches live in the add-on preferences.

## Compatibility

This release declares Blender **5.1.0** as its minimum supported version.

## License and credits

Copyright (c) 2026 FALL GT KMP.

Free software under the **GNU GPL v3 or later**. Also read [ETHICS.md](ETHICS.md).

See [LICENSE](LICENSE) for the complete license text.

## Related project

[Sketch KMP](https://github.com/FallGTKMP/Sketch-KMP) - parametric CAD sketch for Blender by the same author. Orbit Gizmo Cube can keep both add-ons on the same language ("Sync language" in Preferences).

## Links

- Source code: https://github.com/FallGTKMP/Orbit-Gizmo-Cube
- Bugs and feature requests: https://github.com/FallGTKMP/Orbit-Gizmo-Cube/issues
- Change log: [Update.md](Update.md)
- Maintainer (FALL GT KMP): https://github.com/FallGTKMP

## Code map (where things live)

```
orbit_gizmo_cube/
  __init__.py        entry door only (loads registration/)
  core/              data and math: constants, cube_math, layout, themes, units
  tools/             what each button does: view_commands, unit_commands, actions, grid, primitives, clip
  selector/          Select KMP: radial menu (A), loops, alternating / pattern selection, wheel grow/shrink, fillet/chamfer detection
  properties/        settings (scene / window) and preferences (theme, selector switches, sync with Sketch KMP)
  ui/                what you see: hud, gizmo, panels, live icons, vector font, animations
  registration/      classes list and register / unregister
```

Other documents: `NOTICE.md` (credits and license), `ETHICS.md` (request, not license), `TRADEMARK.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`.
