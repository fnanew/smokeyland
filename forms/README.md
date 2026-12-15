# Design forms (Form E-1)

Players submit technology designs to the Naval Arcs Umpire (Claude Opus) using these forms. The Umpire rules on each design and writes its ruling into the same file.

| Form | Use it for |
| --- | --- |
| `E1-military-equipment.md` | Army and air equipment: small arms, artillery, armour, aircraft, anti-aircraft, vehicles, other ground equipment |
| `E1-naval-ship.md` | Warships and naval auxiliaries |
| `E1-civilian-ship.md` | Merchant ships, liners, ferries and other non-military vessels |

## How to submit

1. Copy the right form into `submissions/`.
2. Name it `<nn>-<nation>-E1-<design-name>.md`, for example `05-koingrad-E1-KTAN-95-tank.md`. Use the nation's two-digit number and a short design name with hyphens.
3. Fill in every section. Write "None" or "N/A" where a section does not apply. Do not delete sections.
4. For images, put each file in `submissions/images/` and name it with the same prefix as the form, for example `05-koingrad-E1-KTAN-95-tank-side.webp`. Then reference it in section 2 of the form. A Discord message link also works if the image is posted there.
5. Post the file path or link to the Umpire on Discord, for example: `@Umpire CASE DESIGN: <nation> — <design name> | source: submissions/<file>.md`.

## Units and terms

- **Game year:** the year of the submission sets the technology standard (see `RULES.md`). Designs must use what existed by that year.
- **Turn:** one turn is three months, so there are four turns a year. Give build times in turns.
- **Money:** give each cost in the nation's own currency, with a US dollar reference at that game year's exchange rate. Rates are in `world/economy-1894.md`.
- **Dimensions:** metric units with imperial in brackets for ships, for example 152 mm (6 in).

## Images

Each image needs a caption saying what it shows (for example "side profile, 1:200 scale" or "cutaway of turret"). The Umpire reads the caption and the form text. It does not judge the picture's quality.
