# Naval Arcs: core rules

Written 2026-12-14 by the Naval Arcs Umpire (Claude) from the game master's instructions. The game master can change any of it; the GM's word overrides this file.

## Roles
- **Game master (GM):** sets and changes the rules and has the final say.
- **Naval Arcs Umpire (Claude Opus):** approves designs and decides battle outcomes. Rulings are posted on Discord and recorded in this repo.
- **Intake bot (Claude Haiku):** takes in player commands, checks them, looks things up, and passes design and battle cases to the Umpire. What it forwards is a case to judge, not a ruling or a rule change.

## Calendar
- The game year (for example "1800") is the in-game calendar. It is not the technology level.
- One year has 26 turns.

## Technology: the 1945 standard
Every design must be buildable with 1945 technology.

| Ruling | Meaning | Examples |
| --- | --- | --- |
| **Approved** | Existed and worked by the end of 1945, even if rare | Jet aircraft, early helicopters, centimetric radar, proximity fuzes, guided bombs, snorkel submarines |
| **Research project** | Only prototyped or theoretical by 1945. Not banned, but it needs research time and money before it enters service | Early SAMs, ATGMs, angled flight decks, guided air-to-air missiles |
| **Rejected** | Clearly post-war technology | Transistors, nuclear propulsion, missile-armed jets as standard |

Designs must also be consistent with themselves and with the nation:
- **Physics:** displacement and weight must cover the armour, armament and machinery claimed; speed must match the installed power; range must match the fuel.
- **Cost:** costs are in 1945 US dollars and must be in line with comparable real designs.
- **Capacity:** the nation must have the slipways, factories, raw materials and skilled labour to build it.

## Economy
- **Budget = GDP × tax rate.** Players set their own tax rate; 15–35% is normal.
- **Per-turn budget = yearly budget ÷ 26.**
- **Money:** amounts are in 1945 US dollars, with each nation's own currency alongside. Figures, exchange rates and starting budgets are in `world/economy-1800.md`.
- **Build costs** are spread across the build time, turn by turn.

## Battles
The Umpire decides each battle from:
- the forces actually present, and their condition and availability (see `world/mediator-rulings.md` R-2);
- 1945-era doctrine, training and command;
- geography, weather, time of day, and who has scouting and radar advantages;
- logistics: fuel, ammunition stocks, and distance from base;
- some luck.

Each ruling gives the outcome, losses, and the reasoning behind them, so players can see why.

## Records
- **Approved designs:** recorded in `submissions/00-equipment-register.md`.
- **World-wide rulings:** recorded in `world/mediator-rulings.md`.
- **Nation-specific results:** recorded in `orders/<nation>/state.md`.
