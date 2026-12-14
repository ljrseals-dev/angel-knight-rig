# angel-knight-rig

Blender (3.6+ / 4.x) scripts that build a game-ready rig, a fighting-game move set, and an engine-agnostic export for a celestial armored angel knight.

## Pipeline

1. Generate a base mesh in Tripo from an A-pose prompt, decimate to ~60k polys, rename the mesh `Knight`.
2. Run the scripts in order from Blender's Scripting tab:

| Step | Script | Result |
|---|---|---|
| 1 | `blender/build_angel_knight_rig.py` | ~115-bone armature (body, fingers, wings, cape, tabard), sword socket, halo torus |
| 2 | `blender/build_angel_knight_moves.py` | 5 actions at 60 fps with hit and VFX markers |
| 3 | `blender/export_angel_knight.py` | `export/angel_knight.glb` + `export/angel_knight_moves.json` |

## Moves

| Move | Startup | Active | Recovery | Total |
|---|---|---|---|---|
| Aegis Reppuken (neutral special) | 17 | 8 | 28 | 54 |
| Seraphim Rising Slash (anti-air) | 11 | 12 | 38 | 62 |
| Halo Sanctuary (counter) | 25 | 6 | 18 | 50 |
| Judgment Storm (super) | 55 | 14 | 30 | 100 |

Plus a 60-frame idle loop. Frames at 60 fps.

## Notes

- Bones are built with roll 0, so local axes are approximate. If a limb bends the wrong way, flip that bone's sign in the move's pose dictionary and re-run.
- Cape, tabard, and feather bones carry a custom property `spring = 1` and are listed as chains in the JSON for runtime spring physics.
- The scripts have been syntax-checked but not yet run in Blender.

## Publishing

`./push_with_delay.sh` waits a set time and then pushes. See the script header.
