# Task 3 - Pokemon Battle Arena

This project implements Task 3 as a SQLite-backed Streamlit app. It covers the assignment end to end: CSV import into SQLite, a playable battle system, SQL-backed cheat codes, and SQL-based Pokemon analysis.

## Stack

- Python 3
- Streamlit
- SQLite via `sqlite3`

## Key implementation rules

- All Pokemon stats are loaded from `Pokemon.csv` into SQLite.
- Battle state is persisted in SQLite so an unfinished battle can be resumed.
- Type effectiveness is stored in SQLite and queried during damage calculation.
- Cheats are activated from recorded key input and applied through real SQL writes.
- The move system is intentionally simple, but isolated so it can be extended later.
- The UI is implemented in `streamlit_app.py` and reuses the existing database and battle engine modules.
- PvP shows Player 1 and Player 2 selectors, while PvAI chooses the AI team randomly from the database.
- The home screen lists all active battles, not only the latest one.
- Cheats are hidden behind a real keyboard `Control` overlay trigger in the battle view, with no visible on-page instructions.
- The battle view keeps HP visible relative to each Pokemon's true max HP, while Attack and Defense bars are scaled against `999`; extra stats stay behind a per-Pokemon toggle.
- Pokemon picker labels include aligned stat summaries so selection is easier.

## Schema choices

- `pokemon_catalog`: imported dataset rows with battle stats.
- `type_effectiveness`: official attacking-type vs defending-type multipliers.
- `game_settings`: gameplay constants stored in SQL instead of code-only values.
- `move_templates`: simple move definitions for the current battle system.
- `battles`: overall battle state, status, turn number, and current side to act.
- `battle_sides`: display names and controller types for each side.
- `battle_pokemon`: copied battle-time Pokemon state including current HP and buffs.
- `battle_actions`: persisted per-turn actions.
- `battle_log`: turn-by-turn event log, including cheats.
- `input_history`: recorded key presses for cheat detection.
- `image_cache`: persistent local sprite cache metadata.

## Battle formula

Current turn order is determined from the active Pokemon `Speed` values stored in SQL.

Current damage uses a simplified Pokemon-style formula documented here:

```text
base_damage = (((2 * level / 5) + 2) * power * attack_stat / defense_stat) / 50 + 2
final_damage = base_damage * type_effectiveness * stab * critical_multiplier
```

- `level`, `power`, `critical_multiplier`, `stab`, and minimum damage come from SQL-backed settings and move tables.
- `attack_stat` and `defense_stat` come from the active Pokemon rows in `battle_pokemon`.
- `type_effectiveness` comes from the SQL type chart.
- Physical moves use `Attack` vs `Defense`.
- Special moves use `Sp. Atk` vs `Sp. Def`.

## Cheat audit

The home page includes a SQL-backed cheat audit section that reports:

- suspicious battle Pokemon with impossible stats or custom inserted rows
- recent cheat log events from completed or active battles

This demonstrates post-battle SQL auditing of cheat usage.

## Official Task 3 coverage

### Task 3.1

- Dataset is loaded into SQLite with the requested stat columns.
- Additional tables were added for type effectiveness, battle state, logs, actions, key input, and image caching.
- Schema choices are documented in this file and in `IMPLEMENTATION_PLAN.md`.

### Task 3.2

- Team selection supports 1 to 3 Pokemon per side from the database.
- Battle mechanics use DB-backed stats, DB-backed settings, and DB-backed type effectiveness.
- Battle log records attacks, damage, crits, effectiveness, fainting, switching, cheats, and winners.
- Win condition is all Pokemon on one side fainting.
- Both PvP and PvAI are implemented.

### Task 3.3

- Cheats use SQL writes through `INSERT`, `UPDATE`, and `DELETE`.
- Implemented cheats include Konami Code, `CHEATSHEET`, `MEMEBIGBOY`, `LEGENDARY`, `TYPEBOOST<type>`, `IDDQD`, `POWEROVERWHELMING`, and `ROSEBUD`.
- Cheat usage is written to the battle log and visible in the SQL-backed audit section.

### Task 3.4

- The home page shows SQL-backed insights for strongest primary type, weakest legendary, and strongest generation average.

## Run

```bash
streamlit run streamlit_app.py
```

Or:

```bash
python3 app.py
```

Then open the local Streamlit URL printed in the terminal.

## Deployment

The app has been prepared for **Streamlit Cloud**.

Deployment steps:

1. Push this project to GitHub.
2. In Streamlit Cloud, create a new app from that repository.
3. Set the entrypoint to `streamlit_app.py`.

See `DEPLOYMENT.md` for the deployment notes and hosting caveats.

## Documentation map

- `PROJECT_SUMMARY.md`: full explanation of what was built, how it works, challenges, and requirement coverage
- `DEPLOYMENT.md`: Streamlit Cloud deployment steps and limitations
- `IMPLEMENTATION_PLAN.md`: implementation record and architecture notes
- `PROGRESS.md`: validation notes and change history

## Main files

- `streamlit_app.py`: Streamlit UI
- `app.py`: convenience launcher for Streamlit
- `task3_db.py`: schema creation, CSV import, seed data, and database queries
- `battle_engine.py`: battle resolution, AI choice, cheat handling, and battle logging
- `image_cache.py`: persistent local sprite caching
- `IMPLEMENTATION_PLAN.md`: agreed scope and minimal plan
- `PROGRESS.md`: implementation progress notes

## Cleanup note

The old Flask-era templates and browser scripts were removed during cleanup because the current app is fully Streamlit-based.
