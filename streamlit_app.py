import random

import streamlit as st
import streamlit.components.v1 as components

from battle_engine import create_battle, record_keypress, submit_action
from image_cache import refresh_battle_images
from task3_db import (
    get_active_battles,
    get_analysis_insights,
    get_battle_view,
    get_cheat_audit,
    get_catalog_pokemon_by_ids,
    get_latest_completed_battles,
    get_pokemon_choices,
    initialize_database,
)


CHEAT_EXPLANATIONS = {
    "KONAMI": "Instantly wins by fainting the opposing team.",
    "CHEATSHEET": "Reveals the hidden list of available cheats for this overlay session.",
    "MEMEBIGBOY": "Doubles your team's current HP and max HP.",
    "LEGENDARY": "Replaces your team with a godlike custom Pikachu.",
    "IDDQD": "Greatly boosts your team's Defense and Sp. Def.",
    "POWEROVERWHELMING": "Greatly boosts your team's Attack, Sp. Atk, and crit rate.",
    "ROSEBUD": "Fully heals and revives your team.",
    "TYPEBOOST": "Makes one attacking type stronger against every type.",
}


def main():
    st.set_page_config(
        page_title="Pokemon Battle Arena",
        page_icon="⚔️",
        layout="wide",
    )
    initialize_database()
    _apply_styles()

    battle_id = _get_selected_battle_id()
    if battle_id:
        _render_battle_page(battle_id)
    else:
        _render_home_page()


