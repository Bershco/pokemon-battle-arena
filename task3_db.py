import csv
import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "task3.sqlite3"
CSV_PATH = BASE_DIR / "Pokemon.csv"

TYPE_CHART = {
    "Normal": {"Rock": 0.5, "Ghost": 0.0, "Steel": 0.5},
    "Fire": {
        "Fire": 0.5,
        "Water": 0.5,
        "Grass": 2.0,
        "Ice": 2.0,
        "Bug": 2.0,
        "Rock": 0.5,
        "Dragon": 0.5,
        "Steel": 2.0,
    },
    "Water": {
        "Fire": 2.0,
        "Water": 0.5,
        "Grass": 0.5,
        "Ground": 2.0,
        "Rock": 2.0,
        "Dragon": 0.5,
    },
    "Electric": {
        "Water": 2.0,
        "Electric": 0.5,
        "Grass": 0.5,
        "Ground": 0.0,
        "Flying": 2.0,
        "Dragon": 0.5,
    },
    "Grass": {
        "Fire": 0.5,
        "Water": 2.0,
        "Grass": 0.5,
        "Poison": 0.5,
        "Ground": 2.0,
        "Flying": 0.5,
        "Bug": 0.5,
        "Rock": 2.0,
        "Dragon": 0.5,
        "Steel": 0.5,
    },
    "Ice": {
        "Fire": 0.5,
        "Water": 0.5,
        "Grass": 2.0,
        "Ice": 0.5,
        "Ground": 2.0,
        "Flying": 2.0,
        "Dragon": 2.0,
        "Steel": 0.5,
    },
    "Fighting": {
        "Normal": 2.0,
        "Ice": 2.0,
        "Poison": 0.5,
        "Flying": 0.5,
        "Psychic": 0.5,
        "Bug": 0.5,
        "Rock": 2.0,
        "Ghost": 0.0,
        "Dark": 2.0,
        "Steel": 2.0,
        "Fairy": 0.5,
    },
    "Poison": {
        "Grass": 2.0,
        "Poison": 0.5,
        "Ground": 0.5,
        "Rock": 0.5,
        "Ghost": 0.5,
        "Steel": 0.0,
        "Fairy": 2.0,
    },
    "Ground": {
        "Fire": 2.0,
        "Electric": 2.0,
        "Grass": 0.5,
        "Poison": 2.0,
        "Flying": 0.0,
        "Bug": 0.5,
        "Rock": 2.0,
        "Steel": 2.0,
    },
    "Flying": {
        "Electric": 0.5,
        "Grass": 2.0,
        "Fighting": 2.0,
        "Bug": 2.0,
        "Rock": 0.5,
        "Steel": 0.5,
    },
    "Psychic": {
        "Fighting": 2.0,
        "Poison": 2.0,
        "Psychic": 0.5,
        "Dark": 0.0,
        "Steel": 0.5,
    },
    "Bug": {
        "Fire": 0.5,
        "Grass": 2.0,
        "Fighting": 0.5,
        "Poison": 0.5,
        "Flying": 0.5,
        "Psychic": 2.0,
        "Ghost": 0.5,
        "Dark": 2.0,
        "Steel": 0.5,
        "Fairy": 0.5,
    },
    "Rock": {
        "Fire": 2.0,
        "Ice": 2.0,
        "Fighting": 0.5,
        "Ground": 0.5,
        "Flying": 2.0,
        "Bug": 2.0,
        "Steel": 0.5,
    },
    "Ghost": {
        "Normal": 0.0,
        "Psychic": 2.0,
        "Ghost": 2.0,
        "Dark": 0.5,
    },
    "Dragon": {
        "Dragon": 2.0,
        "Steel": 0.5,
        "Fairy": 0.0,
    },
    "Dark": {
        "Fighting": 0.5,
        "Psychic": 2.0,
        "Ghost": 2.0,
        "Dark": 0.5,
        "Fairy": 0.5,
    },
    "Steel": {
        "Fire": 0.5,
        "Water": 0.5,
        "Electric": 0.5,
        "Ice": 2.0,
        "Rock": 2.0,
        "Steel": 0.5,
        "Fairy": 2.0,
    },
    "Fairy": {
        "Fire": 0.5,
        "Fighting": 2.0,
        "Poison": 0.5,
        "Dragon": 2.0,
        "Dark": 2.0,
        "Steel": 0.5,
    },
}

