import random

from task3_db import get_connection, get_settings


CHEAT_CODES = {
    ("UP", "UP", "DOWN", "DOWN", "LEFT", "RIGHT", "LEFT", "RIGHT", "B", "A"): "KONAMI",
    tuple("CHEATSHEET"): "CHEATSHEET",
    tuple("MEMEBIGBOY"): "MEMEBIGBOY",
    tuple("LEGENDARY"): "LEGENDARY",
    tuple("IDDQD"): "IDDQD",
    tuple("POWEROVERWHELMING"): "POWEROVERWHELMING",
    tuple("ROSEBUD"): "ROSEBUD",
}

TYPE_BOOST_PREFIX = tuple("TYPEBOOST")


def create_battle(mode, team_size, left_team_ids, right_team_ids):
    with get_connection() as connection:
        settings = get_settings(connection)
        pending_side = _determine_first_side(connection, left_team_ids, right_team_ids)
        battle_id = _insert_battle(connection, mode, team_size, pending_side)
        _insert_side(connection, battle_id, "left", "Player 1", "human")
        right_controller = "ai" if mode == "pvai" else "human"
        _insert_side(connection, battle_id, "right", "AI" if mode == "pvai" else "Player 2", right_controller)
        _copy_team(connection, battle_id, "left", left_team_ids, settings)
        _copy_team(connection, battle_id, "right", right_team_ids, settings)
        _log_event(
            connection,
            battle_id,
            0,
            "battle_start",
            f"Battle started. {_side_label(connection, battle_id, pending_side)} moves first.",
        )
        _run_ai_turn_if_needed(connection, battle_id)
        return battle_id


def submit_action(battle_id, side_key, move_code):
    with get_connection() as connection:
        battle = _get_battle(connection, battle_id)
        if battle["status"] != "active":
            return
        if battle["pending_side"] != side_key:
            return
        move_name = _get_move_name(connection, move_code)

        connection.execute(
            """
            INSERT INTO battle_actions (battle_id, turn_number, side_key, action_type, move_code)
            VALUES (?, ?, ?, 'move', ?)
            ON CONFLICT(battle_id, turn_number, side_key) DO UPDATE SET
                move_code = excluded.move_code,
                submitted_at = CURRENT_TIMESTAMP
            """,
            (battle_id, battle["current_turn"], side_key, move_code),
        )

        _log_event(
            connection,
            battle_id,
            battle["current_turn"],
            "action_selected",
            f"{_side_label(connection, battle_id, side_key)} chose {move_name}.",
            actor_side=side_key,
        )
        _resolve_action(connection, battle_id, side_key, move_code)


def record_keypress(battle_id, side_key, key_value):
    normalized_key = normalize_key(key_value)
    if not normalized_key:
        return None

    with get_connection() as connection:
        battle = _get_battle(connection, battle_id)
        if battle["status"] != "active":
            return None

        connection.execute(
            """
            INSERT INTO input_history (battle_id, side_key, key_value)
            VALUES (?, ?, ?)
            """,
            (battle_id, side_key, normalized_key),
        )
        cheat_code = _detect_cheat(connection, battle_id, side_key)
        if cheat_code:
            _apply_cheat(connection, battle_id, side_key, cheat_code)
        return cheat_code


def normalize_key(raw_key):
    if not raw_key:
        return None
    raw_key = raw_key.strip()
    lowered = raw_key.lower()

    mapping = {
        "arrowup": "UP",
        "arrowdown": "DOWN",
        "arrowleft": "LEFT",
        "arrowright": "RIGHT",
        "up": "UP",
        "down": "DOWN",
        "left": "LEFT",
        "right": "RIGHT",
        "a": "A",
        "b": "B",
    }
    if lowered in mapping:
        return mapping[lowered]

    if raw_key.isalpha():
        return raw_key.upper()

    return None


def _insert_battle(connection, mode, team_size, pending_side):
    cursor = connection.execute(
        """
        INSERT INTO battles (mode, team_size, status, pending_side)
        VALUES (?, ?, 'active', ?)
        """,
        (mode, team_size, pending_side),
    )
    return cursor.lastrowid


