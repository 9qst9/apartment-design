# After rain — two-tone kitchen study

![The two-tone kitchen seen across the dining table](renders/two-tone-kitchen/render_dining.png)

An alternative to the [all-smoked-oak kitchen](renders/modern-japanese/render_kitchen.png) in the same west-facing apartment. The sink, induction hob, full-height fridge and dining table keep their positions.

| View | Afternoon | Night |
|---|---|---|
| Across the table | [Day](renders/two-tone-kitchen/render_dining.png) | [Night](renders/two-tone-kitchen/render_dining_night.png) |
| Kitchen detail | [Day](renders/two-tone-kitchen/render_kitchen.png) | [Night](renders/two-tone-kitchen/render_kitchen_night.png) |
| Isometric cutaway | [Day](renders/two-tone-kitchen/render_isometric.png) | [Night](renders/two-tone-kitchen/render_isometric_night.png) |
| Plan | [Day](renders/two-tone-kitchen/render_topdown.png) | [Night](renders/two-tone-kitchen/render_topdown_night.png) |

**Kitchen.** Two rows of flat greige doors meet the ceiling above a sand-coloured stone splashback. A concealed 3000 K strip lights the work surface. A 20 mm honed charcoal top sets off the vertical-grain oak bases and fridge column. Facing the kitchen side of the hall storage in the same oak creates a second bookend without adding another tall cabinet. The black-glass oven fits under the hob, leaving the full fridge column free.

**Dining.** The reference’s upholstered chairs and shallow glass pendant work here; its rectangular table would take up more of the approach. This version keeps the Ø90 cm oak table and faceted concrete base, gives the four chairs curved upholstered backs, and hangs an opal disc inside a smoke-tinted glass rim.

**Bedroom.** The 140 × 200 cm mattress rests directly on a headboardless, ventilated *sunoko* platform (144 × 204 cm). The sleeping surface is 32 cm high and the oak lip is 2 cm wide. [*After rain*](art/after-rain.svg) is a frameless matte print above the pillows: ink to the edges, no glass, mat or scroll rods. The six oak boards behind the window desk run from floor to ceiling (2.85 m); their narrow recessed joints stay within the desk bay. The 120 × 80 cm MITTZON desk, Mirra 2, Mac mini, ultrawide and sliding wardrobe stay in place.

**Fit.** Across the 380 cm wall: 60 cm wardrobe + **54 cm aisle** + 144 cm platform + 2 cm gap + 120 cm desk. A 160 cm mattress reduces the aisle to 34 cm. Centering the 140 under the window instead, with 8 cm behind it, would give 108 cm at the wardrobe. But a desk along either side wall would leave just 16 or 6 cm between its front and the bed; the seated Mirra extends about 70 cm beyond the desk front. A desk across the foot would spend 80 cm of that 108 cm dressing space. The bed stays on the solid wall so the chair and the wardrobe have separate working space. These are model dimensions, not site measurements.

**Living room.** [*Ebb*](art/ebb.svg), an original 160 × 64 cm study of tidal channels in indigo and slate blue, hangs 30 cm above the sofa back. A low concrete bridge table sits on the rush mat. At the entrance, a flush stone threshold and shoe bench mark where shoes come off without introducing a step.

## Render

Run from the project directory with Blender 5.2 (Cycles/Metal). All geometry is in [`apartment.py`](apartment.py); the two prints use the bundled textures in [`art/`](art/). No artwork download or add-on is needed.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup -P apartment.py                  # isometric
"$B" -b --factory-startup -P apartment.py -- --top         # plan
"$B" -b --factory-startup -P apartment.py -- --views --only=kitchen,dining
```

Add `--night` for evening lighting, `--preview` for smaller stills, or `--bed=160` for the wider mattress. The final daytime kitchen shot with the default bed size saves `two-tone-kitchen.blend`, a full-height scene with both artworks packed inside.

The previous [modern Japanese gallery](renders/modern-japanese/) and its source (`1aafeae`) are unchanged. The earlier Japandi design and both Kyoto sizes remain in [`renders/`](renders/) at `1768073`.
