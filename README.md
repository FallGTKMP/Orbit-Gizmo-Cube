# Orbit Gizmo Cube Lite

> **Orbit Gizmo Cube Lite** is the edition published on the Blender Extensions platform: it uses only Blender's own
> interface (native gizmos, pie menus, menus and panels).

**Author:** FALL GT KMP (KMP = Kreative Mechanic Project)  
**Version:** 1.0.0 (Lite)  
**License:** GNU GPL v3 or later (see [LICENSE](LICENSE))  
**Minimum Blender version:** 5.1.0  
**Repository:** https://github.com/FallGTKMP/Orbit-Gizmo-Cube/tree/lite (Lite edition; the full edition is on the main branch)  
**Bug reports and ideas:** https://github.com/FallGTKMP/Orbit-Gizmo-Cube/issues  
**Contact:** https://github.com/FallGTKMP

Orbit Gizmo Cube adds a crystal-gem viewport orbit gizmo (26 clickable views) and a column of navigation buttons to the 3D View, built as native Blender gizmos. It also includes scene-unit conversion, viewport-grid controls, and a built-in selection toolkit (Select KMP).

## Features

### Orbit gizmo and navigation buttons

- Click a face, edge, or corner to orient the 3D View toward that direction.
- Drag the gem to orbit the view; the piece under the cursor glows orange.
- Use the buttons to return to the home view, zoom, pan, toggle camera view, switch between perspective and orthographic projection, and change the scene units.
- Configure the cube's visibility, size, opacity, animation time, and related display options.

### Units and grid

- Change scene length units (mm, cm, m, km, in, ft, and mi).
- Keep the viewport grid synchronized with scene units, or configure the grid manually.
- Convert a length between supported units and copy the result.

### Selector (Select KMP)

- Hold **A** to open a native pie menu for selection (tap **A** still selects all / none).
- Double-click to select a continuous loop.
- **Loops…** in the pie opens a second pie: each loop sits in the slot that points the way it runs.
- Alternating selection (one yes, one no) and pattern-based selection.
- Grow or shrink the selection with the mouse wheel.
- Detect fillets, chamfers, and similar features and select them in one step, instead of picking them by hand.

The selector is enabled by default. Turn it on or off, as a whole or by feature, in **Edit > Preferences > Add-ons > Orbit Gizmo Cube**.

## Installation

1. Download the latest ZIP from the [releases page](https://github.com/FallGTKMP/Orbit-Gizmo-Cube/releases) (Lite releases are tagged `lite-...`) (or from the repository's **Code > Download ZIP** button).
2. In Blender, open **Edit > Preferences > Get Extensions** and choose **Install from Disk** in the top-right menu.
3. Select the ZIP archive and enable the extension if Blender does not enable it automatically.

Once it is published on the Blender Extensions platform, you can also search for **Orbit Gizmo Cube** in **Get Extensions**.

## Interface

Open the **3D Viewport**, press **N** to show the Sidebar, and select the **Orbit Gizmo Cube** tab.

The selector works in **Edit Mode** and **Object Mode** (hold **A** for the pie menu). Its switches live in the add-on preferences.

## Languages

All text is in English by default. Spanish, Portuguese and Swahili translations use Blender's own translation
system: turn on **Edit > Preferences > Interface > Translation** and pick your language.

## Compatibility

This release declares Blender **5.1.0** as its minimum supported version.

## License and credits

Copyright (c) 2026 FALL GT KMP.

Free software under the **GNU GPL v3 or later**. Also read [ETHICS.md](ETHICS.md).

See [LICENSE](LICENSE) for the complete license text.

## Related project

[Sketch KMP](https://github.com/FallGTKMP/Sketch-KMP) - parametric CAD sketch for Blender by the same author. Both add-ons can share the same color theme ("Sync theme" in Preferences).

## Links

- Source code (Lite): https://github.com/FallGTKMP/Orbit-Gizmo-Cube/tree/lite
- Bugs and feature requests: https://github.com/FallGTKMP/Orbit-Gizmo-Cube/issues
- Change log: [Update.md](Update.md)
- Maintainer (FALL GT KMP): https://github.com/FallGTKMP

## Code map (where things live)

```
orbit_gizmo_cube/
  __init__.py        entry door only (loads registration/)
  core/              data and math: constants, cube_math, layout, themes, units
  tools/             what each button does: view_commands, unit_commands, actions, grid, primitives, clip
  selector/          Select KMP: pie menu (A), loops, alternating / pattern selection, wheel grow/shrink, fillet/chamfer detection
  properties/        settings (scene / window) and preferences (theme, selector switches, sync with Sketch KMP)
  ui/                what you see: gizmo group (gem, buttons, button bar), gem drawing (hud), panels, vector font
  i18n/              translations for Blender's translation system (strings.tsv)
  registration/      classes list and register / unregister
```

Other documents: `NOTICE.md` (credits and license), `ETHICS.md` (request, not license), `TRADEMARK.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`.