GAME_SETTINGS = {
    "battle_level": "50",
    "critical_multiplier": "1.5",
    "same_type_attack_bonus": "1.5",
    "minimum_damage": "1",
    "base_crit_rate": "0.0625",
    "physical_move_power": "55",
    "special_move_power": "60",
    "meme_hp_multiplier": "2.0",
    "legendary_stat_value": "999",
    "legendary_name": "Pikachu",
    "god_mode_defense_multiplier": "3.0",
    "power_overwhelming_attack_multiplier": "3.0",
    "power_overwhelming_crit_rate": "1.0",
    "full_restore_hp_ratio": "1.0",
    "type_boost_multiplier": "2.0",
}

MOVE_TEMPLATES = [
    (
        "PRIMARY_STRIKE",
        "Primary Strike",
        "physical",
        1,
        "physical_move_power",
        0.0,
        "A straightforward physical hit using the first type.",
    ),
    (
        "ELEMENT_BURST",
        "Element Burst",
        "special",
        2,
        "special_move_power",
        0.05,
        "A stronger special move using the second type when available.",
    ),
]


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    with get_connection() as connection:
        _create_schema(connection)
        _migrate_schema(connection)
        _seed_game_settings(connection)
        _seed_move_templates(connection)
        _import_pokemon_catalog(connection)
        _seed_type_effectiveness(connection)


