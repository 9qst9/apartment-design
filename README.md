# After rain — a shared oak wall for bed and desk

![Matching vertical oak boards step up from the headboard to the ceiling behind the desk](renders/bedroom-joinery/render_bedroom_joinery.png)

The low bed and window desk share one piece of wall joinery. The [previous bedroom](renders/modern-japanese/render_bedroom.png) and the two-tone kitchen study are preserved separately.

| View | Afternoon | Night |
|---|---|---|
| Headboard and desk, face-on | [Day](renders/bedroom-joinery/render_bedroom_joinery.png) | [Night](renders/bedroom-joinery/render_bedroom_joinery_night.png) |
| Bedroom from the doorway | [Day](renders/bedroom-joinery/render_bedroom.png) | [Night](renders/bedroom-joinery/render_bedroom_night.png) |
| Window desk | [Day](renders/bedroom-joinery/render_bedroom_office.png) | [Night](renders/bedroom-joinery/render_bedroom_office_night.png) |
| Isometric cutaway | [Day](renders/bedroom-joinery/render_isometric.png) | [Night](renders/bedroom-joinery/render_isometric_night.png) |
| Plan | [Day](renders/bedroom-joinery/render_topdown.png) | [Night](renders/bedroom-joinery/render_topdown_night.png) |
| Across the table | [Day](renders/two-tone-kitchen/render_dining.png) | [Night](renders/two-tone-kitchen/render_dining_night.png) |
| Kitchen detail | [Day](renders/two-tone-kitchen/render_kitchen.png) | [Night](renders/two-tone-kitchen/render_kitchen_night.png) |

**Bedroom.** The headboard and desk wall use the same vertical oak boards on 195 mm centres, with 6 mm recessed joints. Every sixth board carries five fine ribs; the pattern repeats behind the pillows and the monitor. The only change is height: 86 cm behind the bed, then uninterrupted floor-to-ceiling boards (2.85 m) behind the desk. No horizontal rail crosses the two. [*After rain*](art/after-rain.svg) stays frameless on plaster, lit at night by a concealed 2700 K strip along the low edge only.

The joinery is independent of the 144 × 204 cm *sunoko* platform. The 140 × 200 cm mattress still sits 32 cm above the floor. No bedside furniture has been added; the MITTZON desk, Mirra 2, Mac mini, ultrawide and sliding wardrobe stay in place.

**Kitchen.** Two rows of flat greige doors meet the ceiling above a sand-coloured stone splashback. A concealed 3000 K strip lights the work surface. A 20 mm honed charcoal top sets off the vertical-grain oak bases and fridge column. Facing the kitchen side of the hall storage in the same oak creates a second bookend without adding another tall cabinet. The black-glass oven fits under the hob, leaving the full fridge column free.

**Dining.** The reference’s upholstered chairs and shallow glass pendant work here; its rectangular table would take up more of the approach. This version keeps the Ø90 cm oak table and faceted concrete base, gives the four chairs curved upholstered backs, and hangs an opal disc inside a smoke-tinted glass rim.

**Fit.** Across the 380 cm wall: 60 cm wardrobe + **54 cm aisle** + 144 cm platform + 2 cm gap + 120 cm desk. A 160 cm mattress reduces the aisle to 34 cm. Centering the 140 under the window instead, with 8 cm behind it, would give 108 cm at the wardrobe. But a desk along either side wall would leave just 16 or 6 cm between its front and the bed; the seated Mirra extends about 70 cm beyond the desk front. A desk across the foot would spend 80 cm of that 108 cm dressing space. The bed stays on the solid wall so the chair and the wardrobe have separate working space. These are model dimensions, not site measurements.

**Living room.** [*Ebb*](art/ebb.svg), an original 160 × 64 cm study of tidal channels in indigo and slate blue, hangs 30 cm above the sofa back. A low concrete bridge table sits on the rush mat. At the entrance, a flush stone threshold and shoe bench mark where shoes come off without introducing a step.

## Render

Run from the project directory with Blender 5.2 (Cycles/Metal). All geometry is in [`apartment.py`](apartment.py); the two prints use the bundled textures in [`art/`](art/). No artwork download or add-on is needed.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup -P apartment.py                  # isometric
"$B" -b --factory-startup -P apartment.py -- --top         # plan
"$B" -b --factory-startup -P apartment.py -- --views --only=bedroom
```

Add `--night` for evening lighting, `--preview` for smaller stills, or `--bed=160` for the wider mattress. The final daytime joinery shot with the default bed size saves `bedroom-joinery.blend`, a full-height scene with both artworks packed inside.

The previous [modern Japanese gallery](renders/modern-japanese/) and its source (`1aafeae`) are unchanged. The earlier Japandi design and both Kyoto sizes remain in [`renders/`](renders/) at `1768073`.
