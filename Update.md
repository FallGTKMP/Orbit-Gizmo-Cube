# Update

## Lite 1.0.0
First release of **Orbit Gizmo Cube Lite**, the edition for Blender Extensions. Its numbering is separate from the full (Pro) edition.
Changes requested by the Blender Extensions review.
- All user-facing text is in English by default. Translations (Español, Português, Kiswahili) now use
  Blender's own translation system: turn on Edit > Preferences > Interface > Translation. The add-on's own
  language option and "Sync language" are gone (Aramaic is not available, Blender has no such UI language).
- The gizmo is now a native GizmoGroup: the gem is a gizmo that draws itself, and the 6 rotation arrows and the
  toolbar buttons are native 2D button gizmos with Blender's classic navigation icons (Home and Units in the same
  style), on one shared rounded bar like Blender's own navigation gizmo. No separate draw handler.
- Zoom and Pan buttons use Blender's own view3d.zoom / view3d.move (drag on the button).
- The units button opens a native menu (the current unit has a check mark).
- Select KMP: the radial menu on A is now a native pie menu. Tap A still selects all / none.
  In Edit Mode the bottom slot also has "Loops…" (a second pie with each loop placed in the direction it runs,
  plus the active pattern) and "Grow / Shrink" (mouse wheel, status shown in Blender's status bar).
- Removed options that only applied to the old custom drawing: icon style, UI animations, menu radius,
  icon size, menu animations and hover preview.

## 1.19.1
- Selector radial (objects): "Children" → "Descendants" and "Parent" → "Ancestors", in every language.
- Ancestors now selects the whole chain up to the root (parent, grandparent…), not only the direct parent.
- Both respect Shift (add) and Ctrl (remove); report when there is nothing to select.

## 1.19.0
- Language option in Preferences: English, Español, Português, Kiswahili, Arāmāyā (beta, Latin letters).
- "Sync language" keeps Orbit Gizmo Cube and Sketch KMP on the same language.
- Cube face words, buttons, units list, selector radial and panels follow the chosen language.
- Translations live in i18n/strings.tsv (editable).
