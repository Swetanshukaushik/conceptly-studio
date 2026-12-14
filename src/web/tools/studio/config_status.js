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

  const pill = document.getElementById("apiKeyStatusPill");
  const geminiStatus = document.getElementById("cfg_gemini_status");
  const visualStatus = document.getElementById("cfg_visual_status");
  const falStatus = document.getElementById("cfg_fal_status");

  if (geminiStatus) {
    geminiStatus.className = cfg.gemini_active 
      ? "px-2.5 py-1 text-[11px] font-bold rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
      : "px-2.5 py-1 text-[11px] font-bold rounded-full bg-rose-500/20 text-rose-400 border border-rose-500/30 animate-pulse";
    geminiStatus.innerText = cfg.gemini_active ? "✓ Active in .env" : "⚠️ Key Missing";
  }
  if (visualStatus) {
    visualStatus.innerText = cfg.visual_configured ? "✓ Key Configured" : "⚠️ Key Missing";
    visualStatus.className = cfg.visual_configured ? "text-[10px] text-emerald-400 font-bold" : "text-[10px] text-amber-400 font-bold animate-pulse";
  }
  if (falStatus) {
    falStatus.innerText = cfg.fal_active ? "✓ Active in .env" : "Optional (Premium)";
    falStatus.className = cfg.fal_active ? "text-[10px] text-emerald-400 font-bold" : "text-[10px] text-slate-400 font-medium";
  }

  if (pill) {
    if (!cfg.gemini_active && !cfg.llm_configured) {
      pill.className = "flex items-center space-x-1.5 text-xs font-semibold px-2.5 py-1 rounded-lg border transition shadow-sm bg-amber-500/15 border-amber-500/40 text-amber-300 hover:bg-amber-500/25 animate-pulse";
      pill.innerHTML = `<span class="w-2 h-2 rounded-full bg-amber-400"></span><span>⚠️ Add Gemini Key</span>`;
    } else {
      pill.className = "flex items-center space-x-1.5 text-xs font-semibold px-2.5 py-1 rounded-lg border transition shadow-sm bg-emerald-500/10 border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/20";
      pill.innerHTML = `<span class="w-2 h-2 rounded-full bg-emerald-400"></span><span>✓ Engine Active</span>`;
    }
  }

  if (cfg.tier_catalog) { renderTierUI(); if (typeof renderJobs === 'function' && typeof allJobs !== 'undefined' && allJobs.length) renderJobs(); }

  updateTierBanner();
  lucide.createIcons();
}
