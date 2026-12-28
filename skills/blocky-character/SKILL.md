---
name: blocky-character
description: Build an original R6-style blocky character in Blender from a reference picture, fully in Python and headless - messy sculpted hair, a drawn face texture, denim, knit and other cloth with seams, stitching and fading, posable joints, and a light GLB for three.js or Remotion. Use when the user asks to model a Roblox-style or blocky character, match a character picture in Blender, change a character's hair, face or outfit, add cloth textures (denim jacket, jeans, hoodie), or export a character for a reel.
---

# Blocky characters in Blender

One Python script per character. It builds the mesh, paints the textures, renders four views and exports `.blend` and `.glb`. No Blender window and no MCP addon needed.

Worked example: **Gạch** (`examples/gach.py`): open denim jacket over a black hoodie, blue jeans, messy black hair.

![Gạch from the front, three-quarter and back](examples/gach.jpg)

## Run the example
```bash
NHAP=1 blender -b --factory-startup -P examples/gach.py                  # draft, about 30 s
GOC=0 OUT=out blender -b --factory-startup -P examples/gach.py           # front view + gach.blend + gach.glb
```
`GOC` picks views (0 front, 1 face, 2 three-quarter, 3 back); only view 0 saves the files. Needs Blender 5.x. The script asks for a Metal GPU; on other machines change `METAL` or let it fall back to CPU.

## Files
| File | What it does |
|---|---|
| `scripts/nan.py` | `Head`: hair. Each lock is a path over the head in (degrees around, distance down from the crown, offset from the scalp), then all locks are fused, smoothed and grooved |
| `scripts/vai.py` | `Denim`: paints color and normal map on an unfolded box (folds, seams, thread, fading). `knit`: tiling jersey. `boxuv`, `frontuv`: UVs for small parts |
| `scripts/texture/` | CC0 cloth scans from the Blender Institute archive |
| `examples/gach.py` | The whole character. Copy it to start a new one |

Comments in the scripts are in Vietnamese.

## Workflow
1. **Measure the picture.** Pick a scale from the torso (2 studs wide in R6) and write a `px()` helper that turns picture pixels into studs around the chin. Place eyes, brows, mouth, hair tips, collar and pocket with it instead of by eye.
2. **Match the camera first.** Same framing and size as the picture, long lens, so every later comparison is fair.
3. **Body.** `rbox` for torso, sleeves, hands and legs: rounded edges and a dense grid that can carry folds.
4. **Hair.** Work from the inside out: scalp cap, nape, sides, fringe, then loose flicks. Judge the outline before any strand detail.
5. **Face.** Drawn into one image and projected on the front of the head, so an expression is a new image, not new geometry.
6. **Clothes.** One `Denim` per box: `fold`, `ring`, `seam`, `blob`, then `finish(name, base)`. `base` is how faded it is.
7. **Compare.** Put the picture and the render side by side, list at most five gaps, fix them in one pass, draft again. Draft every time; render at full quality once.
8. **Check from the back, and with a leg lifted.** Parts that poke through the ground or the body only show there.
9. **Export and reopen the GLB** in an empty scene. Confirm joints, textures and triangle count.

## What decides whether it looks good
- **Dark cloth needs little light and low specular.** Black at base color 0.01 with normal specular renders grey.
- **Hair locks turn their wide side to the viewer.** A lock seen edge-on is a spike. Curve the tip out over the last third instead of bending it at the end.
- **Keep a lock's root inside the hair mass**, or it floats.
- **Two hair looks.** Fused and grooved (this skill) reads as sculpted and chunky. Separate smooth locks read as softer. Ask which one the user wants if the picture does not say.
- **Denim is a twill scan plus wear.** Diagonal weave, lighter ridges on folds, pale edges and seams, dark grooves, orange double stitching. Color alone looks like painted plastic.
- **A fold formula must be continuous across a face.** A `sign()` in it cuts the cloth in half.
- **Layer clothes with real gaps** (about 0.1 stud) so the under layer shows and nothing flickers.

## Posing
Rotate the empties: `khop_dau` head, `khop_tay_t` / `khop_tay_p` arms at x<0 / x>0, `khop_chan_t` / `khop_chan_p` legs, `khop_than` torso (carries head and arms), `khop_goc` everything. They keep these names in the GLB.

## Limits
- The GLB is decimated and its images are capped at 1024 px: about 160,000 triangles and 6 MB. For a crowd, lower the `DECIMATE` ratios further.
- The face is flat. Lip sync means swapping face images.
- Characters must be original. Do not copy Roblox logos or another creator's avatar; use a reference picture for proportions and style, and give the result its own outfit and face.
