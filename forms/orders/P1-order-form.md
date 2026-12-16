# <Nation>: Form P-1, Order form, <year> <turn>

**Submitted:** <date>
**Game year:** <year>
**Turn:** <turn, e.g. Q1 / Q2 / Q3 / Q4>
**Submitted by:** <player name>
**Nation number:** <nn>

Use this form to order equipment and supplies from the nation's own industry, or to buy them from another nation. Send one P-1 per turn. Orders are paid from the per-turn budget, spread over the build time.

Rules (see `RULES.md`, Economy and Armies):
- Only equipment with a register ID in `submissions/00-equipment-register.md` can be ordered. New designs go to the Umpire on Form E-1 first.
- Each line names a plant or yard from the nation's Form I-1. Orders may not exceed that plant's output per turn.
- Costs are in the nation's own currency, using the unit cost in the register.
- Equipment arrives at the end of its build time and goes into depot stock, or to the unit named in the line. Move it into units with Form O-3.

## 1. Budget

| Item | Amount (own currency) |
| --- | --- |
| Per-turn budget this turn (yearly budget ÷ 4) |  |
| Already committed this turn by earlier orders |  |
| Available for new orders |  |
| Spent this turn by this form (total of sections 2 to 4) |  |
| Left over |  |

## 2. Equipment orders

Arms, artillery, vehicles, aircraft and warships.

| # | Register ID | Equipment | Quantity | Plant or yard (from I-1) | Unit cost | Total cost | Build time (turns) | Paid per turn | Delivery (year and turn) | Deliver to (unit ID or depot) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | | | | | |

## 3. Supply orders

Ammunition, coal and fuel oil, rations, uniforms and boots, horses and fodder, spare parts, medical stores.

| # | Item | Quantity and measure (e.g. rounds, tons, sets, head) | Supplier (plant, mine or import) | Total cost | Delivery (year and turn) | Deliver to (unit ID, port or depot) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | |

## 4. Imports

Equipment or supplies bought from another nation. The seller must confirm the sale to the Intake bot.

| # | Seller nation | Item (register ID if equipment) | Quantity | Price (own currency, and US$ reference) | Delivery (year and turn) | Route or port of entry |
| --- | --- | --- | --- | --- | --- | --- |
| None | | | | | | |

## 5. Notes

Priorities if the budget falls short, cancellations of earlier orders, or anything else the Intake bot should know.

---

## Intake check

*(Filled in by the Intake bot.)*

**Result:** ACCEPTED / PARTLY ACCEPTED / RETURNED FOR FIXES

**Accepted spend this turn:**

**Notes:**
