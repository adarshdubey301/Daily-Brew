async function loadAnalytics() {
  const metricsGrid = document.getElementById("metrics-grid");
  const providerInfo = document.getElementById("provider-info");
  const cacheChart = document.getElementById("cache-chart");

  try {
    const res = await fetch("/api/analytics");
    const data = await res.json();

    const cards = [
      ["Total Questions", data.total_questions],
      ["LLM API Calls", data.total_llm_calls],
      ["Cache Hits", data.cache_hits],
      ["Cache Misses", data.cache_misses],
      ["Cache Hit Rate", `${data.cache_hit_rate_percent}%`],
      ["Order Shortcuts", data.order_shortcuts],
      ["Avg Input Tokens", data.avg_input_tokens],
      ["Avg Output Tokens", data.avg_output_tokens],
      ["Avg Latency", `${data.avg_latency_s} s`],
      ["Estimated API Cost", `₹${data.estimated_cost_inr}`],
    ];

    metricsGrid.innerHTML = "";
    cards.forEach(([label, val]) => {
      const card = document.createElement("div");
      card.className = "metric-card";
      card.innerHTML = `<div class="metric-label">${label}</div><div class="metric-value">${val}</div>`;
      metricsGrid.appendChild(card);
    });

    const cfg = data.provider_config || {};
    providerInfo.textContent = `Provider: ${cfg.provider || "N/A"} | Model: ${cfg.model || "N/A"} | API Key Configured: ${cfg.configured ? "Yes" : "No"}`;

    if (data.total_questions === 0) {
      cacheChart.innerHTML = '<div class="empty-state">No chat traffic recorded yet. Ask Brew Buddy a question to see live analytics.</div>';
    } else {
      const llmPct = Math.round((data.total_llm_calls / data.total_questions) * 100);
      const savedPct = 100 - llmPct;
      cacheChart.innerHTML = `
        <div style="margin-bottom:14px;">
          <div style="display:flex;justify-content:space-between;"><span>Paid LLM Calls (${data.total_llm_calls})</span><strong>${llmPct}%</strong></div>
          <div class="bar-track"><div class="bar-fill" style="width:${llmPct}%"></div></div>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;"><span>Zero-Token Responses: Cache + Shortcuts (${data.total_questions - data.total_llm_calls})</span><strong>${savedPct}%</strong></div>
          <div class="bar-track"><div class="bar-fill gold" style="width:${savedPct}%"></div></div>
        </div>
      `;
    }
  } catch (_) {
    metricsGrid.innerHTML = '<div class="status-error">Failed to load analytics data.</div>';
  }
}

async function loadEvaluation() {
  const compWrap = document.getElementById("comparison-wrap");
  const evalListWrap = document.getElementById("eval-results-wrap");

  try {
    const res = await fetch("/api/evaluation/results");
    const data = await res.json();

    if (!data.available || !data.comparison) {
      compWrap.innerHTML = '<div class="empty-state">No evaluation run recorded yet. Configure an API key in <code>.env</code> and click "Run 15-Question Evaluation" or run <code>python -m backend.evaluation</code>.</div>';
      evalListWrap.innerHTML = "";
      return;
    }

    const comp = data.comparison;
    const rows = comp.rows || [];
    let html = `<p style="margin-bottom:12px;color:var(--muted);">Status: <strong>${comp.status}</strong> | Model: <code>${comp.model}</code></p>`;
    html += `<div class="table-wrap"><table><thead><tr>
      <th>Version</th><th>Avg Input Tokens</th><th>Avg Output Tokens</th>
      <th>Est. Cost / 1,000 Qs (₹)</th><th>Avg Latency (s)</th><th>Good Answers / 15</th>
    </tr></thead><tbody>`;

    rows.forEach((r) => {
      html += `<tr>
        <td><strong>${r.version}</strong></td>
        <td>${r.avg_input_tokens}</td>
        <td>${r.avg_output_tokens}</td>
        <td>₹${r.estimated_cost_per_1000_inr}</td>
        <td>${r.avg_latency_s}</td>
        <td>${r.good_answers !== null && r.good_answers !== undefined ? `${r.good_answers} / 15` : "Manual review pending"}</td>
      </tr>`;
    });
    html += "</tbody></table></div>";
    compWrap.innerHTML = html;

    const improved = data.improved_results || [];
    if (improved.length > 0) {
      let listHtml = '<div class="table-wrap"><table><thead><tr><th>#</th><th>Question</th><th>Retrieved KB</th><th>Tokens (In/Out)</th><th>Status</th></tr></thead><tbody>';
      improved.forEach((item, idx) => {
        const status = item.error ? `Error: ${item.error}` : item.shortcut_used ? "Order Shortcut" : item.llm_called ? "LLM" : "Fallback";
        listHtml += `<tr>
          <td>${idx + 1}</td>
          <td>${item.question}</td>
          <td>${(item.retrieved_ids || []).join(", ") || "—"}</td>
          <td>${item.input_tokens} / ${item.output_tokens}</td>
          <td>${status}</td>
        </tr>`;
      });
      listHtml += "</tbody></table></div>";
      evalListWrap.innerHTML = listHtml;
    }
  } catch (_) {
    compWrap.innerHTML = '<div class="status-error">Unable to load evaluation results.</div>';
  }
}

document.addEventListener("DOMContentLoaded", () => {
  loadAnalytics();
  loadEvaluation();

  const runBtn = document.getElementById("run-eval-btn");
  const evalStatus = document.getElementById("eval-run-status");
  if (runBtn) {
    runBtn.addEventListener("click", async () => {
      runBtn.disabled = true;
      evalStatus.textContent = "Running 15-question evaluation (baseline + improved)...";
      try {
        const res = await fetch("/api/evaluation/run", { method: "POST" });
        const data = await res.json();
        evalStatus.textContent = `Evaluation finished with status: ${data.status}`;
        await loadEvaluation();
      } catch (_) {
        evalStatus.textContent = "Failed to run evaluation.";
      } finally {
        runBtn.disabled = false;
      }
    });
  }
});
