// INTRUSHIELD V3 - frontend logic (plain JavaScript, no libraries)
const API_BASE = "";
const MAX_BYTES = 250 * 1024 * 1024;
const state = { file: null, result: null, featureNames: [], classMapping: {} };
const $ = (id) => document.getElementById(id);
const PAGE_TITLES = { overview: "Overview", analyze: "Analyze Traffic", intelligence: "Intelligence", reports: "Reports" };
const ICON_CHECK = '<svg class="icon sm"><use href="#i-check"/></svg>';
const ICON_X = '<svg class="icon sm"><use href="#i-x"/></svg>';

// ---------- Navigation ----------
function showPage(name) {
  document.querySelectorAll(".page").forEach((p) => p.classList.toggle("active", p.id === "page-" + name));
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.page === name));
  $("pageTitle").textContent = PAGE_TITLES[name];
}
document.querySelectorAll(".nav-item").forEach((b) => b.addEventListener("click", () => showPage(b.dataset.page)));
document.querySelectorAll("[data-goto]").forEach((b) => b.addEventListener("click", () => showPage(b.dataset.goto)));

// ---------- Model status (real /health and /model-info) ----------
function setStatus(kind, text) {
  ["sideStatusDot", "topStatusDot"].forEach((id) => ($(id).className = "dot " + (kind === "processing" ? "" : kind)));
  $("sideStatusText").textContent = text.replace("Model ", "");
  $("topStatusText").textContent = text;
}
async function loadModelInfo() {
  try {
    const health = await (await fetch(API_BASE + "/health")).json();
    if (!health.model_loaded) throw new Error("model not loaded");
    setStatus("online", state.result ? "Analysis Completed" : "Model Online");
    $("sideModelMeta").textContent = health.classes + " classes · " + health.features + " features";
    $("engClasses").textContent = health.classes;
    $("engFeatures").textContent = health.features;
    $("engStatus").innerHTML = '<span class="pill safe">ONLINE</span>';
    const info = await (await fetch(API_BASE + "/model-info")).json();
    state.featureNames = info.feature_names;
    state.classMapping = info.class_mapping;
    drawCoverage();
  } catch (err) {
    setStatus("offline", "Model Offline");
    $("engStatus").innerHTML = '<span class="pill attack">OFFLINE</span>';
  }
}
function drawCoverage() {
  const ids = Object.keys(state.classMapping).sort((a, b) => a - b);
  const isB = (i) => state.classMapping[i].toUpperCase() === "BENIGN";
  const item = (i) => `<div class="coverage-item"><i class="swatch ${isB(i) ? "safe" : "danger"}"></i>${escapeHtml(state.classMapping[i])}</div>`;
  $("coverageBenign").innerHTML = ids.filter(isB).map(item).join("");
  $("coverageGrid").innerHTML = ids.filter((i) => !isB(i)).map(item).join("");
}

// ---------- File selection ----------
const dropZone = $("dropZone"), fileInput = $("fileInput");
dropZone.addEventListener("click", () => fileInput.click());
dropZone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileInput.click(); } });
fileInput.addEventListener("change", () => { if (fileInput.files[0]) handleFile(fileInput.files[0]); });
["dragenter", "dragover"].forEach((ev) => dropZone.addEventListener(ev, (e) => { e.preventDefault(); dropZone.classList.add("dragover"); }));
["dragleave", "drop"].forEach((ev) => dropZone.addEventListener(ev, (e) => { e.preventDefault(); dropZone.classList.remove("dragover"); }));
dropZone.addEventListener("drop", (e) => { if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]); });
$("removeBtn").addEventListener("click", removeFile);
$("analyzeBtn").addEventListener("click", analyzeFile);

