# The Earth pictures

Made by `scripts/make_earth_textures.py` (run it again only to change the look). No
photograph is used anywhere.

| File | What it is |
|---|---|
| `earth_albedo.png` | 2048 x 1024 flat map of the ground and sea colours |
| `earth_masks.png` | 2048 x 1024 flat map: red = clouds, green = Africa's gold coastline glow, blue = open sea |
| `earth_still.webp`, `earth_still_512.webp` | the finished Earth at rest on the Africa view (no WebGL, reduced motion, before the live orb loads) |
| `earth_mark_96.png` | the same, tiny: the logo, the mark beside each answer, the browser tab icon |

**Land shapes:** Natural Earth, 1:110m Admin 0 countries (naturalearthdata.com). Natural
Earth is in the public domain: "No permission is needed to use Natural Earth. Crediting
the authors is unnecessary." It is credited anyway, on the site's credits page. The
shapefile itself is not committed (it is downloaded into `data/raw/naturalearth/`, which
Git ignores).
