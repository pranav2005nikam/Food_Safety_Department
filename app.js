/* Food Safety Department Portal - Client-Side Enhancements */
(function () {
  "use strict";

  const SAMPLES = {
    fail: {
      establishment: "Downtown Noodle House",
      category: "Pest Infestation",
      report_text:
        "Multiple customers reported vomiting and suspected food poisoning after dinner. During inspection we saw cockroaches near the raw chicken prep table, mold on stored sauce containers, dirty kitchen floors with grease buildup, and an overflowing garbage bin with no lid."
    },
    improve: {
      establishment: "Corner Fresh Bakery",
      category: "Temperature / Storage",
      report_text:
        "Refrigerator display felt slightly warm and milk cartons were lukewarm. Missing temperature log sheet for the morning shift, soap low at handwashing station, and peeling paint near the back storage room. Otherwise dining area was clean."
    },
    pass: {
      establishment: "Harborview Organic Cafe",
      category: "Routine Inspection",
      report_text:
        "Clean kitchen and spotless prep counters. Cold chain intact with proper temperature logs, fresh ingredients properly stored and labeled correctly. Valid license displayed, staff trained and wearing gloves and hairnets, pest-free storage room. Passed inspection with no issues found."
    }
  };

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text == null ? "" : String(text);
    return div.innerHTML;
  }

  function statusSlug(verdict) {
    const v = String(verdict || "").toLowerCase();
    if (v === "pass") return "pass";
    if (v === "fail") return "fail";
    return "improve";
  }

  function riskColor(score) {
    if (score >= 62) return "#dc2626";
    if (score >= 30) return "#d97706";
    return "#059669";
  }

  function renderFindings(findings) {
    if (!findings || !findings.length) {
      return '<p class="muted">No specific hazard keywords flagged. Add more observation details for higher confidence.</p>';
    }
    return (
      '<ul class="findings-list">' +
      findings
        .map((f) => {
          const sev = String(f.severity || "Minor");
          const cls = sev.toLowerCase();
          const weight = Number(f.weight || 0);
          const sign = weight > 0 ? "+" : "";
          const terms = (f.matched_terms || []).map(escapeHtml).join(", ");
          return (
            `<li class="finding-item finding-${escapeHtml(cls)}">` +
            `<div class="finding-head">` +
            `<span class="sev-pill sev-${escapeHtml(cls)}">${escapeHtml(sev)}</span>` +
            `<strong>${escapeHtml(f.label)}</strong>` +
            `<span class="finding-weight">${sign}${weight}</span>` +
            `</div>` +
            `<div class="finding-meta">${escapeHtml(f.category)} &middot; Matched: <em>${terms}</em></div>` +
            `</li>`
          );
        })
        .join("") +
      "</ul>"
    );
  }

  function renderRecommendations(recs) {
    if (!recs || !recs.length) return "";
    return '<ul class="recs-list">' + recs.map((r) => `<li>${escapeHtml(r)}</li>`).join("") + "</ul>";
  }

  // Demo account autofill on /login
  document.querySelectorAll("[data-fill-email]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const emailInput = document.getElementById("email");
      const passInput = document.getElementById("password");
      if (emailInput && passInput) {
        emailInput.value = btn.getAttribute("data-fill-email") || "";
        passInput.value = btn.getAttribute("data-fill-pass") || "";
        emailInput.focus();
      }
    });
  });

  // Sample buttons on /ai-checker
  document.querySelectorAll("[data-sample]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.getAttribute("data-sample");
      const sample = SAMPLES[key];
      if (!sample) return;
      const est = document.getElementById("establishment");
      const cat = document.getElementById("category");
      const txt = document.getElementById("report_text");
      if (est) est.value = sample.establishment;
      if (cat) cat.value = sample.category;
      if (txt) txt.value = sample.report_text;
    });
  });

  // Live AI preview on /submit
  const previewBtn = document.getElementById("previewAiBtn");
  if (previewBtn) {
    previewBtn.addEventListener("click", async () => {
      const desc = (document.getElementById("description")?.value || "").trim();
      const cat = document.getElementById("category")?.value || "General Complaint";
      const est = (document.getElementById("establishment_name")?.value || "").trim();
      const statusEl = document.getElementById("previewAiStatus");
      const box = document.getElementById("previewAiResult");

      if (!desc) {
        statusEl.textContent = "Please write a report description first.";
        return;
      }

      statusEl.textContent = "Analyzing report with AI...";
      previewBtn.disabled = true;

      try {
        const resp = await fetch("/api/ai-check", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ report_text: desc, category: cat, establishment: est })
        });
        const data = await resp.json();
        const color = riskColor(Number(data.risk_score || 0));
        const slug = statusSlug(data.verdict);

        box.innerHTML =
          `<div class="ai-panel-header">` +
          `<div><span class="eyebrow-sm">Live AI Preview</span><h2 class="verdict-text-${slug}">${escapeHtml(data.verdict)}</h2></div>` +
          `<div class="score-circle" style="--ring-color:${color}"><strong>${Number(data.risk_score || 0)}</strong><small>/100</small></div>` +
          `</div>` +
          `<div class="risk-meter"><div class="risk-meter-fill" style="width:${Number(data.risk_score || 0)}%; background:${color}"></div></div>` +
          `<div class="risk-meter-labels"><span>Safe (0)</span><span>Confidence: <strong>${Number(data.confidence || 0)}%</strong></span><span>Critical (100)</span></div>` +
          `<p class="ai-summary-text">${escapeHtml(data.summary)}</p>` +
          `<h3>Detected Signals</h3>${renderFindings(data.findings)}` +
          `<h3>Recommended Actions</h3>${renderRecommendations(data.recommendations)}`;
        box.classList.remove("hidden");
        statusEl.textContent = "AI preview ready.";
      } catch (err) {
        statusEl.textContent = "Unable to preview right now. Submit the form to run the check.";
      } finally {
        previewBtn.disabled = false;
      }
    });
  }
})();
