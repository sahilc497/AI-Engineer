/**
 * Minimal progressive enhancement for Multi-Agent AI System
 * Vanilla JS only - No frameworks.
 */

document.addEventListener("DOMContentLoaded", () => {
    // 1. Tab Switching
    const tabButtons = document.querySelectorAll(".tab-btn");
    const tabPanes = document.querySelectorAll(".tab-pane");

    tabButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            const targetId = btn.getAttribute("data-tab");

            tabButtons.forEach(b => b.classList.remove("active"));
            tabPanes.forEach(p => p.classList.remove("active"));

            btn.classList.add("active");
            const activePane = document.getElementById(targetId);
            if (activePane) {
                activePane.classList.add("active");
            }
        });
    });

    // 2. Preset Prompt Fillers
    const promptChips = document.querySelectorAll(".prompt-chip");
    const reqTextarea = document.getElementById("requirementInput");

    promptChips.forEach(chip => {
        chip.addEventListener("click", () => {
            const prompt = chip.getAttribute("data-prompt");
            if (reqTextarea && prompt) {
                reqTextarea.value = prompt;
                reqTextarea.focus();
            }
        });
    });

    // 3. Execution Polling (if on running project page)
    const runStatusBadge = document.getElementById("runStatusBadge");
    const runId = document.body.getAttribute("data-run-id");

    if (runStatusBadge && runId && runStatusBadge.getAttribute("data-status") === "RUNNING") {
        const terminalBody = document.getElementById("terminalOutput");
        const pollInterval = setInterval(async () => {
            try {
                const res = await fetch(`/api/project/${runId}/status`);
                if (res.ok) {
                    const data = await res.json();
                    if (data.status !== "RUNNING") {
                        clearInterval(pollInterval);
                        window.location.reload();
                    } else if (data.logs && terminalBody) {
                        terminalBody.innerHTML = data.logs.map(l => `<div class="log-line">${escapeHtml(l)}</div>`).join("");
                        terminalBody.scrollTop = terminalBody.scrollHeight;
                    }
                }
            } catch (err) {
                console.warn("Status poll error:", err);
            }
        }, 2000);
    }
});

function escapeHtml(str) {
    if (!str) return "";
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