def _insert_side(connection, battle_id, side_key, display_name, controller_type):
    connection.execute(
        """
        INSERT INTO battle_sides (battle_id, side_key, display_name, controller_type)
        VALUES (?, ?, ?, ?)
        """,
        (battle_id, side_key, display_name, controller_type),
    )


def _copy_team(connection, battle_id, side_key, selected_ids, settings):
    placeholders = ",".join("?" for _ in selected_ids)
    pokemon_rows = connection.execute(
        f"""
        SELECT *
        FROM pokemon_catalog
        WHERE id IN ({placeholders})
        """,
        list(selected_ids),
    ).fetchall()
    pokemon_map = {row["id"]: row for row in pokemon_rows}
    base_crit_rate = float(settings["base_crit_rate"])

    for index, selected_id in enumerate(selected_ids, start=1):
        pokemon = pokemon_map[selected_id]
        connection.execute(
            """
            INSERT INTO battle_pokemon (
                battle_id, side_key, slot_index, pokemon_catalog_id, source_name, type1, type2,
                current_hp, max_hp, attack, defense, sp_attack, sp_defense, speed, crit_rate,
                is_active, image_path
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                battle_id,
                side_key,
                index,
                pokemon["id"],
                pokemon["name"],
                pokemon["type1"],
                pokemon["type2"],
                pokemon["hp"],
                pokemon["hp"],
                pokemon["attack"],
                pokemon["defense"],
                pokemon["sp_attack"],
                pokemon["sp_defense"],
                pokemon["speed"],
                base_crit_rate,
                1 if index == 1 else 0,
                None,
            ),
        )


def _determine_first_side(connection, left_team_ids, right_team_ids):
    selected_ids = list(left_team_ids) + list(right_team_ids)
    placeholders = ",".join("?" for _ in selected_ids)
    pokemon_rows = connection.execute(
        f"SELECT id, speed FROM pokemon_catalog WHERE id IN ({placeholders})",
        selected_ids,
    ).fetchall()
    speed_map = {row["id"]: row["speed"] for row in pokemon_rows}
    left_speed = speed_map[left_team_ids[0]]
    right_speed = speed_map[right_team_ids[0]]
    if right_speed > left_speed:
        return "right"
    if left_speed > right_speed:
        return "left"
    return random.choice(["left", "right"])


def _get_battle(connection, battle_id):
    return connection.execute(
        "SELECT * FROM battles WHERE id = ?",
        (battle_id,),
    ).fetchone()


def choose_ai_move(connection, battle_id, side_key):
    attacker = _get_active_pokemon(connection, battle_id, side_key)
    defender = _get_active_pokemon(connection, battle_id, _other_side(side_key))
    move_rows = connection.execute("SELECT * FROM move_templates").fetchall()

    best_score = None
    best_code = move_rows[0]["code"]
    for move_row in move_rows:
        move_type = _resolve_move_type(attacker, move_row)
        effectiveness = _combined_type_effectiveness(connection, move_type, defender)
        score = effectiveness * _move_power(connection, move_row)
        if best_score is None or score > best_score:
            best_score = score
            best_code = move_row["code"]
    return best_code


def _resolve_action(connection, battle_id, side_key, move_code):
    battle = _get_battle(connection, battle_id)
    turn_number = battle["current_turn"]
    attacker = _get_active_pokemon(connection, battle_id, side_key)
    defender_side = _other_side(side_key)
    defender = _get_active_pokemon(connection, battle_id, defender_side)
    if attacker is None or defender is None:
        return

    defender_fainted = _apply_move_action(connection, battle_id, turn_number, attacker, defender, move_code)
    connection.execute(
        """
        UPDATE battle_actions
        SET resolved_at = CURRENT_TIMESTAMP
        WHERE battle_id = ? AND turn_number = ? AND side_key = ?
        """,
        (battle_id, turn_number, side_key),
    )
    if _check_for_winner(connection, battle_id):
        return

    battle = _get_battle(connection, battle_id)
    defender_after = _get_active_pokemon(connection, battle_id, defender_side)
    if defender_after is None:
        return

    side_action_count = connection.execute(
        """
        SELECT COUNT(*) AS count
        FROM battle_actions
        WHERE battle_id = ? AND turn_number = ?
        """,
        (battle_id, turn_number),
    ).fetchone()["count"]

    if defender_fainted or side_action_count >= 2:
        _advance_to_next_turn(connection, battle_id)
    else:
        connection.execute(
            """
            UPDATE battles
            SET pending_side = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (defender_side, battle_id),
        )
        _run_ai_turn_if_needed(connection, battle_id)


