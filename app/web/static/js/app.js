/**
 * Minimal progressive enhancement for Multi-Agent AI System
 * Vanilla JS only - No frameworks.
 */

document.addEventListener("DOMContentLoaded", () => {
    let mermaidInitialized = false;
    let diagramsRendered = false;
    let diagramRenderAttempts = 0;

    async function renderDiagramsIfNeeded() {
        if (diagramsRendered) return;
        const targets = document.querySelectorAll("#tab-diagram .mermaid-render-target");
        if (!targets.length) return;

        if (typeof window.mermaid === "undefined") {
            diagramRenderAttempts += 1;
            if (diagramRenderAttempts <= 15) {
                setTimeout(renderDiagramsIfNeeded, 200);
            } else {
                targets.forEach(target => {
                    const srcEl = document.getElementById(target.dataset.source);
                    const raw = srcEl ? srcEl.querySelector(".code-content").textContent : "";
                    target.innerHTML = `<pre class="mermaid-fallback">${escapeHtml(raw)}</pre>`;
                });
            }
            return;
        }

        if (!mermaidInitialized) {
            window.mermaid.initialize({
                startOnLoad: false,
                securityLevel: "loose",
                theme: "dark",
                themeVariables: {
                    background: "#060911",
                    primaryColor: "#1e293b",
                    primaryTextColor: "#f8fafc",
                    primaryBorderColor: "#06b6d4",
                    lineColor: "#38bdf8",
                    secondaryColor: "#111827",
                    tertiaryColor: "#0f172a",
                    clusterBkg: "#0f172a",
                    clusterBorder: "#334155",
                    edgeLabelBackground: "#0f172a",
                    textColor: "#f8fafc"
                }
            });
            mermaidInitialized = true;
        }

        let idx = 0;
        for (const target of targets) {
            const srcContainer = document.getElementById(target.dataset.source);
            const codeEl = srcContainer ? srcContainer.querySelector(".code-content") : null;
            const rawCode = codeEl ? codeEl.textContent.trim() : "";
            if (!rawCode) {
                target.innerHTML = `<span class="mermaid-loading">No diagram data available.</span>`;
                continue;
            }
            try {
                const renderId = `project_diagram_svg_${Date.now()}_${idx++}`;
                const { svg } = await window.mermaid.render(renderId, rawCode);
                target.innerHTML = svg;
            } catch (err) {
                console.warn("Mermaid render failed for", target.dataset.source, err);
                target.innerHTML = `<div style="color: #fbbf24; font-size: 0.82rem; margin-bottom: 0.5rem;">Diagram preview unavailable; showing Mermaid source:</div><pre class="mermaid-fallback">${escapeHtml(rawCode)}</pre>`;
            }
        }
        diagramsRendered = true;
    }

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
                if (targetId === "tab-diagram") {
                    requestAnimationFrame(() => requestAnimationFrame(renderDiagramsIfNeeded));
                }
            }
        });
    });

    // 1b. Diagram Source Toggle & Copy
    document.querySelectorAll(".toggle-mermaid-src").forEach(btn => {
        btn.addEventListener("click", () => {
            const target = document.getElementById(btn.getAttribute("data-target"));
            if (!target) return;
            const hidden = target.style.display === "none";
            target.style.display = hidden ? "block" : "none";
            btn.textContent = hidden ? "Hide Source" : "Source";
        });
    });

    document.querySelectorAll(".copy-mermaid-src").forEach(btn => {
        btn.addEventListener("click", async () => {
            const target = document.getElementById(btn.getAttribute("data-target"));
            const codeEl = target ? target.querySelector(".code-content") : null;
            if (!codeEl) return;
            try {
                await navigator.clipboard.writeText(codeEl.textContent);
                const prev = btn.textContent;
                btn.textContent = "Copied!";
                setTimeout(() => { btn.textContent = prev; }, 1500);
            } catch (err) {
                console.warn("Copy failed:", err);
            }
        });
    });

    // 1c. Diagram Image Downloads (SVG & PNG)
    function getDiagramSvg(sourceId) {
        const container = document.querySelector(`.mermaid-render-target[data-source="${sourceId}"]`);
        return container ? container.querySelector("svg") : null;
    }

    function triggerDownload(url, filename) {
        const link = document.createElement("a");
        link.href = url;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        link.remove();
    }

    function serializeSvg(svg) {
        const clone = svg.cloneNode(true);
        if (!clone.getAttribute("xmlns")) {
            clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
        }
        if (!clone.getAttribute("xmlns:xlink")) {
            clone.setAttribute("xmlns:xlink", "http://www.w3.org/1999/xlink");
        }
        const rect = svg.getBoundingClientRect();
        const viewBox = svg.getAttribute("viewBox");
        let width = Math.ceil(rect.width);
        let height = Math.ceil(rect.height);
        if (viewBox) {
            const parts = viewBox.split(/[\s,]+/).map(Number);
            if (parts.length === 4 && parts[2] > 0 && parts[3] > 0) {
                width = Math.max(width, Math.ceil(parts[2]));
                height = Math.max(height, Math.ceil(parts[3]));
            }
        }
        width = width || 800;
        height = height || 400;
        clone.setAttribute("width", width);
        clone.setAttribute("height", height);
        const xml = new XMLSerializer().serializeToString(clone);
        return { xml, width, height };
    }

    document.querySelectorAll(".download-mermaid-svg").forEach(btn => {
        btn.addEventListener("click", () => {
            const svg = getDiagramSvg(btn.getAttribute("data-target"));
            if (!svg) return;
            const filename = `${btn.getAttribute("data-filename") || "diagram"}.svg`;
            const { xml } = serializeSvg(svg);
            const blob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
            const url = URL.createObjectURL(blob);
            triggerDownload(url, filename);
            setTimeout(() => URL.revokeObjectURL(url), 1000);
        });
    });

    document.querySelectorAll(".download-mermaid-png").forEach(btn => {
        btn.addEventListener("click", () => {
            const svg = getDiagramSvg(btn.getAttribute("data-target"));
            if (!svg) return;
            const baseName = btn.getAttribute("data-filename") || "diagram";
            const { xml, width, height } = serializeSvg(svg);
            const dataUrl = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(xml);
            const img = new Image();
            img.crossOrigin = "anonymous";
            img.onload = () => {
                const scale = 2;
                const pad = 32;
                const canvas = document.createElement("canvas");
                canvas.width = (width + pad * 2) * scale;
                canvas.height = (height + pad * 2) * scale;
                const ctx = canvas.getContext("2d");
                ctx.fillStyle = "#060911";
                ctx.fillRect(0, 0, canvas.width, canvas.height);
                ctx.drawImage(img, pad * scale, pad * scale, width * scale, height * scale);
                try {
                    canvas.toBlob(blob => {
                        if (!blob) return;
                        const url = URL.createObjectURL(blob);
                        triggerDownload(url, `${baseName}.png`);
                        setTimeout(() => URL.revokeObjectURL(url), 1000);
                    }, "image/png");
                } catch (err) {
                    console.warn("PNG export blocked by browser canvas security; falling back to SVG:", err);
                    const blob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
                    const url = URL.createObjectURL(blob);
                    triggerDownload(url, `${baseName}.svg`);
                    setTimeout(() => URL.revokeObjectURL(url), 1000);
                }
            };
            img.onerror = () => {
                console.warn("PNG image conversion failed; falling back to SVG.");
                const blob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
                const url = URL.createObjectURL(blob);
                triggerDownload(url, `${baseName}.svg`);
                setTimeout(() => URL.revokeObjectURL(url), 1000);
            };
            img.src = dataUrl;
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
