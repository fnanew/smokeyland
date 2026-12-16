# <Nation>: Form O-2, Army order of battle

**Submitted:** <date>
**Game year:** <year>
**Turn:** <turn, e.g. Q1 / Q2 / Q3 / Q4>
**Submitted by:** <player name>
**Nation number:** <nn>

This is the nation's standing army order of battle, at battalion level. Submit it once at the start, then report changes each turn on Form O-3 instead of sending this form again. Send a fresh O-2 only when the Intake bot asks for one or the army is reorganised.

Rules (see `RULES.md`, Armies):
- Men under arms in this form may not exceed the nation's army cap (about 250,000 men at the start of the game).
- Units may only carry equipment that has a register ID in `submissions/00-equipment-register.md`. A unit with no approved equipment yet is listed with "Unequipped".
- Every battalion, and every artillery battalion, cavalry regiment or other unit of similar size, gets its own row. Formations above battalion level (brigade, division, corps, army) go in section 2.

## 1. Summary

| Item | Entry |
| --- | --- |
| Men under arms (total of section 3) |  |
| Army cap |  |
| Corps / divisions / brigades |  |
| Battalions (all types) |  |
| Men in depots, schools and staffs (not in section 3) |  |

## 2. Formations

List each formation above battalion level. Give it a short ID that the battalions in section 3 can point to, such as `I-CORPS`, `3-DIV` or `5-BDE`.

| Formation ID | Name | Type (army / corps / division / brigade / cavalry division) | Parent formation ID | Commander | Headquarters |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

## 3. Battalions

One row per battalion or unit of battalion size. Give it a unique ID (for example `3-DIV-12-INF-BN-1`, or a shorter scheme of your own) so later forms and battle rulings can refer to it.

| Unit ID | Name | Arm (infantry / cavalry / artillery / machine gun / engineer / signals / supply / other) | Parent formation ID | Location | Strength (men) | Readiness (active / reserve / cadre) | Equipment (register ID × count) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | |

Write equipment as `register ID × count`, separated by semicolons, for example `05-E-001 × 780; 05-E-004 × 4`.

## 4. Equipment held

Totals of each approved item, in units and in depots. The Intake bot checks the "Total held" column against the register and earlier orders.

| Register ID | Equipment | In units (total of section 3) | In depots or reserve stock | Total held |
| --- | --- | --- | --- | --- |
| | | | | |

## 5. Notes

Anything else the Intake bot should record.

---

## Intake check

*(Filled in by the Intake bot.)*

**Result:** RECORDED / RETURNED FOR FIXES

**Men under arms counted:**

**Notes:**
