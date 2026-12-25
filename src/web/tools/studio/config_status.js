// Studio page: config status (split from index.html; classic script, shares the page's globals, loaded in order)
// ================= API Configuration & Key Status =================
async function checkApiConfiguration() {
  try {
    let res = await fetch("/api/reels/system/config-status", {
      headers: { "Authorization": `Bearer ${currentToken}` }
    });
    if (res.status === 401) {
      await loginDefaultAdmin();
      res = await fetch("/api/reels/system/config-status", {
        headers: { "Authorization": `Bearer ${currentToken}` }
      });
    }
    if (res.ok) {
      systemConfig = await res.json();
      updateConfigUI(systemConfig);
    }
  } catch (e) {
    console.warn("Could not check config status:", e);
  }
}

function updateConfigUI(cfg) {
  if (!cfg) return;
  const L = cfg.local || {}, cc = cfg.claude_code || {};
  const row = (ok, name, okText, fix, optional) => `<div class="flex items-start justify-between gap-3 p-2.5 rounded-lg bg-brand-dark/60 border border-brand-border">
      <div><div class="font-semibold text-slate-200">${name}</div>${ok ? "" : `<div class="text-[11px] text-slate-400 mt-0.5">${fix}</div>`}</div>
      <span class="shrink-0 px-2 py-0.5 rounded-full text-[10px] font-bold ${ok ? "bg-emerald-500/15 text-emerald-400" : optional ? "bg-slate-500/15 text-slate-400" : "bg-rose-500/15 text-rose-400"}">${ok ? "✓ " + okText : optional ? "Not set" : "Missing"}</span></div>`;
  const put = (id, html) => { const el = document.getElementById(id); if (el) el.innerHTML = html; };
  put("setup_required", [
    row(L.chrome, "Google Chrome", "Found", "The 3D renderer draws every frame in Chrome. Install Google Chrome, or set CHROME_PATH."),
    row(L.ffmpeg, "FFmpeg", "Found", "Encodes the video. Install it with <code>brew install ffmpeg</code>."),
    row(L.node, "Node.js", "Found", "Runs the renderer. Install it with <code>brew install node</code>."),
    row(L.kokoro, "Kokoro voice (Albie's voice)", "Installed", "Voice files go in <code>models/kokoro/</code> (kokoro-v1.0.onnx and voices-v1.0.bin)."),
  ].join(""));
  const ccOk = cc.installed && cc.logged_in;
  put("setup_engines", [
    row(ccOk, "Claude Code (free on your claude.ai plan)", "Signed in", cc.installed ? "Open Terminal, run <code>claude</code>, type <code>/login</code> and sign in." : "Install Claude Code, then run <code>claude</code> and <code>/login</code>."),
    row(cfg.anthropic_active, "Claude API (paid)", "Key found", "Add <code>ANTHROPIC_API_KEY=…</code> to <code>.env</code>, or run <code>ant auth login</code>.", true),
    row(cfg.gemini_active, "Google Gemini (paid, used by Auto fallback)", "Key found", "Add <code>GEMINI_API_KEY=…</code> to <code>.env</code>.", true),
    row(cfg.openai_active, "OpenAI (paid, used by Auto fallback)", "Key found", "Add <code>OPENAI_API_KEY=…</code> to <code>.env</code>.", true),
  ].join(""));
  put("setup_paid", [
    row(cfg.gemini_active, "Pictures and the Premium voice (Gemini)", "Key found", "Premium pictures and voice use <code>GEMINI_API_KEY</code>.", true),
    row(cfg.fal_active || cfg.kling_active, "Video clips (fal.ai or Kling)", "Key found", "Premium Video and Ultra clips need <code>FAL_KEY</code> or <code>KLING_API_KEY</code>.", true),
  ].join(""));
  const ready = L.chrome && L.ffmpeg && L.kokoro && L.node !== false && (ccOk || cfg.anthropic_active || cfg.gemini_active || cfg.openai_active);
  const pill = document.getElementById("apiKeyStatusPill");
  if (pill) pill.innerHTML = ready ? `<span class="w-2 h-2 rounded-full bg-emerald-400"></span><span>Ready</span>` : `<span class="w-2 h-2 rounded-full bg-amber-400 animate-pulse"></span><span>Setup needed</span>`;

  if (cfg.tier_catalog) { renderTierUI(); if (typeof renderJobs === 'function' && typeof allJobs !== 'undefined' && allJobs.length) renderJobs(); }

  updateTierBanner();
  lucide.createIcons();
}