def _render_home_page():
    st.title("Pokemon Battle Arena")

    active_battles = list(get_active_battles())
    insights = get_analysis_insights()
    cheat_audit = get_cheat_audit()
    recent_battles = get_latest_completed_battles()
    pokemon_choices = list(get_pokemon_choices())

    top_left, top_right = st.columns([1.7, 1.1], gap="large")

    with top_left:
        title_col, mode_col, size_col = st.columns([1.5, 1.2, 0.9], gap="medium")
        with title_col:
            st.subheader("Create battle")
        with mode_col:
            mode = st.radio(
                "Mode",
                options=["pvp", "pvai"],
                format_func=lambda value: "PvP" if value == "pvp" else "PvAI",
                horizontal=True,
                label_visibility="visible",
            )
        with size_col:
            team_size = st.selectbox("Team size", options=[1, 2, 3], index=0)

        left_team = _render_team_selector("Player 1", "left", team_size, pokemon_choices)
        if mode == "pvp":
            right_team = _render_team_selector("Player 2", "right", team_size, pokemon_choices)
        else:
            st.markdown("### Player 2")
            st.caption("AI team is chosen randomly from the database.")
            right_team = _pick_random_ai_team(team_size, exclude_ids=left_team)

        if st.button("Start battle", type="primary", use_container_width=True):
            validation_error = _validate_team_selection(team_size, left_team, right_team, mode)
            if validation_error:
                st.error(validation_error)
            else:
                battle_id = create_battle(mode, team_size, left_team, right_team)
                _set_battle_id(battle_id)
                st.rerun()

    with top_right:
        st.subheader("Active battles")
        if active_battles:
            for battle in active_battles:
                battle_cols = st.columns([4, 1], gap="small")
                with battle_cols[0]:
                    st.markdown(
                        f"**Battle #{battle['id']}**  \n"
                        f"{battle['mode'].upper()} | team size {battle['team_size']} | turn {battle['current_turn']}"
                    )
                with battle_cols[1]:
                    if st.button("Open", key=f"open_active_{battle['id']}", use_container_width=True):
                        _set_battle_id(battle["id"])
                        st.rerun()
        else:
            st.write("No active battles.")

    with st.expander("Analysis", expanded=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(
                "Strongest primary type",
                insights["strongest_type"]["type1"],
                f"avg total {insights['strongest_type']['average_total']}",
            )
            st.caption(f"Count: {insights['strongest_type']['pokemon_count']}")
        with col2:
            st.metric(
                "Weakest legendary",
                insights["weakest_legendary"]["name"],
                f"total {insights['weakest_legendary']['total']}",
            )
            st.caption(f"Generation: {insights['weakest_legendary']['generation']}")
        with col3:
            st.metric(
                "Strongest generation",
                insights["strongest_generation"]["generation"],
                f"avg total {insights['strongest_generation']['average_total']}",
            )

    with st.expander("Cheat audit"):
        audit_cols = st.columns(2, gap="large")
        suspicious_rows = list(cheat_audit["suspicious_pokemon"])
        cheat_rows = list(cheat_audit["cheat_events"])
        with audit_cols[0]:
            st.markdown("**Suspicious battle Pokemon**")
            if suspicious_rows:
                for row in suspicious_rows:
                    st.write(
                        f"Battle {row['battle_id']} | {row['side_name']} | "
                        f"{row['source_name']} flagged for impossible stats"
                    )
            else:
                st.write("No suspicious battle Pokemon found.")
        with audit_cols[1]:
            st.markdown("**Cheat events**")
            if cheat_rows:
                for row in cheat_rows:
                    st.write(f"Battle {row['battle_id']} | Turn {row['turn_number']} | {row['message']}")
            else:
                st.write("No cheat log entries yet.")

    lower_cols = st.columns(2, gap="large")
    with lower_cols[0]:
        with st.expander("Recent completed battles"):
            if recent_battles:
                for battle in recent_battles:
                    winner = battle["winner_name"] or battle["winner_side"]
                    st.write(
                        f"Battle {battle['id']} | {battle['mode'].upper()} | "
                        f"team size {battle['team_size']} | winner: {winner}"
                    )
            else:
                st.write("No completed battles yet.")
    with lower_cols[1]:
        with st.expander("Selection legend"):
            st.code(
                "Name           | T1/T2         | HP  ATK DEF SPA SPD SPE TOT LEG",
                language="text",
            )


def _render_battle_page(battle_id):
    refresh_battle_images(battle_id)
    battle_state = get_battle_view(battle_id)
    if battle_state is None:
        st.error("Battle not found.")
        if st.button("Back to home"):
            _clear_battle_id()
            st.rerun()
        return

    battle = battle_state["battle"]
    _render_hidden_cheat_bridge(battle_state)
    header_cols = st.columns([2.3, 1, 1, 1, 1], gap="medium")
    header_cols[0].markdown(f"## Battle #{battle['id']}")
    header_cols[1].metric("Mode", battle["mode"].upper())
    header_cols[2].metric("Turn", battle["current_turn"])
    header_cols[3].metric("Status", battle["status"].upper())
    if battle["status"] == "completed":
        header_cols[4].metric("Winner", battle_state["side_lookup"][battle["winner_side"]])
    else:
        header_cols[4].metric("Winner", "-")

    nav_cols = st.columns([1, 1, 5])
    if nav_cols[0].button("Home"):
        _clear_battle_id()
        st.rerun()
    if nav_cols[1].button("Refresh"):
        st.rerun()

    team_cols = st.columns(2)
    for index, side in enumerate(battle_state["sides"]):
        with team_cols[index]:
            _render_side_panel(battle_state, side)

    lower_cols = st.columns([1.3, 1], gap="large")
    with lower_cols[0]:
        st.subheader("Battle log")
        logs = battle_state["logs"]
        if logs:
            for entry in logs:
                st.write(f"Turn {entry['turn_number']} | {entry['message']}")
        else:
            st.write("No battle log entries yet.")
    with lower_cols[1]:
        _render_cheat_panel(battle_state)

    if battle["status"] == "completed":
        st.success(f"{battle_state['side_lookup'][battle['winner_side']]} won the battle.")


def _render_side_panel(battle_state, side):
    battle = battle_state["battle"]
    side_key = side["side_key"]
    label = f"{side['display_name']} ({side['controller_type'].upper()})"
    if battle["status"] == "active" and battle["pending_side"] == side_key:
        label += " - active turn"

    with st.container(border=True):
        st.markdown(f"### {label}")
        team = battle_state["teams"][side_key]
        for pokemon in team:
            _render_pokemon_card(pokemon, battle_state["stat_ranges"])

        if (
            battle["status"] == "active"
            and side["controller_type"] == "human"
            and battle["pending_side"] == side_key
        ):
            st.markdown("**Choose a move**")
            move_cols = st.columns(len(battle_state["moves"]))
            for index, move in enumerate(battle_state["moves"]):
                if move_cols[index].button(
                    move["name"],
                    key=f"move_{battle['id']}_{side_key}_{move['code']}",
                    use_container_width=True,
                ):
                    submit_action(battle["id"], side_key, move["code"])
                    st.rerun()


def _render_pokemon_card(pokemon, stat_ranges):
    title = pokemon["source_name"]
    flags = []
    if pokemon["is_active"]:
        flags.append("ACTIVE")
    if pokemon["is_fainted"]:
        flags.append("FAINTED")
    if flags:
        title = f"{title} [{' | '.join(flags)}]"

    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.caption(
            f"{pokemon['type1']}" + (f"/{pokemon['type2']}" if pokemon["type2"] else "")
        )
        if pokemon["image_path"]:
            st.image(pokemon["image_path"], width=140)

        hp_ratio = 0 if pokemon["max_hp"] <= 0 else max(pokemon["current_hp"], 0) / pokemon["max_hp"]
        st.progress(min(max(hp_ratio, 0.0), 1.0), text=f"HP {pokemon['current_hp']} / {pokemon['max_hp']}")
        st.progress(
            min(pokemon["attack"] / 999, 1.0),
            text=f"Attack {pokemon['attack']}",
        )
        st.progress(
            min(pokemon["defense"] / 999, 1.0),
            text=f"Defense {pokemon['defense']}",
        )

        details_key = f"show_details_{pokemon['id']}"
        if details_key not in st.session_state:
            st.session_state[details_key] = False
        if st.button(
            "Show more stats" if not st.session_state[details_key] else "Hide extra stats",
            key=f"toggle_{pokemon['id']}",
        ):
            st.session_state[details_key] = not st.session_state[details_key]
        if st.session_state[details_key]:
            st.write(
                f"Sp. Atk {pokemon['sp_attack']} | Sp. Def {pokemon['sp_defense']} | "
                f"Speed {pokemon['speed']} | Crit {pokemon['crit_rate']:.2f}"
            )


def _render_cheat_panel(battle_state):
    battle = battle_state["battle"]
    if battle["status"] != "active":
        components.html(
            """
            <script>
            (() => {
              const parentDoc = window.parent.document;
              const existing = parentDoc.getElementById("pokemon-cheat-overlay");
              if (existing) {
                existing.remove();
              }
              window.parent.__pokemonCheatOverlayControls = null;
            })();
            </script>
            """,
            height=0,
        )
        return

    initial_feedback = st.session_state.pop(f"cheat_feedback_{battle['id']}", "")
    components.html(
        f"""
        <script>
        (() => {{
          const battleId = {battle["id"]};
          const initialFeedback = {initial_feedback!r};
          const parentDoc = window.parent.document;
          window.parent.__pokemonCurrentBattleId = battleId;
          window.parent.__pokemonCheatEnsureOverlay = () => {{
            const currentBattleId = window.parent.__pokemonCurrentBattleId;
            const existing = parentDoc.getElementById("pokemon-cheat-overlay");
            if (existing) {{
              existing.remove();
            }}

            const overlay = parentDoc.createElement("div");
            overlay.id = "pokemon-cheat-overlay";
            overlay.dataset.battleId = String(currentBattleId);
            overlay.style.cssText = `
              position: fixed;
              inset: 0;
              background: rgba(18, 20, 24, 0.58);
              display: none;
              align-items: center;
              justify-content: center;
              z-index: 10000;
              padding: 24px;
            `;

            const panel = parentDoc.createElement("div");
            panel.style.cssText = `
              width: min(760px, 92vw);
              background: #fffaf2;
              border-radius: 24px;
              box-shadow: 0 24px 80px rgba(0, 0, 0, 0.22);
              padding: 24px;
              border: 1px solid rgba(0, 0, 0, 0.08);
              font-family: "Space Grotesk", sans-serif;
              color: #1f2421;
            `;

            const title = parentDoc.createElement("h2");
            title.textContent = "Cheat Terminal";
            title.style.margin = "0 0 8px 0";

            const caption = parentDoc.createElement("p");
            caption.textContent = "Type a cheat and press Enter. Press Escape to close.";
            caption.style.cssText = "margin:0 0 18px 0;color:#5f665f;";

            const input = parentDoc.createElement("input");
            input.type = "text";
            input.placeholder = "Enter cheat characters";
            input.autocomplete = "off";
            input.style.cssText = "width:100%;padding:12px 14px;border-radius:14px;border:1px solid rgba(0,0,0,0.14);font:inherit;background:#fff;";

            const feedback = parentDoc.createElement("p");
            feedback.style.cssText = "min-height:24px;margin:12px 0 0 0;color:#5f665f;";

            const sheet = parentDoc.createElement("div");
            sheet.style.cssText = "display:none;border:1px solid rgba(0,0,0,0.08);border-radius:18px;padding:16px;background:#fff;margin-top:16px;";
            sheet.innerHTML = `
              <strong style="display:block;margin-bottom:10px;">Unlocked Cheat Sheet</strong>
              <div style="display:grid;gap:8px;">
                <div><strong>UP UP DOWN DOWN LEFT RIGHT LEFT RIGHT B A</strong>: {CHEAT_EXPLANATIONS["KONAMI"]}</div>
                <div><strong>CHEATSHEET</strong>: {CHEAT_EXPLANATIONS["CHEATSHEET"]}</div>
                <div><strong>MEMEBIGBOY</strong>: {CHEAT_EXPLANATIONS["MEMEBIGBOY"]}</div>
                <div><strong>LEGENDARY</strong>: {CHEAT_EXPLANATIONS["LEGENDARY"]}</div>
                <div><strong>IDDQD</strong>: {CHEAT_EXPLANATIONS["IDDQD"]}</div>
                <div><strong>POWEROVERWHELMING</strong>: {CHEAT_EXPLANATIONS["POWEROVERWHELMING"]}</div>
                <div><strong>ROSEBUD</strong>: {CHEAT_EXPLANATIONS["ROSEBUD"]}</div>
                <div><strong>TYPEBOOST&lt;type&gt;</strong>: {CHEAT_EXPLANATIONS["TYPEBOOST"]}</div>
              </div>
            `;

            panel.appendChild(title);
            panel.appendChild(caption);
            panel.appendChild(input);
            panel.appendChild(feedback);
            panel.appendChild(sheet);
            overlay.appendChild(panel);
            parentDoc.body.appendChild(overlay);

            const openOverlay = () => {{
              overlay.style.display = "flex";
              feedback.textContent = initialFeedback || "";
              input.value = "";
              sheet.style.display = "none";
              window.setTimeout(() => input.focus(), 0);
            }};

            const closeOverlay = () => {{
              overlay.remove();
              if (window.parent.__pokemonCheatOverlayControls &&
                  window.parent.__pokemonCheatOverlayControls.getOverlay &&
                  window.parent.__pokemonCheatOverlayControls.getOverlay() === overlay) {{
                window.parent.__pokemonCheatOverlayControls = null;
              }}
              input.blur();
              if (parentDoc.activeElement && typeof parentDoc.activeElement.blur === "function") {{
                parentDoc.activeElement.blur();
              }}
            }};

            const submitCheat = () => {{
              const normalized = input.value.trim().toUpperCase().replace(/\\s+/g, "");
              if (!normalized) {{
                feedback.textContent = "Enter a cheat first.";
                return;
              }}
              if (normalized === "CHEATSHEET") {{
                sheet.style.display = "block";
                feedback.textContent = "Cheat sheet unlocked for this overlay session.";
                return;
              }}
              const bridgeInput = parentDoc.querySelector('input[aria-label="CheatBridgeInput"]');
              const bridgeButton = Array.from(parentDoc.querySelectorAll("button")).find(
                (button) => button.innerText.trim() === "CheatBridgeSubmit"
              );
              if (!bridgeInput || !bridgeButton) {{
                feedback.textContent = "Cheat bridge unavailable.";
                return;
              }}
              const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
              setter.call(bridgeInput, normalized);
              bridgeInput.dispatchEvent(new Event("input", {{ bubbles: true }}));
              bridgeInput.dispatchEvent(new Event("change", {{ bubbles: true }}));
              bridgeButton.click();
            }};

            overlay.addEventListener("click", (event) => {{
              if (event.target === overlay) {{
                closeOverlay();
              }}
            }});

            input.addEventListener("keydown", (event) => {{
              if (event.key === "Enter") {{
                event.preventDefault();
                submitCheat();
                return;
              }}
              if (event.key === "Escape") {{
                event.preventDefault();
                closeOverlay();
              }}
            }});

            window.parent.__pokemonCheatOverlayControls = {{
              openOverlay,
              closeOverlay,
              getOverlay: () => overlay
            }};
            if (initialFeedback) {{
              openOverlay();
            }}
            return window.parent.__pokemonCheatOverlayControls;
          }};

          window.parent.__pokemonCheatEnsureOverlay();

          if (window.parent.__pokemonControlOverlayListener) {{
            parentDoc.removeEventListener("keydown", window.parent.__pokemonControlOverlayListener, true);
          }}

          const controlOverlayListener = (event) => {{
            const controls = window.parent.__pokemonCheatOverlayControls;
            const activeOverlay =
              (controls && controls.getOverlay ? controls.getOverlay() : null) ||
              parentDoc.getElementById("pokemon-cheat-overlay");
            if ((event.key === "Escape" || event.key === "Esc") && activeOverlay && activeOverlay.style.display === "flex") {{
              event.preventDefault();
              if (controls && controls.closeOverlay) {{
                controls.closeOverlay();
              }} else {{
                activeOverlay.remove();
              }}
              return;
            }}
            if (event.key !== "Control") {{
              return;
            }}
            event.preventDefault();
            const refreshedControls = window.parent.__pokemonCheatEnsureOverlay
              ? window.parent.__pokemonCheatEnsureOverlay()
              : controls;
            if (refreshedControls && refreshedControls.openOverlay) {{
              refreshedControls.openOverlay();
            }}
          }};

          window.parent.__pokemonControlOverlayListener = controlOverlayListener;
          parentDoc.addEventListener("keydown", controlOverlayListener, true);
        }})();
        </script>
        """,
        height=0,
    )
def _resolve_cheat_side(battle_state):
    battle = battle_state["battle"]
    if battle["mode"] == "pvai":
        for side in battle_state["sides"]:
            if side["controller_type"] == "human":
                return side["side_key"]
        return "left"
    return battle["pending_side"]


def _render_hidden_cheat_bridge(battle_state):
    battle_id = battle_state["battle"]["id"]
    with st.form(key=f"cheat_bridge_form_{battle_id}", clear_on_submit=True):
        cheat_value = st.text_input(
            "CheatBridgeInput",
            key=f"cheat_bridge_input_{battle_id}",
            label_visibility="collapsed",
            placeholder="bridge",
        )
        submitted = st.form_submit_button("CheatBridgeSubmit")

    if submitted:
        normalized = cheat_value.strip().upper().replace(" ", "")
        if normalized:
            side_key = _resolve_cheat_side(battle_state)
            cheat_result = _send_cheat_code(battle_id, side_key, normalized)
            if cheat_result:
                explanation = CHEAT_EXPLANATIONS.get(
                    cheat_result.split(":", 1)[0],
                    "Cheat executed successfully.",
                )
                st.session_state[f"cheat_feedback_{battle_id}"] = (
                    f"Cheat activated: {cheat_result}. {explanation}"
                )
            else:
                st.session_state[f"cheat_feedback_{battle_id}"] = "Cheat not recognized."
            st.rerun()


def _render_team_selector(title, key_prefix, team_size, pokemon_choices):
    st.markdown(f"### {title}")
    options = {_format_choice(choice): choice["id"] for choice in pokemon_choices}
    selections = []
    for index in range(team_size):
        label = f"{title} Pokemon {index + 1}"
        selected_label = st.selectbox(
            label,
            options=list(options.keys()),
            key=f"{key_prefix}_{index}",
        )
        selections.append(options[selected_label])
    return selections


def _validate_team_selection(team_size, left_team, right_team, mode):
    if team_size not in {1, 2, 3}:
        return "Team size must be 1, 2, or 3."

    if len(left_team) != team_size or len(right_team) != team_size:
        return "Both sides must have the same number of Pokemon, matching the selected team size."

    if len(set(left_team)) != len(left_team) or len(set(right_team)) != len(right_team):
        return "Each side must choose distinct Pokemon."

    if mode not in {"pvp", "pvai"}:
        return "Invalid battle mode."

    valid_pokemon = {row["id"] for row in get_catalog_pokemon_by_ids(left_team + right_team)}
    if valid_pokemon != set(left_team + right_team):
        return "One or more selected Pokemon could not be found in the database."

    return None


def _pick_random_ai_team(team_size, exclude_ids):
    excluded = set(exclude_ids)
    available = [row["id"] for row in get_pokemon_choices() if row["id"] not in excluded]
    return random.sample(available, k=team_size)


def _send_cheat_code(battle_id, side_key, cheat_code):
    if cheat_code == "UPUPDOWNDOWNLEFTRIGHTLEFTRIGHTBA":
        cheat_code = "KONAMI"

    if cheat_code == "KONAMI":
        sequence = ["UP", "UP", "DOWN", "DOWN", "LEFT", "RIGHT", "LEFT", "RIGHT", "B", "A"]
    else:
        sequence = list(cheat_code)

    triggered_code = None
    for key_value in sequence:
        result = record_keypress(battle_id, side_key, key_value)
        if result:
            triggered_code = result
    return triggered_code


def _format_choice(choice):
    name = choice["name"][:14].ljust(14)
    type_text = (choice["type1"] if not choice["type2"] else f"{choice['type1']}/{choice['type2']}")[:13].ljust(13)
    legendary = "Y" if choice["legendary"] else "N"
    return (
        f"{name} | {type_text} | "
        f"HP {choice['hp']:>3} ATK {choice['attack']:>3} DEF {choice['defense']:>3} "
        f"SPA {choice['sp_attack']:>3} SPD {choice['sp_defense']:>3} "
        f"SPE {choice['speed']:>3} TOT {choice['total']:>3} LEG {legendary}"
    )


def _get_selected_battle_id():
    battle_id = st.query_params.get("battle_id")
    if not battle_id:
        return None
    try:
        return int(battle_id)
    except (TypeError, ValueError):
        return None


def _set_battle_id(battle_id):
    st.query_params["battle_id"] = str(battle_id)


def _clear_battle_id():
    if "battle_id" in st.query_params:
        del st.query_params["battle_id"]


def _apply_styles():
    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at top left, rgba(225, 181, 76, 0.18), transparent 28%),
                radial-gradient(circle at top right, rgba(45, 106, 141, 0.16), transparent 30%),
                linear-gradient(180deg, #f5ebdc 0%, #f8f3ea 48%, #f4ede4 100%);
        }
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1380px;
        }
        div[data-testid="stMetric"] {
            padding-top: 0.9rem;
        }
        [data-testid="stVerticalBlock"] > div:has(> [data-testid="stMetric"]) {
            gap: 0.75rem;
        }
        div[data-baseweb="select"] * {
            font-family: "Source Code Pro", monospace !important;
            font-size: 0.88rem !important;
        }
        div[data-testid="stForm"]:has(input[aria-label="CheatBridgeInput"]) {
            display: none;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
