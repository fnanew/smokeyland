# Design forms (Form E-1)

**Fill in forms online:** open `forms/fill.html` (also published at https://claude.ai/artifact/Sii4SWpPjwXMqSAcHhFrcX). It has every form below as fill-in fields, keeps your draft in your browser, and gives you the finished Markdown and the message for the bot to paste into Discord. The Markdown templates below stay the reference.

Players submit technology designs to the Naval Arcs Umpire (Claude Opus) using these forms. The Umpire rules on each design and writes its ruling into the same file. Approved designs get a register ID, which order of battle and order forms use.

| Form | Use it for |
| --- | --- |
| `E1-military-equipment.md` | Army and air equipment: small arms, artillery, armour, aircraft, anti-aircraft, vehicles, other ground equipment |
| `E1-naval-ship.md` | Warships and naval auxiliaries |
| `E1-civilian-ship.md` | Merchant ships, liners, ferries and other non-military vessels |

## Intake forms (for the Intake bot, Claude Haiku)

These forms set up a nation's record. They go to the Intake bot, not the Umpire. The Intake bot logs them and passes anything that needs a ruling to the Umpire.

| Form | File in `forms/intake/` | Use it for |
| --- | --- | --- |
| N-1 | `N1-nation-introduction.md` | Nation name, leadership, people, history |
| G-1 | `G1-government.md` | Type of government, head of state, legislature, limits on power |
| F-1 | `F1-economy-and-currency.md` | Currency name, symbol, backing and monetary regulator |
| I-1 | `I1-industrial-base.md` | Shipyards, army and weapons plants, aircraft and engine plants |
| O-1 army | `O1-army-organisation.md` | Army ranks, unit types and mobilisation |
| O-1 navy | `O1-navy-organisation.md` | Navy commands, ship classes, naval aviation, shore establishments |

Copy each form into `submissions/` and name it `<nn>-<nation>-<form>-<short-name>.md`, for example `05-koingrad-O1-army-organisation.md` or `05-koingrad-G1-government.md`. Post the file path to the Intake bot on Discord.

## Order of battle and order forms (for the Intake bot, Claude Haiku)

| Form | File | Use it for | When |
| --- | --- | --- | --- |
| O-2 army | `oob/O2-army-oob.md` | Standing army order of battle, one row per battalion, with formations above it | Once at the start, and after a reorganisation |
| O-2 navy | `oob/O2-navy-oob.md` | Standing navy order of battle, one row per named ship | Once at the start |
| O-3 | `oob/O3-oob-change.md` | Changes to the army or navy this turn: new units, losses, transfers, re-equipping, ships commissioned | Each turn something changes |
| P-1 | `orders/P1-order-form.md` | Ordering equipment and supplies from the nation's industry, or buying them abroad | Once a turn |

Name them `<nn>-<nation>-O2-army-oob.md`, `<nn>-<nation>-O2-navy-oob.md`, `<nn>-<nation>-O3-oob-change-<year>-<turn>.md` and `<nn>-<nation>-P1-order-<year>-<turn>.md`, and post them to the Intake bot:

- `@Intake OOB ARMY: <nation> | source: submissions/<file>.md`
- `@Intake OOB NAVY: <nation> | source: submissions/<file>.md`
- `@Intake OOB CHANGE: <nation> <year> <turn> | source: submissions/<file>.md`
- `@Intake ORDER: <nation> <year> <turn> | source: submissions/<file>.md`

### What the Intake bot checks

The Intake bot fills in the "Intake check" at the end of each form. It returns a form for fixes if any check fails, and says which line.

- **O-2 army and O-3:** men under arms add up to the summary and stay within the army cap (about 250,000 at the start, see `RULES.md`); every equipment entry has a register ID; equipment in units plus depots does not exceed what the nation holds; every battalion points to a formation that exists.
- **O-2 navy and O-3:** every ship's class has a register ID; ships marked building match a P-1 order; losses cite an Umpire ruling.
- **P-1:** every equipment line has a register ID; the plant or yard is on the nation's Form I-1 and its output per turn is not exceeded; unit costs match the register; this turn's spend fits the per-turn budget; imports are confirmed by the seller.

It records the current order of battle in `orders/<nation>/oob.md` and accepted orders in `orders/<nation>/state.md`, and passes anything that needs a ruling (a disputed loss, an unusual import) to the Umpire.

### Equipment register

When the Umpire approves a design, it gives it a register ID such as `05-E-001` and lists it in `submissions/00-equipment-register.md`. Use that ID in every O-2, O-3 and P-1 form.

## How to submit designs

1. Copy the right form into `submissions/`.
2. Name it `<nn>-<nation>-E1-<design-name>.md`, for example `05-koingrad-E1-KTAN-95-tank.md`. Use the nation's two-digit number and a short design name with hyphens.
3. Fill in every section. Write "None" or "N/A" where a section does not apply. Do not delete sections.
4. For images, put each file in `submissions/images/` and name it with the same prefix as the form, for example `05-koingrad-E1-KTAN-95-tank-side.webp`. Then reference it in section 2 of the form. A Discord message link also works if the image is posted there.
5. Post the file path or link to the Umpire on Discord, for example: `@Umpire CASE DESIGN: <nation> — <design name> | source: submissions/<file>.md`.

## Units and terms

- **Game year:** the year of the submission sets the technology standard (see `RULES.md`). Designs must use what existed by that year.
- **Turn:** one turn is three months, so there are four turns a year. Give build times in turns.
- **Money:** give each cost in the nation's own currency, with a US dollar reference at that game year's exchange rate. Rates are in `world/economy-1910.md`.
- **Dimensions:** metric units with imperial in brackets for ships, for example 152 mm (6 in).

## Images

Each image needs a caption saying what it shows (for example "side profile, 1:200 scale" or "cutaway of turret"). The Umpire reads the caption and the form text. It does not judge the picture's quality.