async function handleFile(file) {
  hideMessages();
  if (!file.name.toLowerCase().endsWith(".csv")) { removeFile(); showError("Please upload a .csv file."); return; }
  if (file.size > MAX_BYTES) { removeFile(); showError("File exceeds the 250 MB limit."); return; }
  state.file = file;
  $("fileCard").hidden = false;
  $("fileName").textContent = file.name;
  $("analyzeBtn").disabled = false;
  setCompat("Checking...", "");
  // Only the first 200 KB is read for the header; row count comes from the server after analysis.
  const head = await file.slice(0, 200000).text();
  const columns = head.split(/\r?\n/)[0].split(",").map((c) => c.trim().replace(/^"|"$/g, ""));
  $("fileMeta").textContent = formatSize(file.size) + " · .csv · " + columns.length + " columns · rows counted by server";
  const missing = state.featureNames.filter((f) => !columns.includes(f));
  $("missingList").textContent = missing.length ? "Missing: " + missing.slice(0, 8).join(", ") + (missing.length > 8 ? " …" : "") : "";
  if (state.featureNames.length === 0) setCompat("Could not verify features (server offline?)", "");
  else if (missing.length === 0) setCompat(ICON_CHECK + " Compatible - all " + state.featureNames.length + " features found", "ok");
  else setCompat(ICON_X + " Missing required features (" + missing.length + ")", "bad");
}
function setCompat(html, kind) { $("fileCompat").innerHTML = html; $("fileCompat").className = "file-compat " + kind; }
function removeFile() { state.file = null; fileInput.value = ""; $("fileCard").hidden = true; hideMessages(); }

// ---------- Analyze ----------
async function analyzeFile() {
  if (!state.file) return;
  hideMessages();
  setLoading(true);
  setStatus("processing", "Processing");
  const formData = new FormData();
  formData.append("file", state.file);
  try {
    const response = await fetch(API_BASE + "/predict", { method: "POST", body: formData });
    const result = await response.json().catch(() => ({ success: false, error: "Unexpected server response (HTTP " + response.status + ")." }));
    if (!result.success) {
      let msg = result.error;
      if (result.missing_features) msg += " Missing: " + result.missing_features.slice(0, 6).join(", ") + (result.missing_features.length > 6 ? ", ..." : "");
      showError(msg);
    } else {
      state.result = result;
      updateDashboard(result);
      $("successBox").textContent = "Analysis complete. " + result.rows_analyzed.toLocaleString() + " network flows classified in " + result.processing_time_seconds + " s. View the Overview page for results.";
      $("successBox").hidden = false;
    }
  } catch (err) {
    showError("Could not reach the server. Is backend/app.py running?");
  }
  setLoading(false);
  loadModelInfo();   // refreshes status: "Analysis Completed" / "Model Online" / "Model Offline"
}
function setLoading(on) {
  $("analyzeBtn").disabled = on;
  $("spinner").hidden = !on;
  $("progress").hidden = !on;   // indeterminate bar: no fake percentages
  $("analyzeLabel").textContent = on ? "Analyzing..." : "Analyze Traffic";
}

// ---------- Dashboard ----------
function updateDashboard(r) {
  const total = r.rows_analyzed;
  const bp = (r.benign_count / total) * 100, ap = (r.attack_count / total) * 100;
  $("overviewEmpty").hidden = true;
  $("totalFlows").textContent = total.toLocaleString();
  $("totalSub").textContent = r.filename;
  $("benignCount").textContent = r.benign_count.toLocaleString();
  $("benignSub").textContent = bp.toFixed(1) + "% of traffic";
  $("attackCount").textContent = r.attack_count.toLocaleString();
  $("attackSub").textContent = ap.toFixed(1) + "% of traffic";
  $("avgConfidence").textContent = (r.average_probability * 100).toFixed(1) + "%";
  $("benignVal").textContent = r.benign_count.toLocaleString();
  $("attackVal").textContent = r.attack_count.toLocaleString();
  $("benignPct").textContent = bp.toFixed(1) + "%";
  $("attackPct").textContent = ap.toFixed(1) + "%";
  $("benignBar").style.height = bp + "%";
  $("attackBar").style.height = ap + "%";
  updateThreatDistribution(r);
  updatePredictionTable(r);
  $("metaFile").textContent = r.filename;
  $("metaRows").textContent = total.toLocaleString();
  $("metaTime").textContent = new Date(r.completed_at).toLocaleString();
  $("metaDur").textContent = r.processing_time_seconds + " s";
  $("metaModel").textContent = r.model_name;
  ["exportCsvBtn", "exportSummaryBtn", "exportReportBtn"].forEach((id) => ($(id).disabled = false));
  $("reportHint").textContent = "Latest analysis: " + total.toLocaleString() + " flows, " + r.attack_count.toLocaleString() + " attacks.";
}
function updateThreatDistribution(r) {
  const attacks = Object.entries(r.distribution).filter(([l]) => l.toUpperCase() !== "BENIGN").sort((a, b) => b[1] - a[1]);
  if (attacks.length === 0) {
    $("threatList").innerHTML = '<div class="empty-state good"><svg class="icon"><use href="#i-check"/></svg><strong>No attack classes predicted in this analysis.</strong></div>';
    return;
  }
  $("threatList").innerHTML = attacks.map(([label, count]) => `
    <div class="threat-row"><i class="swatch"></i><span>${escapeHtml(label)}</span>
      <span class="threat-count">${count.toLocaleString()} · ${((count / r.rows_analyzed) * 100).toFixed(2)}%</span>
      <div class="threat-bar"><div style="width:${(count / attacks[0][1]) * 100}%"></div></div></div>`).join("");
}
function updatePredictionTable(r) {
  $("recentBody").innerHTML = r.predictions.map((p) => {
    const atk = p.status === "ATTACK";
    return `<tr><td class="num">${p.record}</td><td>${escapeHtml(p.predicted_class)}</td><td class="num">${(p.probability * 100).toFixed(1)}%</td>
      <td><span class="pill ${atk ? "attack" : "safe"}">${atk ? "ATTACK" : "SAFE"}</span></td></tr>`;
  }).join("");
}

