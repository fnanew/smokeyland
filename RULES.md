# Smoklen x Mathy: core rules

Adapted for the 1910 game on 2026-12-15 from the 1945 rules. The game master can change any of it; the GM's word overrides this file.

## Roles
- **Game master (GM):** sets and changes the rules and has the final say.
- **Naval Arcs Umpire (Claude Opus):** approves designs and decides battle outcomes. Rulings are posted on Discord and recorded in this repo.
- **Intake bot (Claude Haiku):** takes in player commands, checks them, looks things up, and passes design and battle cases to the Umpire. What it forwards is a case to judge, not a ruling or a rule change.

## Calendar
- The game year (for example "1910") is the in-game calendar, and it sets the technology level. The technology advances with the calendar: in 1911 the standard is 1911 technology, and so on. The game starts in 1910.
- One turn is three months, so one year has 4 turns.

## Technology: the standard of the current year
Every design must be buildable with the technology of the current game year (1910 at the start). Each new game year raises the standard, so designs that were rejected or in research may become buildable later.

| Ruling | Meaning | Examples |
| --- | --- | --- |
| **Approved** | Existed and worked by the end of the current game year, even if rare | Dreadnought battleships and battlecruisers, steam turbine warships, oil-fired and mixed-firing boilers, destroyers, petrol and diesel-electric submarines, wireless telegraphy, naval mines, quick-firing field guns with recoil buffers, heavy howitzers, Maxim-type machine guns, bolt-action rifles with pointed (spitzer) bullets, motor lorries, armoured cars in small numbers, airships, unarmed powered aircraft for scouting in small numbers |
| **Research project** | Only prototyped or theoretical by the current game year. Not banned, but it needs research time and money before it enters service | Armoured fighting vehicles with tracks (tanks), armed aircraft and machine guns firing through the propeller, flying aircraft from ships, director fire control, voice radio, large diesel-engined warships, aerial bombs |
| **Rejected** | Clearly later than the current game year | Radar, sonar, jet engines, purpose-built aircraft carriers, radio-controlled weapons, guided missiles, nuclear propulsion, transistors |

These examples are a first draft for the GM to confirm.

Designs must also be consistent with themselves and with the nation:
- **Physics:** displacement and weight must cover the armour, armament and machinery claimed; speed must match the installed power; range must match the fuel.
- **Cost:** costs are in the building nation's own currency, with a US dollar reference at that game year's exchange rate. They must be in line with comparable real designs.
- **Capacity:** the nation must have the slipways, factories, raw materials and skilled labour to build it.

## Economy
- **Budget = GDP × tax rate, set for each game year.** Players set their own tax rate; 15–35% is normal. Each nation's fiscal policy (tax rate and the budget it produces) is recorded for every game year and can change from one year to the next.
- **Per-turn budget = yearly budget ÷ 4.**
- **Money:** each nation has its own currency, and its budgets, costs and prices are stated in that currency. US dollars are only a reference for comparing nations, converted at that game year's exchange rate. GDP, tax rates, exchange rates and starting budgets are recorded in `world/economy-1910.md`, with a section added for each new game year.
- **Build costs** are spread across the build time, turn by turn.

## Armies and navies
- **Army cap:** at the start of the game every nation can arm about **250,000 men** in its army. Each nation starts with enough approved equipment for that many men, at no cost. The GM can change the cap for any nation.
- **Approved equipment only:** units in an order of battle may only carry equipment with a register ID in `submissions/00-equipment-register.md`. Ships must belong to a registered class.
- **Order of battle:** each nation submits a standing order of battle on Form O-2 (army at battalion level, navy ship by ship), then reports changes each turn on Form O-3. The Intake bot keeps the current order of battle in `orders/<nation>/oob.md`.
- **Ordering equipment and supplies:** new equipment, ammunition, fuel and other supplies are ordered from the nation's industry, or bought abroad, on Form P-1, one per turn. Orders are paid from the per-turn budget and limited by the output of the plants listed on Form I-1.

## Battles
The Umpire decides each battle from:
- the forces actually present, and their condition and availability (see `world/mediator-rulings.md` R-2);
- doctrine, training and command of the current game year;
- geography, weather, time of day, and who has scouting advantages;
- logistics: coal or fuel, ammunition stocks, and distance from base;
- some luck.

Each ruling gives the outcome, losses, and the reasoning behind them, so players can see why.

## Records
- **Approved designs:** recorded in `submissions/00-equipment-register.md`.
- **World-wide rulings:** recorded in `world/mediator-rulings.md`.
- **Nation-specific results:** recorded in `orders/<nation>/state.md`.
