from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from task3_db import BASE_DIR, get_connection


IMAGE_DIR = BASE_DIR / "static" / "pokemon"


def ensure_pokemon_image(pokemon_catalog_id):
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT pc.id, pc.pokedex_number, pc.name, ic.local_path, ic.status
            FROM pokemon_catalog pc
            LEFT JOIN image_cache ic ON ic.pokemon_catalog_id = pc.id
            WHERE pc.id = ?
            """,
            (pokemon_catalog_id,),
        ).fetchone()
        if row is None:
            return None

        if row["local_path"]:
            local_file = BASE_DIR / row["local_path"]
            if local_file.exists():
                return row["local_path"]

        source_url = (
            "https://raw.githubusercontent.com/PokeAPI/sprites/master/"
            f"sprites/pokemon/other/official-artwork/{row['pokedex_number']}.png"
        )
        file_name = f"{row['pokedex_number']}.png"
        local_path = Path("static") / "pokemon" / file_name
        absolute_path = BASE_DIR / local_path

        try:
            with urlopen(source_url, timeout=10) as response:
                absolute_path.write_bytes(response.read())
            status = "ready"
        except (HTTPError, URLError, TimeoutError):
            status = "missing"
            connection.execute(
                """
                INSERT INTO image_cache (pokemon_catalog_id, source_url, local_path, status, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(pokemon_catalog_id) DO UPDATE SET
                    source_url = excluded.source_url,
                    local_path = excluded.local_path,
                    status = excluded.status,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (pokemon_catalog_id, source_url, None, status),
            )
            return None

        connection.execute(
            """
            INSERT INTO image_cache (pokemon_catalog_id, source_url, local_path, status, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(pokemon_catalog_id) DO UPDATE SET
                source_url = excluded.source_url,
                local_path = excluded.local_path,
                status = excluded.status,
                updated_at = CURRENT_TIMESTAMP
            """,
            (pokemon_catalog_id, source_url, str(local_path), status),
        )
        return str(local_path)


def refresh_battle_images(battle_id):
    with get_connection() as connection:
        battle_rows = connection.execute(
            """
            SELECT id, pokemon_catalog_id
            FROM battle_pokemon
            WHERE battle_id = ? AND pokemon_catalog_id IS NOT NULL
            """,
            (battle_id,),
        ).fetchall()

    for battle_row in battle_rows:
        image_path = ensure_pokemon_image(battle_row["pokemon_catalog_id"])
        if not image_path:
            continue
        with get_connection() as connection:
            connection.execute(
                """
                UPDATE battle_pokemon
                SET image_path = ?
                WHERE id = ?
                """,
                (image_path, battle_row["id"]),
            )
