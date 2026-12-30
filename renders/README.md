# Historical visual archive

## TL;DR

These renders and studies belong to Quillo's earlier custom-body and moving-head design. They are preserved visual history, not Turtle Duo geometry, manufacturing drawings or evidence of physical validation.

| Asset group | Original scope and current interpretation |
| --- | --- |
| `blender/robot.blend`, `robot_render.py`, `robot_final.png`, `robot_preview.png` | Historical Blender scene, generator and custom-body previews. “Final” is the old render filename, not a released or validated robot. Regenerating this scene does not generate Turtle Duo. |
| `blender/robot_expressions.png` and `robot_face_*.png` | Seven-expression study on the old moving-head geometry. The two-screen expression idea is reusable; mounts, pan/tilt and body geometry are historical. The current app also supports `neutral`; the sheet is not its complete capability table. |
| `face-options/face-options.png` | Historical screen-layout alternatives, not the selected Turtle Duo mechanical design or implemented app acceptance. |

The current [Turtle Duo concept illustration](../docs/log/media/2026-12-24-turtle-duo.png) is separate generated concept art. Its hardware appearance does not establish exact sensor count/placement, electrical connections, safeguarding, retention or dimensions. The [technical baseline](../docs/platform/turtle-duo.md), [Rev A nominal layout](../docs/design/layout.svg), [functional electrical architecture](../docs/design/electrical.svg) and [safety matrix](../docs/platform/turtle-duo-safety.md) define the proposed design and pending qualification. None is physical acceptance.

The [build log](../docs/log/README.md) retains the original phone/Pi bench photographs, ROS listener illustration, recorded simulation route and concept alternatives with their dates and limitations. They are not photographs or tests of an assembled Turtle Duo. Historical raster pixels, color/image chunks and scene geometry are preserved. The consistency review removed source-file path text metadata from nine Blender PNGs and replaced one private home-directory metadata field in the compressed scene with a fixed-length public placeholder; all other decompressed scene bytes are unchanged. The generator now removes the PNG `File` stamp after rendering. Saved `.blend` metadata still requires a separate privacy check before publication; no scene or raster was rerendered for this review.
