# After rain — a modern Japanese apartment

![The headboardless oak platform, frameless ink landscape and oak-paneled desk in afternoon light](renders/modern-japanese/render_bedroom.png)

A west-facing, 56 m² apartment. The design borrows from Japanese interiors through proportion and use: a low place to sleep, filtered light, sliding joinery, and an empty surface around a single object. The two cast-concrete pieces are furniture, not wall finishes.

| View | Afternoon | Night |
|---|---|---|
| Bedroom | [Day](renders/modern-japanese/render_bedroom.png) | [Night](renders/modern-japanese/render_bedroom_night.png) |
| Window desk | [Day](renders/modern-japanese/render_bedroom_office.png) | [Night](renders/modern-japanese/render_bedroom_office_night.png) |
| Isometric cutaway | [Day](renders/modern-japanese/render_isometric.png) | [Night](renders/modern-japanese/render_isometric_night.png) |
| Plan | [Day](renders/modern-japanese/render_topdown.png) | [Night](renders/modern-japanese/render_topdown_night.png) |
| Living room | [Day](renders/modern-japanese/render_living_length.png) | [Night](renders/modern-japanese/render_living_length_night.png) |
| TV wall | [Day](renders/modern-japanese/render_living_tv.png) | [Night](renders/modern-japanese/render_living_tv_night.png) |
| Dining and kitchen | [Day](renders/modern-japanese/render_dining.png) | [Night](renders/modern-japanese/render_dining_night.png) |
| Entrance | [Day](renders/modern-japanese/render_entrance.png) | [Night](renders/modern-japanese/render_entrance_night.png) |

**Bedroom.** The 140 × 200 cm mattress rests directly on a headboardless, ventilated *sunoko* platform (144 × 204 cm). The sleeping surface is 32 cm high and the oak lip is 2 cm wide. [*After rain*](art/after-rain.svg) is a frameless matte print above the pillows: ink to the edges, no glass, mat or scroll rods. Six vertical oak boards with recessed joints mark the window-side office and stop at the window head. The 120 × 80 cm MITTZON desk, Mirra 2, Mac mini, ultrawide and sliding wardrobe stay in place.

**Fit.** Across the 380 cm wall: 60 cm wardrobe + **54 cm aisle** + 144 cm platform + 2 cm gap + 120 cm desk. A 160 cm mattress reduces the aisle to 34 cm. Centering the 140 under the window instead, with 8 cm behind it, would give 108 cm at the wardrobe. But a desk along either side wall would leave just 16 or 6 cm between its front and the bed; the seated Mirra extends about 70 cm beyond the desk front. A desk across the foot would spend 80 cm of that 108 cm dressing space. The bed stays on the solid wall so the chair and the wardrobe have separate working space. These are model dimensions, not site measurements.

**Living and dining.** A low concrete bridge table sits on a rush mat in front of the corner sofa. The second concrete piece is the faceted foot of the oak dining table. A ribbed paper pendant lights the tabletop; a single branch in stoneware occupies the display ledge. Chalk plaster, plain timber cupboard fronts and sheers keep the west light visible. At the entrance, a flush stone threshold and shoe bench mark where shoes come off without introducing a step.

## Render

Run from the project directory with Blender 5.2 (Cycles/Metal). All geometry is in [`apartment.py`](apartment.py); the print uses the bundled [`art/after-rain.png`](art/after-rain.png). No artwork download or add-on is needed.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup -P apartment.py                  # isometric
"$B" -b --factory-startup -P apartment.py -- --top         # plan
"$B" -b --factory-startup -P apartment.py -- --views       # six interior views
```

Add `--night` for the evening lighting, `--preview` for smaller stills, or `--bed=160` for the wider mattress. `--views --only=bedroom` renders the bedroom and office. The final daytime 140 cm bedroom shot also saves `modern-japanese.blend`: the full-height scene with its camera on the bed and its artwork packed inside.

The earlier Japandi design and both Kyoto sizes remain in the parent [`renders/`](renders/) directory; their source is at commit `1768073`.
