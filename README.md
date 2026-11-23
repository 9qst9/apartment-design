# After rain — 160 cm window-side bed, desk to the left

![Wardrobe-side desk to the left of the 160 cm bed, with its long side beside the west window](renders/bed-at-window/render_bedroom_joinery.png)

A layout option, not a rotation: the pillows stay on the solid south wall. The bed slides towards the window and the entire workstation moves to the wardrobe side. Compare the [previous 140 cm bed and window desk](renders/bedroom-joinery/render_bedroom_joinery.png) or its [plan](renders/bedroom-joinery/render_topdown.png).

| View | Afternoon | Night |
|---|---|---|
| Desk left, bed right | [Day](renders/bed-at-window/render_bedroom_joinery.png) | [Night](renders/bed-at-window/render_bedroom_joinery_night.png) |
| Bedroom from the doorway | [Day](renders/bed-at-window/render_bedroom.png) | [Night](renders/bed-at-window/render_bedroom_night.png) |
| Wardrobe-side desk | [Day](renders/bed-at-window/render_bedroom_office.png) | [Night](renders/bed-at-window/render_bedroom_office_night.png) |
| Isometric cutaway | [Day](renders/bed-at-window/render_isometric.png) | [Night](renders/bed-at-window/render_isometric_night.png) |
| Plan | [Day](renders/bed-at-window/render_topdown.png) | [Night](renders/bed-at-window/render_topdown_night.png) |
| Across the table | [Day](renders/two-tone-kitchen/render_dining.png) | [Night](renders/two-tone-kitchen/render_dining_night.png) |
| Kitchen detail | [Day](renders/two-tone-kitchen/render_kitchen.png) | [Night](renders/two-tone-kitchen/render_kitchen_night.png) |

**Bedroom.** The 160 × 200 cm mattress sits on a 164 × 204 cm *sunoko* platform. The shared oak panel pattern is unchanged; it now rises to the ceiling behind the desk on the left and steps down to 86 cm behind the bed on the right. [*After rain*](art/after-rain.svg), the reading lamps and the concealed 2700 K light move with the bed. The shelf is on the desk wall, not over the mattress.

**Fit.** From wardrobe to window, in centimetres: **60 wardrobe + 24 gap + 120 desk + 4 gap + 164 platform + 8 gap = 380**. The 24 cm pinch is at the desk end, not along the whole wardrobe. In its working position the Mirra leaves about 52 cm to the wardrobe and 32 cm to the bed. The drawer stack moves to the door-end bay so it can extend clear of the desk; use the least accessible bay for occasional storage. There is 1.24 m beyond the foot of the bed. The window-side 8 cm is a bedding gap, not an aisle for a second sleeper. The radiator remains on the pier beyond the foot, not behind the mattress. Check the actual sill projection and sash swing with bedding in place before ordering: the modeled sill is 37 cm high and the mattress top is 32 cm.

**Where to work.** For a daily desk, the bedroom’s solid wall is preferable to the living/dining room: the monitor is side-on to the west light, calls can be private, and the chair doesn’t occupy the dining or terrace route. With a free choice of bed size, the previous window-side desk with the 140 cm bed is my pick: better daylight at the desk and a 54 cm dressing aisle. With the 160 cm bed, I prefer the left-hand desk shown here over a window-side desk that leaves just 34 cm along the bed in front of the wardrobe. A desk directly opposite the foot isn’t an improvement: after its 80 cm depth and 2 cm wall setback, only about 42 cm remains for a chair that occupies about 70 cm beyond the desk front. All dimensions are from the model.

**Kitchen.** Two rows of flat greige doors meet the ceiling above a sand-coloured stone splashback. A concealed 3000 K strip lights the work surface. A 20 mm honed charcoal top sets off the vertical-grain oak bases and fridge column. Facing the kitchen side of the hall storage in the same oak creates a second bookend without adding another tall cabinet. The black-glass oven fits under the hob, leaving the full fridge column free.

**Dining.** The reference’s upholstered chairs and shallow glass pendant work here; its rectangular table would take up more of the approach. This version keeps the Ø90 cm oak table and faceted concrete base, gives the four chairs curved upholstered backs, and hangs an opal disc inside a smoke-tinted glass rim.

**Living room.** [*Ebb*](art/ebb.svg), an original 160 × 64 cm study of tidal channels in indigo and slate blue, hangs 30 cm above the sofa back. A low concrete bridge table sits on the rush mat. At the entrance, a flush stone threshold and shoe bench mark where shoes come off without introducing a step.

## Render

Run from the project directory with Blender 5.2 (Cycles/Metal). All geometry is in [`apartment.py`](apartment.py); the two prints use the bundled textures in [`art/`](art/). No artwork download or add-on is needed.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup -P apartment.py                  # isometric
"$B" -b --factory-startup -P apartment.py -- --top         # plan
"$B" -b --factory-startup -P apartment.py -- --views --only=bedroom
```

Add `--night` for evening lighting, `--preview` for smaller stills, or `--bed=140` for a narrower mattress in this same arrangement. The final daytime joinery shot with the default 160 cm bed saves `bed-at-window.blend`, a full-height scene with both artworks packed inside.

The previous [modern Japanese gallery](renders/modern-japanese/) and its source (`1aafeae`) are unchanged. The earlier Japandi design and both Kyoto sizes remain in [`renders/`](renders/) at `1768073`.
