function setupTeamSelection() {
    const addButton = document.querySelector("[data-add-slot]");
    const teamSizeInput = document.querySelector("[data-team-size-input]");
    const modeSelect = document.querySelector("#mode");
    if (!addButton || !teamSizeInput) {
        return;
    }

    function syncSetupState() {
        const isPvAi = modeSelect && modeSelect.value === "pvai";
        const teamSize = Number(teamSizeInput.value);
        const rightTitle = document.querySelector("[data-right-team-title]");
        const rightNote = document.querySelector("[data-ai-team-note]");
        const label = document.querySelector("[data-team-size-label]");

        document.querySelectorAll(".team-slot").forEach((slot) => {
            const slotIndex = Number(slot.dataset.slotIndex);
            const isRightTeamSlot = slot.hasAttribute("data-right-team-slot");
            const input = slot.querySelector("select");
            const isVisible = slotIndex <= teamSize && (!isRightTeamSlot || !isPvAi);

            slot.style.display = isVisible ? "flex" : "none";
            if (!isVisible && input) {
                input.value = "";
            }
        });

        if (rightTitle) {
            rightTitle.textContent = isPvAi ? "AI Side" : "Right Side";
        }
        if (rightNote) {
            rightNote.toggleAttribute("hidden", !isPvAi);
        }
        if (label) {
            label.textContent = `${teamSize} Pokemon per side`;
        }
        if (addButton) {
            addButton.disabled = teamSize >= 3;
        }
    }

    syncSetupState();
    addButton.addEventListener("click", () => {
        const currentSize = Number(teamSizeInput.value);
        if (currentSize < 3) {
            teamSizeInput.value = String(currentSize + 1);
            syncSetupState();
        }
    });
    if (modeSelect) {
        modeSelect.addEventListener("change", syncSetupState);
    }
}

function setupDetailToggles() {
    document.querySelectorAll("[data-toggle-details]").forEach((button) => {
        button.addEventListener("click", () => {
            const details = button.nextElementSibling;
            const nowHidden = !details.hasAttribute("hidden");
            if (nowHidden) {
                details.setAttribute("hidden", "");
                button.textContent = "More stats";
            } else {
                details.removeAttribute("hidden");
                button.textContent = "Hide stats";
            }
        });
    });
}

function setupCheatCapture() {
    const overlay = document.querySelector("[data-cheat-overlay]");
    const terminal = document.querySelector("[data-cheat-terminal]");
    if (!overlay || !terminal) {
        return;
    }

    const battleId = document.body.dataset.battleId;
    const cheatSide = document.querySelector("#cheat_side");
    const feedback = document.querySelector("[data-cheat-feedback]");
    const cheatSheet = document.querySelector("[data-cheat-sheet]");
    const recentKeys = [];

    if (cheatSheet) {
        cheatSheet.setAttribute("hidden", "");
    }

    function openOverlay() {
        overlay.removeAttribute("hidden");
        terminal.focus();
    }

    function closeOverlay() {
        overlay.setAttribute("hidden", "");
        feedback.textContent = "";
        if (cheatSheet) {
            cheatSheet.setAttribute("hidden", "");
        }
    }

    document.addEventListener("keydown", (event) => {
        if (event.key === "Tab") {
            event.preventDefault();
            if (overlay.hasAttribute("hidden")) {
                openOverlay();
            } else {
                closeOverlay();
            }
            return;
        }
        if (event.key === "Escape" && !overlay.hasAttribute("hidden")) {
            event.preventDefault();
            closeOverlay();
        }
    });

    overlay.addEventListener("click", (event) => {
        if (event.target === overlay) {
            closeOverlay();
        }
    });

    terminal.addEventListener("keydown", async (event) => {
        event.preventDefault();
        const key = event.key;
        recentKeys.push(key);
        if (recentKeys.length > 20) {
            recentKeys.shift();
        }
        terminal.textContent = recentKeys.join(" ");

        const response = await fetch(`/battles/${battleId}/keypress`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                side_key: cheatSide.value,
                key
            })
        });
        const data = await response.json();
        if (data.cheat_code) {
            if (data.cheat_code === "CHEATSHEET") {
                feedback.textContent = "Cheat sheet opened";
                if (cheatSheet) {
                    cheatSheet.removeAttribute("hidden");
                }
            } else {
                if (cheatSheet) {
                    cheatSheet.setAttribute("hidden", "");
                }
                feedback.textContent = `Activated ${data.cheat_code}`;
                window.setTimeout(() => window.location.reload(), 450);
            }
        } else {
            feedback.textContent = `Recorded ${key}`;
        }
    });
}

function setupWinnerOverlay() {
    const overlay = document.querySelector("[data-winner-overlay]");
    if (!overlay) {
        return;
    }

    function closeOverlay() {
        overlay.remove();
    }

    overlay.addEventListener("click", closeOverlay);
    document.addEventListener("keydown", closeOverlay, { once: true });
}

function setupHomeToggles() {
    document.querySelectorAll("[data-toggle-panel]").forEach((button) => {
        button.addEventListener("click", () => {
            const panel = document.getElementById(button.dataset.togglePanel);
            if (!panel) {
                return;
            }
            if (panel.hasAttribute("hidden")) {
                panel.removeAttribute("hidden");
            } else {
                panel.setAttribute("hidden", "");
            }
        });
    });
}

document.addEventListener("DOMContentLoaded", () => {
    setupTeamSelection();
    setupDetailToggles();
    setupCheatCapture();
    setupWinnerOverlay();
    setupHomeToggles();
});
