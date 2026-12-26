# After rain — kitchen peninsula and wall-hung desk

**[Walkthrough video](renders/peninsula-4/walkthrough.mp4)** (36 s) · [Gallery](renders/peninsula-4/gallery.html) · [Whole-apartment plan](renders/peninsula-4/render_topdown.png)

## Wall-hung desk, two screens and a walkthrough

![Wall-hung walnut desk with a central ultrawide, an upright screen on the left and a white and navy Soji chair](renders/peninsula-4/05_office.jpg)

[From the wardrobe side](renders/peninsula-4/06_office_side.jpg) · [Evening](renders/peninsula-4/05_office_night.jpg) · [The previous desk from the same spot](renders/standing-pov/12_office.jpg).

- **Desk:** still 120 × 80 cm at 75 cm high, in the same place, without legs. Three steel brackets carry it from the long wall and a ledger supports the window end. This is a joinery concept; have the wall backing and cantilever checked before fabrication.
- **Screens:** the 34″ ultrawide stays in the centre. A 27″ screen stands upright on its left, turned 32° toward the chair. Each hangs from its own wall arm, with both centres 115 cm above the floor.
- **Computers:** a closed 14″ MacBook Pro and a Mac mini sit under the main screen, behind the desk mat.
- **Chair:** modelled on the [Haworth Soji sold by EMU](https://www.emu.rs/proizvod/radna-stolica-soji/), with navy mesh, a white frame, a dotted seat and an aluminium base. The model is 70 × 69 × 105 cm with the seat at 49 cm, within the listed ranges.
- **Tight spot:** the desk edge is 41.5 cm from the corner of the bed platform, as before. The chair has to be tucked in to walk past.

The walkthrough is filmed from 1.75 m, the approximate eye height of a 187 cm person. It goes from the front door past the kitchen, peninsula and sofa to the terrace door, then into the bedroom and ends at the desk. Six times per second of the route, the script checks that a 40 cm wide, 187 cm tall person fits, and stops if anything is in the way.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup --python-exit-code 1 -P apartment.py -- --peninsula=4 --walk            # add --preview for one small frame per second
"$B" -b --factory-startup --python-exit-code 1 -P apartment.py -- --peninsula=4 --pov --only=05_,06_
```

Frames are kept in `renders/peninsula-4/walk/`, so an interrupted run resumes. Delete that folder after changing the model or the route.

## Counter-height kitchen peninsula (4-seat and 6-seat variants)

![Four-seat and six-seat kitchen peninsula views and plans at the same scale](renders/peninsula-4/overview.jpg)

**[4-seat vs 6-seat comparison gallery](renders/peninsula-4/gallery.html)** · [4-seat plan](renders/peninsula-4/render_kitchen_topdown.png) · [6-seat plan](renders/peninsula-6/render_kitchen_topdown.png).

The standalone round dining table is removed and the L-kitchen uses its full **2.30 × 2.40 m** plan footprint. Following the plan order along the back wall (`2.30 m`), the full-height smoked-oak fridge column sits beside the hall storage (`X = 5.14–5.74 m`), immediately followed by the **60 cm sink base** (`X = 5.74–6.34 m`, tap at `X = 6.06 m`) and the **45 cm integrated dishwasher** (`X = 6.34–6.79 m`, cracked 20° ajar, separated from the fridge by the sink) plus a `5 cm` corner filler under two equal `67.5 cm` greige upper doors. Along the north wall (`2.40 m`), the counter runs to `Y = 2.28 m` (`58 cm` corner return + `60 cm` hob/oven clear of the open dishwasher door + `50 cm` two-drawer prep bank), closed by a floor-to-ceiling **12 × 64 cm chalk-plaster divider wing wall** (`Y = 2.28–2.40 m`). On the north wall past the divider, an `18 mm` ceiling-height vertical smoked-oak panel with reeded outer boards and a slim floating winter-stem ledge anchors a **92 cm counter-height** honed sand-limestone peninsula (`80 cm` deep, `Y = 3.08–3.88 m`) with a solid smoked-oak waterfall end under matte-black cylindrical pendants. Curved oat-linen counter stools (`64 cm` seat) sit on a **6 mm low-pile flatweave wool-sisal rug** (`Y = 2.52–4.44 m`, `33.5 cm` past tucked rear stool legs on both sides) protecting the oak floor.

- **4-seater (`--peninsula=4`):** `140 × 80 cm` slab on a `164 × 192 cm` flatweave rug, 3 pendants (`60 cm` stool pitch). Leaves **214 cm** to the TV console (`88 cm` clear of the hall-storage line), **68 cm** to the `2.40 m` divider wall (`246 cm` open kitchen behind the outer stools) and **91 cm** to the sofa arm (`60 cm` past tucked stools).
- **6-seater (`--peninsula=6`):** `192 × 80 cm` slab on a `216 × 192 cm` flatweave rug, 4 pendants (`58 cm` stool pitch). Leaves **162 cm** to the TV console (`36 cm` clear of the hall-storage line), with the same **68 cm** divider-wall clearance and **91 cm** sofa clearance.

Use `--peninsula=4` or `--peninsula=6` with `--pov` (add `--night` for evening lighting) or `--top` (whole-apartment and kitchen plans). Both flags compose with the bedroom office options. Outputs go to `renders/peninsula-4/` and `renders/peninsula-6/`; the daytime standing runs save `peninsula-4.blend` and `peninsula-6.blend`.

## Previous option: 120 × 80 cm L-return desk

![Straight and L-shaped desk plans at the same scale, with a standing view of the return](renders/l-return/overview.jpg)

**[L-shaped workstation gallery](renders/l-return/gallery.html)** · [Working plan](renders/l-return/render_bedroom_topdown.png) · [Chair parked](renders/l-return/render_bedroom_topdown_off_duty.png).

The wardrobe still runs along the bedroom entry wall. A legless 120 × 80 cm walnut desk runs along the perpendicular left wall, with a shallow walnut ledge joining the two at desk height. The 120 cm length starts 58 cm behind the wardrobe front and ends 62 cm beyond it. The wall-mounted 34″ screen, oak panels, six shirt cubbies and woven blind turn with the workstation; the window lights the screen from the side. The chair pocket leaves about 80 cm for full-depth clothes storage, versus 124 cm in the straight compact layout. Bed, window corner and living room are unchanged.

The outside desk corner is about 47 cm from the bed platform even with the chair parked. The straight 100 × 60 option instead leaves about 58 cm to the chair in use, or 83 cm to the desk when parked. These are modeled furniture-to-furniture distances, not guaranteed clearance around a person.

Use `--l-return --top` for both plans or `--l-return --pov` for the standing views. Add `--off-duty` to park the Mirra and lower the monitor blind, or `--night` for evening lighting. Files go to `renders/l-return/`; the daytime standing run saves `l-return.blend`. Supports are a joinery concept; have the wall backing and cantilever checked before fabrication.

## Previous option: 100 × 60 cm straight desk

![Previous and current bedroom plans at the same scale, with the smaller fitted desk shown at eye level](renders/compact-desk/overview.jpg)

**[Updated bedroom plan](renders/compact-desk/render_bedroom_topdown.png)** · [Whole-apartment plan](renders/compact-desk/render_topdown.png) · [Day and night gallery](renders/compact-desk/gallery.html).

The additional window-side wardrobe is gone. The legless walnut work surface is now **100 cm wide × 60 cm deep**, including the rear cable strip, at the same 75 cm height. It is cut to fit the narrower opening without side fillers. The adjacent clothes bay gets the reclaimed width, and all six shirt cubbies remain above the desk. The 34″ screen uses the existing wall arm in a more folded position; the Mac mini and input devices are still full size.

The desk projects 4 cm beyond the main wardrobe instead of 24 cm. In the illustrated working position, the nearest chair-to-bed distance is about 58 cm (previously 49 cm). With the chair tucked in, the nearest desk corner is about 83 cm from the bed (previously 60.5 cm). These are modeled furniture-to-furniture distances, not a clear width around an occupant. The 160 × 200 cm bed, round dining table and living room have not moved.

Run `--compact-desk --top` for both plans or `--compact-desk --pov` for the standing views. Add `--off-duty --only=01_` or `--night --only=01_` to the standing command for the closed or evening view. The daytime standing run saves `compact-desk.blend`; images go to `renders/compact-desk/`.

## Previous option: second wardrobe opposite the desk

![Bedroom plan, closed wardrobe and open hanging bay](renders/window-wardrobe/overview.jpg)

**[New wardrobe gallery](renders/window-wardrobe/gallery.html)** · [Bedroom from above](renders/window-wardrobe/render_bedroom_topdown.png) · [Doors open](renders/window-wardrobe/render_bedroom_topdown_open.png).

A 60 × 60 cm, ceiling-height cabinet faces the fitted desk from the solid pier beside the west window. Chalk-coloured fronts open against the side wall; inside are a 56.4 cm rail, a low shelf and two upper compartments. The cabinet stops 20.5 cm before the window opening. The turn from its closed corner to the bed platform is about 62 cm; the existing tighter spot beside the working chair remains separate. The 160 cm bed, desk wall, first wardrobe and living room are unchanged. Confirm the sash swing and blind controls on site before ordering.

Use `--window-wardrobe --top` for the whole-apartment and bedroom plans, or `--window-wardrobe --pov` for the standing views. Add `--wardrobe-open` to open the two leaves against the wall. Outputs go to `renders/window-wardrobe/`; the default daytime standing view saves `window-wardrobe.blend`.

## Previous option: fitted wardrobe desk with no window-side cabinet

![Integrated wardrobe desk, with the original and revised versions from the same angle](renders/fitted-office/overview.jpg)

**[Open the fitted-office gallery](renders/fitted-office/gallery.html)** · [Wall-arm detail](renders/fitted-office/03_arm_detail.jpg) · [Blind down](renders/fitted-office/01_wardrobe_office_off_duty.jpg).

The 120 × 80 cm walnut work surface is fixed to the wardrobe at 75 cm, with side and rear supports and no floor legs. The screen hangs from a wall arm, leaving the space below it usable. Six shallow cubbies above the monitor take folded shirts and lift-out boxes without sacrificing hanging space. Both the shelves and screen fit behind the woven blind in the illustrated position. Bed, chair and living-room furniture stay where they were.

Use `--fitted-office --pov` for the working views; add `--off-duty --only=01_` for the closed elevation or `--night --only=01_` for evening lighting. Files go to `renders/fitted-office/`; the default daytime run saves `fitted-office.blend`. This is a fixed-height joinery concept, not a load-rated installation drawing.

## Previous option: wardrobe office with freestanding desk

![The open and screened wardrobe office beside the bed](renders/wardrobe-office/overview.jpg)

**[Open the wardrobe-office gallery](renders/wardrobe-office/gallery.html)** · [Working plan](renders/wardrobe-office/render_topdown.png) · [Chair parked](renders/wardrobe-office/render_topdown_off_duty.png) · [Whole-apartment cutaway](renders/wardrobe-office/render_isometric.png).

The 230 × 60 cm bedroom built-in has a 124 cm clear workstation niche at its blind end and a 100 cm clothes bay by the door. The 120 × 80 cm desk projects 24 cm past the wardrobe. A woven roller screen hides the monitor, not the desktop or chair. The two remaining 49 cm clothes compartments provide long and double short hanging, with seasonal storage above both the desk and wardrobe. This replaces the original drawer bank. There is no desk in the living room and all four dining chairs are back.

The 160 × 200 cm bed keeps its head against the living-room partition. In the model the platform is 84.5 cm from the wardrobe and 60.5 cm from the radiator. The turn around the foot is roughly 49 cm wide at the chair in its pictured working position, or 60.5 cm at the desk corner once the chair is tucked in. These are geometry measurements, not guaranteed clearance around a person.

Add `--wardrobe-office` to `--pov`, `--top` or the default isometric command below. Add `--off-duty` to park the chair and lower the blind; for example, `--wardrobe-office --pov --off-duty --only=01_` gives the matched closed elevation. Outputs stay in `renders/wardrobe-office/`; the daytime working views save `wardrobe-office.blend`. Neither previous option is overwritten.

## Previous option: living-room office

![Living-room office between the corner sofa and the fridge](renders/living-office/01_living_office.jpg)

**[Open the comparison gallery](renders/living-office/gallery.html)** · [Overview](renders/living-office/overview.jpg) · [Furniture plan](renders/living-office/render_topdown.png) · [Isometric cutaway](renders/living-office/render_isometric.png).

The 120 × 80 cm MITTZON, ultrawide, Mac mini, Mirra and full-height oak bay move to the sofa wall. The dining table stays in place with two opposite chairs; the route to the terrace stays on the TV side. The floor lamp moves to the former bedroom office corner. Sliding the 160 cm bed and its headwall 18.5 cm toward the window leaves 72.5 cm to both the wardrobe and the radiator, and 123.5 cm at the foot. These are clearances in the model.

Add `--living-office` to `--pov`, `--top` or the default isometric command below to reproduce this option. Its images go to `renders/living-office/` and its default daytime standing views save `living-office.blend`. Omitting the flag keeps the bedroom office and its existing outputs.

## Previous option: opposite-wall bedroom with window desk

![Low 160 cm bed with the frameless landscape on a ceiling-height oak headwall](renders/bed-opposite-wall/render_bedroom_joinery.png)

The bed is back toward the wardrobe, turned 180°: the pillows now meet the partition shared with the living room and the foot points toward the old headboard wall. The desk returns to the window end of that old wall, away from the radiator. Compare the [previous window-side bed](renders/bed-at-window/render_bedroom_joinery.png) and its [plan](renders/bed-at-window/render_topdown.png).

**[Standing tour: all 16 day/night pairs](renders/standing-pov/gallery.html)** · [Daylight contact sheet](renders/standing-pov/standing-overview.jpg) · [Chair and bed corner, full size](renders/standing-pov/12_office.jpg). Open the gallery locally to browse the entrance, laundry, bathroom, living/dining room, kitchen, bedroom/office and terrace. The paired cameras stand at an estimated **1.75 m eye height above the finished floor**, not at the top of a person's head. Each uses the same 32 mm lens on a 36 mm-wide sensor (59° horizontal field). The outside is an abstract sky, not a reconstruction of the neighbourhood.

| View | Afternoon | Night |
|---|---|---|
| Full-height headwall, face-on | [Day](renders/bed-opposite-wall/render_bedroom_joinery.png) | [Night](renders/bed-opposite-wall/render_bedroom_joinery_night.png) |
| Bed and west window | [Day](renders/bed-opposite-wall/render_bedroom.png) | [Night](renders/bed-opposite-wall/render_bedroom_night.png) |
| Desk from the entry aisle | [Day](renders/bed-opposite-wall/render_bedroom_office.png) | [Night](renders/bed-opposite-wall/render_bedroom_office_night.png) |
| Isometric cutaway | [Day](renders/bed-opposite-wall/render_isometric.png) | [Night](renders/bed-opposite-wall/render_isometric_night.png) |
| Plan | [Day](renders/bed-opposite-wall/render_topdown.png) | [Night](renders/bed-opposite-wall/render_topdown_night.png) |
| Across the table | [Day](renders/two-tone-kitchen/render_dining.png) | [Night](renders/two-tone-kitchen/render_dining_night.png) |
| Kitchen detail | [Day](renders/two-tone-kitchen/render_kitchen.png) | [Night](renders/two-tone-kitchen/render_kitchen_night.png) |

**Bedroom.** The 160 × 200 cm mattress stays on its low 164 × 204 cm *sunoko*. Nine vertical oak boards form a 175.5 cm wide, **2.85 m high** headwall. The six boards behind the desk use the same grain, recessed joints and ribbing. [*After rain*](art/after-rain.svg) stays frameless, just clear of the oak. The two reading lamps move with the pillows; concealed light washes the plaster at the sides of the headwall instead of breaking it with a horizontal strip.

**Fit.** From the entry end to the window wall: **60 cm wardrobe + 54 cm dressing aisle + 164 cm platform + 102 cm window-side space = 380 cm**. The radiator projects into that last space, leaving 91 cm to its front. The 54 cm aisle is tight, so the drawers go in the wardrobe bay beyond the foot rather than opening toward the bed.

**Office.** The 120 × 80 cm MITTZON, ultrawide and Mirra 2 occupy the opposite corner, with the west light to the side of the screen. The bed foot is 123.5 cm from the opposite wall, but the desk uses part of that depth at the window end. The working chair clears the platform without overlapping it; it needs to roll aside for someone to pass the window-side foot corner. The wall-to-wall dimensions do not represent a clear passage behind an occupied chair.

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

Add `--night` for evening lighting, `--preview` for smaller stills, or `--bed=140` for a narrower mattress in the same arrangement. The final daytime joinery shot with the default 160 cm bed saves `bed-opposite-wall.blend`, a full-height scene with both artworks packed inside.

For the standing tour:

```sh
"$B" -b --factory-startup --python-exit-code 1 -P apartment.py -- --pov
"$B" -b --factory-startup --python-exit-code 1 -P apartment.py -- --pov --night
open renders/standing-pov/gallery.html
```

The 2160 × 1440 JPEGs share the same 16 checked standing positions, with full walls and ceilings. The default day run saves `standing-pov.blend`: frames 1–16 select the 16 still cameras in gallery order. To calibrate, measure from the floor to the centre of your eyes in your usual indoor posture. For example, `--pov --eye-height=1.73 --only=office` renders just that view at 1.73 m without replacing the default image.

The previous [modern Japanese gallery](renders/modern-japanese/) and its source (`1aafeae`) are unchanged. The earlier Japandi design and both Kyoto sizes remain in [`renders/`](renders/) at `1768073`.