def _advance_to_next_turn(connection, battle_id):
    next_side = _get_next_turn_side(connection, battle_id)
    connection.execute(
        """
        UPDATE battles
        SET current_turn = current_turn + 1,
            pending_side = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (next_side, battle_id),
    )
    _run_ai_turn_if_needed(connection, battle_id)


def _get_next_turn_side(connection, battle_id):
    left_pokemon = _get_active_pokemon(connection, battle_id, "left")
    right_pokemon = _get_active_pokemon(connection, battle_id, "right")
    if left_pokemon is None:
        return "right"
    if right_pokemon is None:
        return "left"
    if right_pokemon["speed"] > left_pokemon["speed"]:
        return "right"
    if left_pokemon["speed"] > right_pokemon["speed"]:
        return "left"
    return random.choice(["left", "right"])


def _run_ai_turn_if_needed(connection, battle_id):
    while True:
        battle = _get_battle(connection, battle_id)
        if battle["status"] != "active":
            return
        side = connection.execute(
            """
            SELECT controller_type
            FROM battle_sides
            WHERE battle_id = ? AND side_key = ?
            """,
            (battle_id, battle["pending_side"]),
        ).fetchone()
        if side is None or side["controller_type"] != "ai":
            return
        move_code = choose_ai_move(connection, battle_id, battle["pending_side"])
        connection.execute(
            """
            INSERT INTO battle_actions (battle_id, turn_number, side_key, action_type, move_code)
            VALUES (?, ?, ?, 'move', ?)
            ON CONFLICT(battle_id, turn_number, side_key) DO UPDATE SET
                move_code = excluded.move_code,
                submitted_at = CURRENT_TIMESTAMP
            """,
            (battle_id, battle["current_turn"], battle["pending_side"], move_code),
        )
        _log_event(
            connection,
            battle_id,
            battle["current_turn"],
            "ai_action_selected",
            f"{_side_label(connection, battle_id, battle['pending_side'])} chose {_get_move_name(connection, move_code)}.",
            actor_side=battle["pending_side"],
        )
        _resolve_action(connection, battle_id, battle["pending_side"], move_code)


def _apply_move_action(connection, battle_id, turn_number, attacker, defender, move_code):
    move_row = connection.execute(
        "SELECT * FROM move_templates WHERE code = ?",
        (move_code,),
    ).fetchone()
    settings = get_settings(connection)
    move_type = _resolve_move_type(attacker, move_row)
    effectiveness = _combined_type_effectiveness(connection, move_type, defender)
    stab = float(settings["same_type_attack_bonus"]) if move_type in {attacker["type1"], attacker["type2"]} else 1.0
    crit_rate = min(1.0, attacker["crit_rate"] + float(move_row["crit_bonus"]))
    is_critical = random.random() < crit_rate
    critical_multiplier = float(settings["critical_multiplier"]) if is_critical else 1.0
    damage = _calculate_damage(connection, attacker, defender, move_row, effectiveness, stab, critical_multiplier)

    remaining_hp = defender["current_hp"] - damage
    fainted = remaining_hp <= 0

    connection.execute(
        """
        UPDATE battle_pokemon
        SET current_hp = ?, is_fainted = ?, is_active = CASE WHEN ? THEN 0 ELSE is_active END
        WHERE id = ?
        """,
        (remaining_hp, 1 if fainted else 0, 1 if fainted else 0, defender["id"]),
    )

    message_parts = [
        f"{attacker['source_name']} used {move_row['name']} on {defender['source_name']} for {damage} damage."
    ]
    if is_critical:
        message_parts.append("Critical hit.")
    if effectiveness > 1:
        message_parts.append("It was super effective.")
    elif 0 < effectiveness < 1:
        message_parts.append("It was not very effective.")
    elif effectiveness == 0:
        message_parts.append("It had no effect.")

    _log_event(
        connection,
        battle_id,
        turn_number,
        "attack",
        " ".join(message_parts),
        actor_side=attacker["side_key"],
        target_side=defender["side_key"],
        damage=damage,
        is_critical=1 if is_critical else 0,
        effectiveness=effectiveness,
    )

    if fainted:
        _log_event(
            connection,
            battle_id,
            turn_number,
            "faint",
            f"{defender['source_name']} fainted.",
            actor_side=defender["side_key"],
        )
        _promote_next_active(connection, battle_id, defender["side_key"], turn_number)
    return fainted


def _calculate_damage(connection, attacker, defender, move_row, effectiveness, stab, critical_multiplier):
    settings = get_settings(connection)
    level = int(float(settings["battle_level"]))
    minimum_damage = int(float(settings["minimum_damage"]))
    power = _move_power(connection, move_row)

    if move_row["stat_mode"] == "special":
        attack_value = attacker["sp_attack"]
        defense_value = max(1, defender["sp_defense"])
    else:
        attack_value = attacker["attack"]
        defense_value = max(1, defender["defense"])

    base_damage = (((2 * level / 5) + 2) * power * attack_value / defense_value) / 50 + 2
    total_damage = int(base_damage * effectiveness * stab * critical_multiplier)
    return max(minimum_damage, total_damage)


def _move_power(connection, move_row):
    settings = get_settings(connection)
    return int(float(settings[move_row["power_setting_key"]]))


def _get_move_name(connection, move_code):
    row = connection.execute(
        "SELECT name FROM move_templates WHERE code = ?",
        (move_code,),
    ).fetchone()
    return row["name"] if row else move_code


def _combined_type_effectiveness(connection, attacking_type, defender):
    multiplier = _type_multiplier(connection, attacking_type, defender["type1"])
    if defender["type2"]:
        multiplier *= _type_multiplier(connection, attacking_type, defender["type2"])
    return multiplier


def _type_multiplier(connection, attacking_type, defending_type):
    row = connection.execute(
        """
        SELECT multiplier
        FROM type_effectiveness
        WHERE attacking_type = ? AND defending_type = ?
        """,
        (attacking_type, defending_type),
    ).fetchone()
    return row["multiplier"] if row else 1.0


def _resolve_move_type(attacker, move_row):
    if move_row["preferred_type_slot"] == 2 and attacker["type2"]:
        return attacker["type2"]
    return attacker["type1"]


def _get_active_pokemon(connection, battle_id, side_key):
    return connection.execute(
        """
        SELECT *
        FROM battle_pokemon
        WHERE battle_id = ? AND side_key = ? AND is_active = 1
        LIMIT 1
        """,
        (battle_id, side_key),
    ).fetchone()


def _promote_next_active(connection, battle_id, side_key, turn_number):
    next_pokemon = connection.execute(
        """
        SELECT *
        FROM battle_pokemon
        WHERE battle_id = ? AND side_key = ? AND is_fainted = 0 AND is_active = 0
        ORDER BY slot_index
        LIMIT 1
        """,
        (battle_id, side_key),
    ).fetchone()
    if next_pokemon is None:
        return

    connection.execute(
        """
        UPDATE battle_pokemon
        SET is_active = 1
        WHERE id = ?
        """,
        (next_pokemon["id"],),
    )
    _log_event(
        connection,
        battle_id,
        turn_number,
        "switch",
        f"{next_pokemon['source_name']} entered the battle for {_side_label(connection, battle_id, side_key)}.",
        actor_side=side_key,
    )


def _check_for_winner(connection, battle_id):
    remaining = connection.execute(
        """
        SELECT side_key, SUM(CASE WHEN is_fainted = 0 THEN 1 ELSE 0 END) AS remaining_count
        FROM battle_pokemon
        WHERE battle_id = ?
        GROUP BY side_key
        ORDER BY side_key
        """,
        (battle_id,),
    ).fetchall()
    for row in remaining:
        if row["remaining_count"] == 0:
            winner_side = _other_side(row["side_key"])
            connection.execute(
                """
                UPDATE battles
                SET status = 'completed',
                    winner_side = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (winner_side, battle_id),
            )
            _log_event(
                connection,
                battle_id,
                _get_battle(connection, battle_id)["current_turn"],
                "winner",
                f"{_side_label(connection, battle_id, winner_side)} wins the battle.",
                actor_side=winner_side,
            )
            return winner_side
    return None


