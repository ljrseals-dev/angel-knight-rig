# angel-knight-rig

Blender (3.6+ / 4.x) scripts that build a procedural celestial armored angel knight, its fighting-game rig and move set, and an engine-agnostic export.

## Build pipeline

Run these scripts in order from Blender's Scripting workspace (Blender 3.6+ / 4.x):

| Step | Script | Result |
|---|---|---|
| 1 | `blender/build_angel_knight_mesh.py` | Procedural armored Angel Knight mesh named `Knight`, including helmet, armor, articulated limb forms, feathered wings, cape, tabard, and sword |
| 2 | `blender/build_angel_knight_rig.py` | ~115-bone armature (body, fingers, wings, cape, tabard), sword socket, halo torus; auto-weights `Knight` |
| 3 | `blender/build_angel_knight_moves.py` | 5 actions at 60 fps with hit and VFX markers |
| 4 | `blender/export_angel_knight.py` | `export/angel_knight.glb` + `export/angel_knight_moves.json` |

The mesh builder is a self-contained procedural base model; it does not require Tripo or an external asset. It creates a stylized, original starting mesh rather than claiming to be a production sculpt. You can replace it with a higher-detail mesh named `Knight` at any time.

## Moves

| Move | Startup | Active | Recovery | Total |
|---|---:|---:|---:|---:|
| Aegis Reppuken (neutral special) | 17 | 8 | 28 | 54 |
| Seraphim Rising Slash (anti-air) | 11 | 12 | 38 | 62 |
| Halo Sanctuary (counter) | 25 | 6 | 18 | 50 |
| Judgment Storm (super) | 55 | 14 | 30 | 100 |

Plus a 60-frame idle loop. Frames at 60 fps.

## Notes

- The procedural mesh is assembled from separate mesh islands joined into the single `Knight` skin target. Review automatic weights in Blender, especially around wing roots, hands, and cloth, before shipping.
- Bones are built with roll 0, so local axes are approximate. If a limb bends the wrong way, flip that bone's sign in the move's pose dictionary and re-run.
- Cape, tabard, and feather bones carry a custom property `spring = 1` and are listed as chains in the JSON for runtime spring physics.
- The scripts are intended for Blender 3.6+ / 4.x. Run them in the order above; the Blender build/export has not yet been executed or verified in CI.

## Publishing

`./push_with_delay.sh` waits a set time and then pushes. See the script header.
