"use strict";

// ---------- state ----------
const state = {
  role: "data_science_genai",
  jdMode: "text",
  provider: "",          // "" = auto
  lastHtml: "",
  lastMarkdown: "",
  lastSections: null,
};

// ---------- helpers ----------
const $ = (sel) => document.querySelector(sel);

function show(id, visible) {
  $(id).hidden = !visible;
}

function setBusy(loading) {
  $("#btn-generate").disabled = loading;
  $("#btn-estimate").disabled = loading;
  $("#loading-text").textContent =
    state.stepText || "Generating your tailored resume…";
  show("#loading", loading);
  show("#result", !loading && state.hasResult);
}

function showError(message) {
  const box = $("#error-box");
  box.textContent = message;
  show("#error-box", true);
}

function clearError() {
  show("#error-box", false);
}

function buildFormData() {
  const resumeInput = $("#resume");
  if (!resumeInput.files || !resumeInput.files[0]) {
    throw new Error("Please add your resume file first.");
  }
  const jdText = $("#jd").value.trim();
  const jdFile = $("#jd-file").files[0] || null;
  if (state.jdMode === "file" ? !jdFile : !jdText) {
    throw new Error("Please provide the job description (paste text or upload a file).");
  }
  const key = $("#apikey").value.trim();
  if (!key) {
    throw new Error("Please enter your API key.");
  }

  const fd = new FormData();
  fd.append("resume", resumeInput.files[0]);
  fd.append("role_stream", state.role);
  fd.append("jd_text", jdText);
  fd.append("constraints", $("#constraints").value.trim());
  fd.append("api_key", key);
  fd.append("provider", state.provider);
  if (jdFile) fd.append("jd_file", jdFile);
  return fd;
}