def _detect_cheat(connection, battle_id, side_key):
    recent_keys = [
        row["key_value"]
        for row in connection.execute(
            """
            SELECT key_value
            FROM input_history
            WHERE battle_id = ? AND side_key = ?
            ORDER BY id DESC
            LIMIT 32
            """,
            (battle_id, side_key),
        ).fetchall()
    ]
    recent_keys.reverse()
    recent_tuple = tuple(recent_keys)

    for key_sequence, cheat_code in CHEAT_CODES.items():
        if len(recent_tuple) >= len(key_sequence) and recent_tuple[-len(key_sequence):] == key_sequence:
            return cheat_code

    joined = "".join(recent_keys)
    if "TYPEBOOST" in joined:
        suffix = joined.rsplit("TYPEBOOST", 1)[-1]
        valid_types = {
            row["type_name"]
            for row in connection.execute(
                """
                SELECT DISTINCT type_name
                FROM (
                    SELECT type1 AS type_name FROM pokemon_catalog
                    UNION
                    SELECT type2 AS type_name FROM pokemon_catalog WHERE type2 IS NOT NULL
                )
                """
            )
        }
        for pokemon_type in valid_types:
            if suffix.endswith(pokemon_type.upper()):
                return f"TYPEBOOST:{pokemon_type}"
    return None