// ---------- Exports ----------
function downloadBlob(filename, text, type) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([text], { type }));
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}
function exportPredictions() {   // full file generated by the server for ALL records
  if (!state.result) return;
  const link = document.createElement("a");
  link.href = API_BASE + "/download/" + state.result.result_id;
  link.click();
}
function sortedDist(r) { return Object.entries(r.distribution).sort((a, b) => b[1] - a[1]); }
function exportSummary() {
  const r = state.result; if (!r) return;
  const pct = (n) => ((n / r.rows_analyzed) * 100).toFixed(2);
  const rows = [["metric", "value"], ["filename", r.filename], ["completed_at", r.completed_at], ["model", r.model_name],
    ["rows_analyzed", r.rows_analyzed], ["benign_count", r.benign_count], ["attack_count", r.attack_count],
    ["benign_percent", pct(r.benign_count)], ["attack_percent", pct(r.attack_count)],
    ["mean_prediction_probability", r.average_probability], ["processing_time_seconds", r.processing_time_seconds],
    ...sortedDist(r).map(([l, n]) => ["class: " + l, n])];
  downloadBlob("intrushield_summary.csv", rows.map((x) => x.map((v) => '"' + String(v).replace(/"/g, '""') + '"').join(",")).join("\n"), "text/csv");
}
function exportReport() {
  const r = state.result; if (!r) return;
  const dist = sortedDist(r).map(([l, n]) => `| ${l} | ${n} | ${((n / r.rows_analyzed) * 100).toFixed(2)}% |`).join("\n");
  const md = [`# INTRUSHIELD V3 Analysis Report`, ``, `- File: ${r.filename}`, `- Completed: ${r.completed_at}`, `- Records: ${r.rows_analyzed}`,
    `- Benign: ${r.benign_count} | Attacks: ${r.attack_count}`, `- Mean prediction probability: ${(r.average_probability * 100).toFixed(2)}% (not calibrated confidence)`,
    `- Processing time: ${r.processing_time_seconds} s`, ``, `## Class distribution`, ``, `| Class | Count | Share |`, `|---|---|---|`, dist, ``,
    `## Model`, ``, `${r.model_name}, multiclass, ${state.featureNames.length} features, ${Object.keys(state.classMapping).length} classes, CICIDS2017, Scikit-learn.`, ``,
    `## Limitations`, ``, `- Evaluated on CICIDS2017; real-world performance may differ.`, `- Input is uploaded CSV flow data, not live capture.`,
    `- Predictions are model outputs, not definitive security verdicts.`, `- No confusion matrix is included: it requires ground-truth labels.`].join("\n");
  downloadBlob("intrushield_report.md", md, "text/markdown");
}
$("exportCsvBtn").addEventListener("click", exportPredictions);
$("exportSummaryBtn").addEventListener("click", exportSummary);
$("exportReportBtn").addEventListener("click", exportReport);

// ---------- Helpers ----------
function showError(msg) { $("errorBox").textContent = msg; $("errorBox").hidden = false; }
function hideMessages() { $("errorBox").hidden = true; $("successBox").hidden = true; }
function formatSize(b) { return b > 1048576 ? (b / 1048576).toFixed(1) + " MB" : (b / 1024).toFixed(1) + " KB"; }
function escapeHtml(s) { return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }

loadModelInfo();
