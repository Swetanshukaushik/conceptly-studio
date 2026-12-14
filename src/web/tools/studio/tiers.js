// Studio page: tiers (split from index.html; classic script, shares the page's globals, loaded in order)
// ================= Tiers (data comes from config/tiers.json) =================
const TIER_ACCENT = {
  emerald: { border: "has-[:checked]:border-emerald-500", text: "text-emerald-400", chip: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30", btn: "bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300 border-emerald-500/30", box: "border-emerald-500/30" },
  blue:    { border: "has-[:checked]:border-blue-500",    text: "text-blue-400",    chip: "bg-blue-500/10 text-blue-400 border-blue-500/30",       btn: "bg-blue-500/10 hover:bg-blue-500/20 text-blue-300 border-blue-500/30",       box: "border-blue-500/30" },
  amber:   { border: "has-[:checked]:border-amber-400",   text: "text-amber-400",   chip: "bg-amber-500/10 text-amber-400 border-amber-500/30",     btn: "bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border-amber-500/30",   box: "border-amber-500/30" },
  violet:  { border: "has-[:checked]:border-violet-500",  text: "text-violet-400",  chip: "bg-violet-500/10 text-violet-400 border-violet-500/30",  btn: "bg-violet-500/10 hover:bg-violet-500/20 text-violet-300 border-violet-500/30", box: "border-violet-500/30" },
};

function tierList() { return (systemConfig && systemConfig.tier_catalog) ? systemConfig.tier_catalog.tiers : []; }

function tierStatusFor(key) { return (systemConfig && systemConfig.tiers && systemConfig.tiers[key]) || null; }

// Map any stored value (including legacy TIER_* names) to a configured tier key.
function resolveTierKey(value) {
  const needle = String(value || "").toUpperCase();
  const list = tierList();
  for (const t of list) {
    if (needle === t.key.toUpperCase() || (t.aliases || []).map(a => a.toUpperCase()).includes(needle)) return t.key;
  }
  return list.length ? systemConfig.tier_catalog.default_tier : "free";
}

function tierStateBadge(t, compact) {
  const st = tierStatusFor(t.key);
  const size = compact ? "px-1.5 py-0.5 text-[8px]" : "px-2 py-0.5 text-[9px]";
  if (t.status !== "available") {
    return `<span class="${size} rounded font-mono font-bold bg-slate-700/60 text-slate-300 border border-slate-600/50" title="${t.status_note || t.status}">${(t.status_note || t.status).toUpperCase()}</span>`;
  }
  const ok = st ? st.enabled : true;
  return ok
    ? `<span onclick="event.stopPropagation(); openApiKeyModal()" class="cursor-pointer ${size} rounded font-mono font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30" title="${st ? st.tooltip : ''}">● Enabled</span>`
    : `<span onclick="event.stopPropagation(); openApiKeyModal()" class="cursor-pointer ${size} rounded font-mono font-bold bg-rose-500/20 text-rose-300 border border-rose-500/30" title="${st ? st.tooltip : ''}">🔒 Disabled</span>`;
}

function renderTierUI() {
  const list = tierList();
  if (!list.length) return;

  // Create modal: keep the current choice across re-renders
  const sel = document.getElementById("tierSelector");
  if (sel) {
    const prev = document.querySelector('input[name="generation_tier"]:checked');
    const chosen = prev ? prev.value : systemConfig.tier_catalog.default_tier;
    sel.innerHTML = list.map(t => {
      const a = TIER_ACCENT[t.accent] || TIER_ACCENT.emerald;
      const locked = t.status !== "available";
      return `<label class="relative flex flex-col justify-between p-2.5 rounded-xl transition border border-transparent has-[:checked]:bg-brand-card ${a.border} text-center min-h-[96px] ${locked ? 'opacity-60 cursor-not-allowed' : 'cursor-pointer hover:border-brand-border/80'}">
        <input type="radio" name="generation_tier" value="${t.key}" ${t.key === chosen && !locked ? 'checked' : ''} ${locked ? 'disabled' : ''} class="hidden">
        <div class="text-xl mb-0.5">${t.icon}</div>
        <div class="text-xs font-bold text-white">${t.label}</div>
        <div class="text-[10px] text-slate-400 leading-tight mb-1">${t.subtitle || ''}</div>
        <div class="flex items-center justify-center space-x-1.5">
          <span class="text-[10px] font-mono ${a.text}">${t.price_label}</span>
          ${tierStateBadge(t, true)}
        </div>
      </label>`;
    }).join("");
    sel.querySelectorAll('input[name="generation_tier"]').forEach(r => r.addEventListener('change', updateTierBanner));
  }

  // Pricing modal
  const cards = document.getElementById("pricingTierCards");
  if (cards) {
    cards.innerHTML = list.map(t => {
      const a = TIER_ACCENT[t.accent] || TIER_ACCENT.emerald;
      const available = t.status === "available";
      return `<div class="p-4 rounded-2xl bg-brand-dark border ${a.box} flex flex-col space-y-3 ${available ? '' : 'opacity-80'}">
        <div class="flex items-start justify-between">
          <div>
            <div class="text-base font-bold ${a.text}">${t.icon} ${t.label}</div>
            <div class="text-[11px] text-slate-400">${t.subtitle || ''}</div>
          </div>
          ${tierStateBadge(t, false)}
        </div>
        <div class="text-lg font-mono font-bold text-white">${t.price_label}<span class="text-[10px] text-slate-400 font-normal"> / reel</span></div>
        <p class="text-xs text-slate-300">${t.tagline}</p>
        <p class="text-[11px] text-slate-400 leading-relaxed">${t.summary}</p>
        <ul class="text-[11px] text-slate-300 space-y-1 flex-1">${t.highlights.map(h => `<li>• ${h}</li>`).join("")}</ul>
        <button ${available ? `onclick="selectTierAndOpen('${t.key}')"` : 'disabled'} class="w-full py-1.5 px-3 rounded-xl text-xs font-semibold border transition ${available ? a.btn : 'bg-slate-800/60 text-slate-500 border-slate-700 cursor-not-allowed'}">
          ${available ? `Use ${t.label} &rarr;` : (t.status_note || t.status)}
        </button>
      </div>`;
    }).join("");
  }

  // About modal
  const about = document.getElementById("aboutTierCards");
  if (about) {
    about.innerHTML = list.map(t => {
      const a = TIER_ACCENT[t.accent] || TIER_ACCENT.emerald;
      return `<div class="p-3 bg-brand-dark rounded-xl border ${a.box} space-y-1">
        <div class="flex items-center justify-between">
          <span class="text-xs font-bold ${a.text}">${t.icon} ${t.label}</span>
          <span class="text-[10px] ${a.text} font-mono">${t.price_label}</span>
        </div>
        <p class="text-[10px] text-slate-300">${t.tagline}</p>
      </div>`;
    }).join("");
  }
  updateTierBanner();
}

function updateTierBanner() {
  const banner = document.getElementById("create_tier_info_banner");
  if (!banner) return;
  const list = tierList();
  if (!list.length) return;
  const checked = document.querySelector('input[name="generation_tier"]:checked');
  const t = list.find(x => x.key === (checked ? checked.value : systemConfig.tier_catalog.default_tier)) || list[0];
  const st = tierStatusFor(t.key);
  const isEnabled = t.status === "available" && (st ? Boolean(st.enabled) : true);

  document.getElementById("tier_info_icon").innerText = t.icon;
  document.getElementById("tier_info_title").innerText = `${t.label} (${t.price_label})`;
  document.getElementById("tier_info_desc").innerHTML = isEnabled
    ? `<span class="text-slate-300">${t.tagline}</span>`
    : `<span class="text-rose-300 font-medium">${st ? st.tooltip : ''}</span>`;
  const badgeEl = document.getElementById("tier_info_badge");
  badgeEl.className = isEnabled
    ? "px-1.5 py-0.5 rounded text-[8px] font-mono font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
    : "px-1.5 py-0.5 rounded text-[8px] font-mono font-bold bg-rose-500/20 text-rose-300 border border-rose-500/30";
  badgeEl.innerHTML = isEnabled ? "● Enabled" : "🔒 Disabled";
  const btnEl = document.getElementById("tier_info_btn");
  btnEl.className = isEnabled
    ? "shrink-0 ml-3 px-2.5 py-1 text-[11px] font-bold rounded-lg border transition bg-emerald-500/10 text-emerald-300 border-emerald-500/30"
    : "shrink-0 ml-3 px-2.5 py-1 text-[11px] font-bold rounded-lg border transition bg-rose-500/20 text-rose-300 border-rose-500/40 hover:bg-rose-500/30";
  btnEl.innerHTML = isEnabled ? "✓ Ready" : "Configure Key &rarr;";
  const hint = document.getElementById("create_cost_hint");
  if (hint) hint.textContent = `${t.label}: ${t.price_label} per reel`;
}

function updateAdvancedSummary() {
  const el = document.getElementById("advanced_summary");
  if (!el) return;
  const eng = document.querySelector('input[name="script_generator"]:checked');
  const av = document.getElementById("avatar_id");
  const engLabel = {CLAUDE_CODE: "Claude Code (dev)", CLAUDE: "Claude", AUTO: "Auto", GEMINI: "Gemini", OPENAI: "OpenAI"}[eng ? eng.value : "CLAUDE"] || "Claude";
  const avLabel = av && av.value !== "AUTO" ? av.options[av.selectedIndex].text.replace(/^\S+\s/, "").split(" (")[0] : "Auto";
  el.textContent = `Script engine: ${engLabel} · Teacher: ${avLabel}`;
}

function selectTierAndOpen(tierKey) {
  closeModal('pricingModal');
  openCreateModal();
  const radio = document.querySelector(`input[name="generation_tier"][value="${tierKey}"]`);
  if (radio && !radio.disabled) {
    radio.checked = true;
    updateTierBanner();
  }
}

function openApiKeyModal() { 
  checkApiConfiguration();
  openModal("apiKeyModal"); 
}

function getTierBadgeHtml(tier) {
  const key = resolveTierKey(tier);
  const t = tierList().find(x => x.key === key);
  const a = TIER_ACCENT[(t && t.accent) || "emerald"] || TIER_ACCENT.emerald;   // a tier with a colour the page does not know still gets a badge
  const label = t ? `${t.icon} ${t.label}` : "⚡ Free";
  return `<span class="px-2 py-0.5 text-[10px] font-bold rounded-md border ${a.chip}">${label}</span>`;
}