def _apply_cheat(connection, battle_id, side_key, cheat_code):
    settings = get_settings(connection)
    turn_number = _get_battle(connection, battle_id)["current_turn"]

    if cheat_code == "KONAMI":
        loser_side = _other_side(side_key)
        connection.execute(
            """
            UPDATE battle_pokemon
            SET current_hp = 0, is_fainted = 1, is_active = 0
            WHERE battle_id = ? AND side_key = ?
            """,
            (battle_id, loser_side),
        )
        connection.execute(
            """
            UPDATE battles
            SET status = 'completed',
                winner_side = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (side_key, battle_id),
        )
        message = f"{_side_label(connection, battle_id, side_key)} entered the Konami Code and instantly won the battle."
    elif cheat_code == "CHEATSHEET":
        message = f"{_side_label(connection, battle_id, side_key)} opened the cheat sheet."
    elif cheat_code == "MEMEBIGBOY":
        multiplier = float(settings["meme_hp_multiplier"])
        connection.execute(
            """
            UPDATE battle_pokemon
            SET max_hp = CAST(ROUND(max_hp * ?) AS INTEGER),
                current_hp = CAST(ROUND(current_hp * ?) AS INTEGER)
            WHERE battle_id = ? AND side_key = ?
            """,
            (multiplier, multiplier, battle_id, side_key),
        )
        message = f"{_side_label(connection, battle_id, side_key)} activated MEMEBIGBOY. Ally HP values doubled."
    elif cheat_code == "LEGENDARY":
        _apply_legendary_cheat(connection, battle_id, side_key, settings)
        message = f"{_side_label(connection, battle_id, side_key)} activated LEGENDARY. A godlike Pikachu replaced the team."
    elif cheat_code == "IDDQD":
        multiplier = float(settings["god_mode_defense_multiplier"])
        connection.execute(
            """
            UPDATE battle_pokemon
            SET defense = CAST(ROUND(defense * ?) AS INTEGER),
                sp_defense = CAST(ROUND(sp_defense * ?) AS INTEGER)
            WHERE battle_id = ? AND side_key = ?
            """,
            (multiplier, multiplier, battle_id, side_key),
        )
        message = f"{_side_label(connection, battle_id, side_key)} activated IDDQD. Ally defenses surged."
    elif cheat_code == "POWEROVERWHELMING":
        multiplier = float(settings["power_overwhelming_attack_multiplier"])
        crit_rate = float(settings["power_overwhelming_crit_rate"])
        connection.execute(
            """
            UPDATE battle_pokemon
            SET attack = CAST(ROUND(attack * ?) AS INTEGER),
                sp_attack = CAST(ROUND(sp_attack * ?) AS INTEGER),
                crit_rate = ?
            WHERE battle_id = ? AND side_key = ?
            """,
            (multiplier, multiplier, crit_rate, battle_id, side_key),
        )
        message = f"{_side_label(connection, battle_id, side_key)} activated POWEROVERWHELMING. Ally offense maxed out."
    elif cheat_code == "ROSEBUD":
        connection.execute(
            """
            UPDATE battle_pokemon
            SET current_hp = max_hp,
                is_fainted = 0
            WHERE battle_id = ? AND side_key = ?
            """,
            (battle_id, side_key),
        )
        _repair_active_flags(connection, battle_id, side_key)
        message = f"{_side_label(connection, battle_id, side_key)} activated ROSEBUD. The full team was restored."
    elif cheat_code.startswith("TYPEBOOST:"):
        boosted_type = cheat_code.split(":", 1)[1]
        multiplier = float(settings["type_boost_multiplier"])
        connection.execute(
            """
            UPDATE type_effectiveness
            SET multiplier = ?
            WHERE attacking_type = ?
            """,
            (multiplier, boosted_type),
        )
        message = f"{_side_label(connection, battle_id, side_key)} activated TYPEBOOST for {boosted_type}. That type now hits everything harder."
    else:
        return

    _log_event(
        connection,
        battle_id,
        turn_number,
        "cheat",
        message,
        actor_side=side_key,
    )
    _check_for_winner(connection, battle_id)


def _apply_legendary_cheat(connection, battle_id, side_key, settings):
    stat_value = int(float(settings["legendary_stat_value"]))
    connection.execute(
        "DELETE FROM battle_pokemon WHERE battle_id = ? AND side_key = ?",
        (battle_id, side_key),
    )
    connection.execute(
        """
        INSERT INTO battle_pokemon (
            battle_id, side_key, slot_index, pokemon_catalog_id, source_name, type1, type2,
            current_hp, max_hp, attack, defense, sp_attack, sp_defense, speed, crit_rate,
            is_active, is_fainted, is_custom, image_path
        )
        SELECT
            ?, ?, 1, pc.id, 'Godlike Pikachu', 'Electric', NULL,
            ?, ?, ?, ?, ?, ?, ?, 1.0, 1, 0, 1, ic.local_path
        FROM pokemon_catalog pc
        LEFT JOIN image_cache ic ON ic.pokemon_catalog_id = pc.id
        WHERE pc.name = ?
        LIMIT 1
        """,
        (
            battle_id,
            side_key,
            stat_value,
            stat_value,
            stat_value,
            stat_value,
            stat_value,
            stat_value,
            stat_value,
            settings["legendary_name"],
        ),
    )


def _repair_active_flags(connection, battle_id, side_key):
    connection.execute(
        """
        UPDATE battle_pokemon
        SET is_active = 0
        WHERE battle_id = ? AND side_key = ?
        """,
        (battle_id, side_key),
    )
    first_alive = connection.execute(
        """
        SELECT id
        FROM battle_pokemon
        WHERE battle_id = ? AND side_key = ? AND is_fainted = 0
        ORDER BY slot_index
        LIMIT 1
        """,
        (battle_id, side_key),
    ).fetchone()
    if first_alive:
        connection.execute(
            "UPDATE battle_pokemon SET is_active = 1 WHERE id = ?",
            (first_alive["id"],),
        )


def _other_side(side_key):
    return "right" if side_key == "left" else "left"


def _side_label(connection, battle_id, side_key):
    row = connection.execute(
        """
        SELECT display_name
        FROM battle_sides
        WHERE battle_id = ? AND side_key = ?
        """,
        (battle_id, side_key),
    ).fetchone()
    return row["display_name"] if row else side_key


def _log_event(
    connection,
    battle_id,
    turn_number,
    event_type,
    message,
    actor_side=None,
    target_side=None,
    damage=None,
    is_critical=None,
    effectiveness=None,
):
    connection.execute(
        """
        INSERT INTO battle_log (
            battle_id, turn_number, event_type, message, actor_side, target_side, damage, is_critical, effectiveness
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (battle_id, turn_number, event_type, message, actor_side, target_side, damage, is_critical, effectiveness),
    )
    connection.execute(
        """
        UPDATE battles
        SET updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (battle_id,),
    )