async function postJSON(url, formData) {
  const res = await fetch(url, { method: "POST", body: formData });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status}).`);
  }
  return data;
}

function download(filename, content, mime) {
  const blob = new Blob([content], { type: mime });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(a.href);
}

function fmtCost(cost) {
  if (cost == null) return "—";
  if (cost < 0.01) return "~$" + cost.toFixed(4);
  return "~$" + cost.toFixed(3);
}

// ---------- event wiring ----------
$("#role-group").addEventListener("click", (e) => {
  const btn = e.target.closest(".pill");
  if (!btn) return;
  document.querySelectorAll("#role-group .pill").forEach((p) => p.classList.remove("active"));
  btn.classList.add("active");
  state.role = btn.dataset.role;
});

$("#jd-mode").addEventListener("click", (e) => {
  const btn = e.target.closest(".seg-btn");
  if (!btn) return;
  state.jdMode = btn.dataset.mode;
  document.querySelectorAll("#jd-mode .seg-btn").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");
  show("#jd", state.jdMode === "text");
  show("#jd-drop", state.jdMode === "file");
});

$("#provider-group").addEventListener("click", (e) => {
  const btn = e.target.closest(".seg-btn");
  if (!btn) return;
  state.provider = btn.dataset.provider;
  document.querySelectorAll("#provider-group .seg-btn").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");
});

$("#toggle-key").addEventListener("click", () => {
  const input = $("#apikey");
  input.type = input.type === "password" ? "text" : "password";
});

function wireDropzone(inputId, dropId, titleId, placeholder) {
  // bare ids here (not CSS selectors), so use getElementById
  const input = document.getElementById(inputId);
  const drop = document.getElementById(dropId);

  // Clicking the dropzone opens the file dialog NATIVELY via the <label for="...">.
  // (No JS click handler needed — avoids any label/click recursion across browsers.)
  drop.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      input.click();
    }
  });
  input.addEventListener("change", () => {
    const f = input.files[0];
    document.getElementById(titleId).textContent = f ? f.name : placeholder;
    drop.classList.toggle("has-file", !!f);
  });
  drop.addEventListener("dragover", (e) => e.preventDefault());
  drop.addEventListener("drop", (e) => {
    e.preventDefault();
    if (e.dataTransfer.files.length) {
      input.files = e.dataTransfer.files;
      input.dispatchEvent(new Event("change"));
    }
  });
}
wireDropzone("resume", "resume-drop", "resume-title", "Click or drop your resume here");
wireDropzone("jd-file", "jd-drop", "jd-title", "Click or drop the JD file");

// ---------- estimate ----------
$("#btn-estimate").addEventListener("click", async () => {
  clearError();
  let fd;
  try { fd = buildFormData(); } catch (err) { showError(err.message); return; }
  $("#btn-estimate").disabled = true;
  try {
    const data = await postJSON("/api/estimate", fd);
    renderEstimate(data);
  } catch (err) {
    showError(err.message);
  } finally {
    $("#btn-estimate").disabled = false;
  }
});

function renderEstimate(data) {
  const box = $("#estimate-box");
  const rows = data.stages
    .map(
      (s) =>
        `<tr><td>${s.stage}</td><td>${s.model}</td><td>${s.input_tokens} → ${s.output_tokens}</td><td>${fmtCost(s.cost_usd)}</td></tr>`
    )
    .join("");
  box.innerHTML =
    `<table>
      <tr><th>Stage</th><th>Model</th><th>in → out tok</th><th>Cost</th></tr>
      ${rows}
      <tr class="total"><td colspan="3">Total ≈ ${data.total_tokens.toLocaleString()} tokens</td><td>${fmtCost(data.total_cost_usd)}</td></tr>
    </table>
    <div style="margin-top:6px">Provider: <strong>${data.provider}</strong></div>`;
  show("#estimate-box", true);
}

// ---------- generate ----------
$("#btn-generate").addEventListener("click", async () => {
  clearError();
  let fd;
  try { fd = buildFormData(); } catch (err) { showError(err.message); return; }
  state.hasResult = false;
  setBusy(true);
  const steps = [
    "Analyzing the job description…",
    "Matching your resume to the role…",
    "Writing your one-page resume…",
  ];
  for (const s of steps) {
    state.stepText = s;
    await new Promise((r) => setTimeout(r, 700));
    if (!state.hasResult) $("#loading-text").textContent = s;
  }
  try {
    const data = await postJSON("/api/generate", fd);
    state.hasResult = true;
    renderResult(data);
  } catch (err) {
    showError(err.message);
  } finally {
    setBusy(false);
  }
});

// ---------- result rendering ----------
function renderResult(data) {
  clearError();
  state.lastHtml = data.html;
  state.lastMarkdown = data.markdown;
  state.lastSections = data.sections || null;

  // coverage
  const cov = data.coverage || {};
  const pct = cov.score || 0;
  $("#coverage-bar").style.width = pct + "%";
  $("#coverage-num").textContent = `${pct}% (${cov.covered}/${cov.total})`;
  $("#coverage-bar").style.background =
    pct >= 70 ? "var(--good)" : pct >= 45 ? "var(--warn)" : "var(--bad)";

  // one page
  const op = data.one_page || {};
  const badge = $("#onepage-badge");
  badge.textContent = op.pass ? "✓ One page" : `✗ ${op.estimated_lines} lines`;
  badge.className = "badge big " + (op.pass ? "good" : "warn");

  // cost
  $("#cost-num").textContent = fmtCost(data.estimate && data.estimate.total_cost_usd);

  // missing keywords
  const missing = (cov.missing || []).slice(0, 20);
  if (missing.length) {
    $("#missing-chips").innerHTML = missing
      .map((m) => `<span class="chip">${escapeHtml(m)}</span>`)
      .join("");
    show("#coverage-missing", true);
  } else {
    show("#coverage-missing", false);
  }

  // preview
  $("#preview").srcdoc = data.html;

  // warnings
  const warns = (data.warnings || []).map((w) => "⚠ " + w).join("\n");
  if (warns) showError(warns);

  show("#result", true);
}

function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

// ---------- PDF (direct download via pdfmake; print dialog as fallback) ----------
function buildPdfDoc(sections) {
  const c = sections.contact || {};
  const content = [];

  const name = (c.name || "").trim();
  const contactLine = [c.phone, c.email, c.location, c.links].filter(Boolean).join(" · ");
  if (name || contactLine) {
    const header = [];
    if (name) header.push({ text: name, style: "name" });
    if (contactLine) header.push({ text: contactLine, style: "contact" });
    content.push({ alignment: "center", margin: [0, 0, 0, 4], stack: header });
  }

  const plain = (title, value) => {
    const v = (value || "").trim();
    if (!v) return;
    content.push({ text: title, style: "h2" });
    content.push({ text: v, style: "body" });
  };

  plain("Summary", sections.summary);
  plain("Skills", sections.skills);

  const exps = (sections.experience || []).filter(
    (e) => (e.title || e.company) || (e.bullets || []).length
  );
  if (exps.length) {
    content.push({ text: "Experience", style: "h2" });
    exps.forEach((exp) => {
      const left = [exp.title, exp.company].filter(Boolean).join(" – ");
      content.push({
        columns: [
          { text: left, bold: true, fontSize: 10 },
          { text: (exp.dates || "").trim(), alignment: "right", color: "#444" },
        ],
        margin: [0, 2, 0, 0],
      });
      const bullets = (exp.bullets || []).filter((b) => (b || "").trim());
      if (bullets.length) content.push({ ul: bullets, margin: [10, 1, 0, 5], style: "bullet" });
    });
  }

  const projs = (sections.projects || []).filter(
    (p) => (p.name || p.role) || (p.bullets || []).length
  );
  if (projs.length) {
    content.push({ text: "Projects", style: "h2" });
    projs.forEach((proj) => {
      const left = [proj.name, proj.role].filter(Boolean).join(" – ");
      content.push({ text: left, bold: true, fontSize: 10, margin: [0, 2, 0, 0] });
      const bullets = (proj.bullets || []).filter((b) => (b || "").trim());
      if (bullets.length) content.push({ ul: bullets, margin: [10, 1, 0, 5], style: "bullet" });
    });
  }

  plain("Education", sections.education);
  plain("Certifications", sections.certifications);

  return {
    pageSize: "A4",
    pageMargins: [36, 30, 36, 30],
    defaultStyle: { fontSize: 9.5, lineHeight: 1.3, color: "#111" },
    styles: {
      name: { fontSize: 17, bold: true, margin: [0, 0, 2, 0] },
      contact: { fontSize: 8.5, color: "#333" },
      h2: { fontSize: 10, bold: true, margin: [0, 6, 0, 2], decoration: "underline" },
      body: { margin: [0, 0, 0, 4] },
      bullet: { margin: [0, 1, 0, 0] },
    },
    content,
  };
}

function downloadPdf() {
  if (state.lastSections && window.pdfMake && window.pdfMake.vfs) {
    try {
      window.pdfMake.createPdf(buildPdfDoc(state.lastSections)).download("tailored_resume.pdf");
      return;
    } catch (err) {
      console.error("pdfmake failed, falling back to print:", err);
    }
  }
  // Fallback: browser print dialog (text-selectable Save-as-PDF).
  const w = window.open("", "_blank", "noopener");
  if (!w) {
    alert("Please allow popups, or use Download HTML and print from there.");
    return;
  }
  w.document.write(state.lastHtml);
  w.document.close();
  w.focus();
  setTimeout(() => w.print(), 250);
}

$("#btn-html").addEventListener("click", () => download("tailored_resume.html", state.lastHtml, "text/html"));
$("#btn-md").addEventListener("click", () => download("tailored_resume.md", state.lastMarkdown, "text/markdown"));
$("#btn-pdf").addEventListener("click", downloadPdf);