def _create_schema(connection):
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS pokemon_catalog (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            csv_row_number INTEGER NOT NULL UNIQUE,
            pokedex_number INTEGER NOT NULL,
            name TEXT NOT NULL UNIQUE,
            type1 TEXT NOT NULL,
            type2 TEXT,
            total INTEGER NOT NULL,
            hp INTEGER NOT NULL,
            attack INTEGER NOT NULL,
            defense INTEGER NOT NULL,
            sp_attack INTEGER NOT NULL,
            sp_defense INTEGER NOT NULL,
            speed INTEGER NOT NULL,
            generation INTEGER NOT NULL,
            legendary INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS game_settings (
            setting_key TEXT PRIMARY KEY,
            setting_value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS move_templates (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            stat_mode TEXT NOT NULL,
            preferred_type_slot INTEGER NOT NULL,
            power_setting_key TEXT NOT NULL,
            crit_bonus REAL NOT NULL,
            description TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS type_effectiveness (
            attacking_type TEXT NOT NULL,
            defending_type TEXT NOT NULL,
            multiplier REAL NOT NULL,
            PRIMARY KEY (attacking_type, defending_type)
        );

        CREATE TABLE IF NOT EXISTS battles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mode TEXT NOT NULL,
            team_size INTEGER NOT NULL,
            status TEXT NOT NULL,
            current_turn INTEGER NOT NULL DEFAULT 1,
            pending_side TEXT NOT NULL DEFAULT 'left',
            winner_side TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS battle_sides (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            battle_id INTEGER NOT NULL,
            side_key TEXT NOT NULL,
            display_name TEXT NOT NULL,
            controller_type TEXT NOT NULL,
            UNIQUE (battle_id, side_key),
            FOREIGN KEY (battle_id) REFERENCES battles(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS battle_pokemon (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            battle_id INTEGER NOT NULL,
            side_key TEXT NOT NULL,
            slot_index INTEGER NOT NULL,
            pokemon_catalog_id INTEGER,
            source_name TEXT NOT NULL,
            type1 TEXT NOT NULL,
            type2 TEXT,
            current_hp INTEGER NOT NULL,
            max_hp INTEGER NOT NULL,
            attack INTEGER NOT NULL,
            defense INTEGER NOT NULL,
            sp_attack INTEGER NOT NULL,
            sp_defense INTEGER NOT NULL,
            speed INTEGER NOT NULL,
            crit_rate REAL NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 0,
            is_fainted INTEGER NOT NULL DEFAULT 0,
            is_custom INTEGER NOT NULL DEFAULT 0,
            image_path TEXT,
            UNIQUE (battle_id, side_key, slot_index),
            FOREIGN KEY (battle_id) REFERENCES battles(id) ON DELETE CASCADE,
            FOREIGN KEY (pokemon_catalog_id) REFERENCES pokemon_catalog(id)
        );

        CREATE TABLE IF NOT EXISTS battle_actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            battle_id INTEGER NOT NULL,
            turn_number INTEGER NOT NULL,
            side_key TEXT NOT NULL,
            action_type TEXT NOT NULL,
            move_code TEXT,
            submitted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            resolved_at TEXT,
            UNIQUE (battle_id, turn_number, side_key),
            FOREIGN KEY (battle_id) REFERENCES battles(id) ON DELETE CASCADE,
            FOREIGN KEY (move_code) REFERENCES move_templates(code)
        );

        CREATE TABLE IF NOT EXISTS battle_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            battle_id INTEGER NOT NULL,
            turn_number INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            message TEXT NOT NULL,
            actor_side TEXT,
            target_side TEXT,
            damage INTEGER,
            is_critical INTEGER,
            effectiveness REAL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (battle_id) REFERENCES battles(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS input_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            battle_id INTEGER NOT NULL,
            side_key TEXT NOT NULL,
            key_value TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (battle_id) REFERENCES battles(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS image_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pokemon_catalog_id INTEGER NOT NULL UNIQUE,
            source_url TEXT NOT NULL,
            local_path TEXT,
            status TEXT NOT NULL,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (pokemon_catalog_id) REFERENCES pokemon_catalog(id) ON DELETE CASCADE
        );
        """
    )


def _migrate_schema(connection):
    battle_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(battles)")
    }
    if "pending_side" not in battle_columns:
        connection.execute(
            "ALTER TABLE battles ADD COLUMN pending_side TEXT NOT NULL DEFAULT 'left'"
        )
        connection.execute(
            """
            UPDATE battles
            SET pending_side = 'left'
            WHERE pending_side IS NULL OR pending_side = ''
            """
        )


def _seed_game_settings(connection):
    connection.executemany(
        """
        INSERT INTO game_settings (setting_key, setting_value)
        VALUES (?, ?)
        ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value
        """,
        GAME_SETTINGS.items(),
    )


def _seed_move_templates(connection):
    connection.executemany(
        """
        INSERT INTO move_templates (
            code, name, stat_mode, preferred_type_slot, power_setting_key, crit_bonus, description
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(code) DO UPDATE SET
            name = excluded.name,
            stat_mode = excluded.stat_mode,
            preferred_type_slot = excluded.preferred_type_slot,
            power_setting_key = excluded.power_setting_key,
            crit_bonus = excluded.crit_bonus,
            description = excluded.description
        """,
        MOVE_TEMPLATES,
    )


def _import_pokemon_catalog(connection):
    existing_count = connection.execute(
        "SELECT COUNT(*) AS count FROM pokemon_catalog"
    ).fetchone()["count"]
    with CSV_PATH.open(newline="", encoding="utf-8") as csv_file:
        expected_count = sum(1 for _ in csv.DictReader(csv_file))

    if existing_count == expected_count:
        return
    if existing_count:
        connection.execute("DELETE FROM pokemon_catalog")

    with CSV_PATH.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        rows = []
        for csv_row_number, row in enumerate(reader, start=1):
            rows.append(
                (
                    csv_row_number,
                    int(row["#"]),
                    row["Name"],
                    row["Type 1"],
                    row["Type 2"] or None,
                    int(row["Total"]),
                    int(row["HP"]),
                    int(row["Attack"]),
                    int(row["Defense"]),
                    int(row["Sp. Atk"]),
                    int(row["Sp. Def"]),
                    int(row["Speed"]),
                    int(row["Generation"]),
                    1 if row["Legendary"] == "True" else 0,
                )
            )

    connection.executemany(
        """
        INSERT INTO pokemon_catalog (
            csv_row_number, pokedex_number, name, type1, type2, total, hp, attack,
            defense, sp_attack, sp_defense, speed, generation, legendary
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )


def _seed_type_effectiveness(connection):
    existing_count = connection.execute(
        "SELECT COUNT(*) AS count FROM type_effectiveness"
    ).fetchone()["count"]
    if existing_count:
        return

    types = [row["type_name"] for row in connection.execute(
        """
        SELECT DISTINCT type_name
        FROM (
            SELECT type1 AS type_name FROM pokemon_catalog
            UNION
            SELECT type2 AS type_name FROM pokemon_catalog WHERE type2 IS NOT NULL
        )
        ORDER BY type_name
        """
    )]

    rows = []
    for attacking_type in types:
        for defending_type in types:
            multiplier = TYPE_CHART.get(attacking_type, {}).get(defending_type, 1.0)
            rows.append((attacking_type, defending_type, multiplier))

    connection.executemany(
        """
        INSERT INTO type_effectiveness (attacking_type, defending_type, multiplier)
        VALUES (?, ?, ?)
        """,
        rows,
    )


def get_pokemon_choices():
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT
                id,
                name,
                pokedex_number,
                type1,
                type2,
                hp,
                attack,
                defense,
                sp_attack,
                sp_defense,
                speed,
                total,
                legendary
            FROM pokemon_catalog
            ORDER BY name
            """
        ).fetchall()


def get_active_battle():
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT b.id, b.mode, b.team_size, b.current_turn, b.updated_at
            FROM battles b
            WHERE status = 'active'
            ORDER BY updated_at DESC, id DESC
            LIMIT 1
            """
        ).fetchone()


def get_active_battles():
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT b.id, b.mode, b.team_size, b.current_turn, b.updated_at
            FROM battles b
            WHERE status = 'active'
            ORDER BY updated_at DESC, id DESC
            """
        ).fetchall()


def get_latest_completed_battles(limit=5):
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT
                b.id,
                b.mode,
                b.team_size,
                b.winner_side,
                bs.display_name AS winner_name,
                b.updated_at
            FROM battles b
            LEFT JOIN battle_sides bs
                ON bs.battle_id = b.id
               AND bs.side_key = b.winner_side
            WHERE b.status = 'completed'
            ORDER BY b.updated_at DESC, b.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()


def get_analysis_insights():
    with get_connection() as connection:
        strongest_type = connection.execute(
            """
            SELECT
                type1,
                ROUND(AVG(total), 2) AS average_total,
                COUNT(*) AS pokemon_count
            FROM pokemon_catalog
            GROUP BY type1
            ORDER BY average_total DESC, pokemon_count DESC, type1
            LIMIT 1
            """
        ).fetchone()
        weakest_legendary = connection.execute(
            """
            SELECT
                name,
                total,
                generation
            FROM pokemon_catalog
            WHERE legendary = 1
            ORDER BY total ASC, name ASC
            LIMIT 1
            """
        ).fetchone()
        strongest_generation = connection.execute(
            """
            SELECT
                generation,
                ROUND(AVG(total), 2) AS average_total
            FROM pokemon_catalog
            GROUP BY generation
            ORDER BY average_total DESC, generation ASC
            LIMIT 1
            """
        ).fetchone()

    return {
        "strongest_type": strongest_type,
        "weakest_legendary": weakest_legendary,
        "strongest_generation": strongest_generation,
    }


def get_cheat_audit():
    with get_connection() as connection:
        suspicious_pokemon = connection.execute(
            """
            SELECT
                bp.battle_id,
                bs.display_name AS side_name,
                bp.source_name,
                bp.max_hp,
                bp.attack,
                bp.defense,
                bp.sp_attack,
                bp.sp_defense,
                bp.crit_rate
            FROM battle_pokemon bp
            JOIN battle_sides bs
              ON bs.battle_id = bp.battle_id
             AND bs.side_key = bp.side_key
            WHERE bp.is_custom = 1
               OR bp.max_hp > (SELECT MAX(hp) FROM pokemon_catalog)
               OR bp.attack > (SELECT MAX(attack) FROM pokemon_catalog)
               OR bp.defense > (SELECT MAX(defense) FROM pokemon_catalog)
               OR bp.sp_attack > (SELECT MAX(sp_attack) FROM pokemon_catalog)
               OR bp.sp_defense > (SELECT MAX(sp_defense) FROM pokemon_catalog)
               OR bp.crit_rate > (SELECT CAST(setting_value AS REAL) FROM game_settings WHERE setting_key = 'base_crit_rate')
            ORDER BY bp.battle_id DESC, bp.side_key, bp.slot_index
            LIMIT 10
            """
        ).fetchall()

        cheat_events = connection.execute(
            """
            SELECT
                bl.battle_id,
                bl.turn_number,
                bl.message
            FROM battle_log bl
            WHERE bl.event_type = 'cheat'
            ORDER BY bl.id DESC
            LIMIT 10
            """
        ).fetchall()

    return {
        "suspicious_pokemon": suspicious_pokemon,
        "cheat_events": cheat_events,
    }


def get_catalog_pokemon_by_ids(selected_ids):
    placeholders = ",".join("?" for _ in selected_ids)
    with get_connection() as connection:
        return connection.execute(
            f"""
            SELECT *
            FROM pokemon_catalog
            WHERE id IN ({placeholders})
            ORDER BY name
            """,
            list(selected_ids),
        ).fetchall()


def get_settings(connection):
    return {
        row["setting_key"]: row["setting_value"]
        for row in connection.execute("SELECT setting_key, setting_value FROM game_settings")
    }


def get_move_templates(connection):
    return connection.execute(
        """
        SELECT code, name, stat_mode, preferred_type_slot, power_setting_key, crit_bonus, description
        FROM move_templates
        ORDER BY code
        """
    ).fetchall()


def get_battle_view(battle_id):
    with get_connection() as connection:
        battle = connection.execute(
            "SELECT * FROM battles WHERE id = ?",
            (battle_id,),
        ).fetchone()
        if battle is None:
            return None

        sides = connection.execute(
            """
            SELECT side_key, display_name, controller_type
            FROM battle_sides
            WHERE battle_id = ?
            ORDER BY side_key
            """,
            (battle_id,),
        ).fetchall()
        teams = connection.execute(
            """
            SELECT *
            FROM battle_pokemon
            WHERE battle_id = ?
            ORDER BY side_key, slot_index
            """,
            (battle_id,),
        ).fetchall()
        actions = connection.execute(
            """
            SELECT *
            FROM battle_actions
            WHERE battle_id = ? AND turn_number = ?
            ORDER BY side_key
            """,
            (battle_id, battle["current_turn"]),
        ).fetchall()
        logs = connection.execute(
            """
            SELECT *
            FROM battle_log
            WHERE battle_id = ?
            ORDER BY id DESC
            LIMIT 50
            """,
            (battle_id,),
        ).fetchall()
        logs = list(reversed(logs))
        moves = get_move_templates(connection)
        settings = get_settings(connection)

    grouped_teams = {}
    side_lookup = {}
    for side in sides:
        side_lookup[side["side_key"]] = side["display_name"]
        grouped_teams[side["side_key"]] = [
            pokemon for pokemon in teams if pokemon["side_key"] == side["side_key"]
        ]

        action_map = {action["side_key"]: action for action in actions}
    stat_ranges = _get_battle_stat_ranges(teams)
    return {
        "battle": battle,
        "sides": sides,
        "side_lookup": side_lookup,
        "teams": grouped_teams,
        "actions": action_map,
        "logs": logs,
        "moves": moves,
        "settings": settings,
        "stat_ranges": stat_ranges,
    }


def _get_battle_stat_ranges(team_rows):
    if not team_rows:
        return {"attack_max": 1, "defense_max": 1}
    attack_max = max(row["attack"] for row in team_rows)
    defense_max = max(row["defense"] for row in team_rows)
    return {
        "attack_max": max(1, attack_max),
        "defense_max": max(1, defense_max),
    }
