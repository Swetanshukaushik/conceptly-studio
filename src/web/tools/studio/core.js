// Studio page: core (split from index.html; classic script, shares the page's globals, loaded in order)
let currentToken = localStorage.getItem("token") || "";
let activeJob = null;
let allJobs = [];
let systemConfig = null;
let searchQuery = "";
let selectedSubject = "ALL";
let selectedStatus = "ALL";
let selectedTier = "ALL";
let selectedDate = "all";   // all | today | week | month | year

// The server stores times in UTC without a zone mark; read them as UTC, not as local time.
function jobTime(j) {
  const v = j.created_at || "";
  return new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(v) ? v : v + "Z");
}
function rangeStart(range) {
  if (range === "all") return new Date(0);
  const d = new Date(); d.setHours(0, 0, 0, 0);
  if (range === "week") d.setDate(d.getDate() - ((d.getDay() + 6) % 7));   // weeks start on Monday
  else if (range === "month") d.setDate(1);
  else if (range === "year") d.setMonth(0, 1);
  return d;
}
const DATE_LABEL = { all: "in all", today: "today", week: "this week", month: "this month", year: "this year" };
let currentViewMode = "table"; // 'grouped' or 'table'; table is the default
let collapsedSubjects = {};

async function init() {
  initTheme();
  lucide.createIcons();
  let savedView = "table";
  try { savedView = localStorage.getItem("viewMode") || "table"; } catch (e) {}
  setViewMode(savedView === "grouped" ? "grouped" : "table");
  if (!currentToken) {
    await loginDefaultAdmin();
  } else {
    try {
      const testRes = await fetch("/api/auth/me", {
        headers: { "Authorization": `Bearer ${currentToken}` }
      });
      if (!testRes.ok) {
        console.warn("Stored token expired or invalid, auto-refreshing login...");
        await loginDefaultAdmin();
      } else {
        renderAuth();
      }
    } catch (e) {
      await loginDefaultAdmin();
    }
  }
  await checkApiConfiguration();
  initTierSelectors();
  await fetchJobs();
  loadSpend();
  setInterval(fetchJobs, 4000);
  setInterval(loadSpend, 30000);
}

async function loadSpend() {
  const el = document.getElementById("spend_panel");
  if (!el || !currentToken) return;
  try {
    const res = await fetch("/api/reels/system/spend", { headers: { "Authorization": `Bearer ${currentToken}` } });
    if (!res.ok) return;
    const r = await res.json();
    const warn = (on) => on ? "text-amber-400 font-semibold" : "text-slate-200";
    const brk = r.breaker && r.breaker.open
      ? `<span class="text-red-400 font-semibold">Queue paused (${r.breaker.klass}): ${r.breaker.reason} <button class="underline ml-1" onclick="resetBreaker()">Resume</button></span>`
      : (r.can_start && !r.can_start.ok ? `<span class="text-amber-400 font-semibold">Waiting: ${r.can_start.why}</span>` : `<span class="text-emerald-400">Queue running</span>`);
    el.innerHTML = `<span class="text-slate-400 uppercase tracking-wider font-mono">Spend</span>
      <span>Today <b class="${warn(r.daily_alert)}">$${r.today_usd.toFixed(2)}</b> / $${r.daily_cap_usd.toFixed(0)}</span>
      <span>7 days <b class="text-slate-200">$${r.week_usd.toFixed(2)}</b></span>
      <span>Month <b class="${warn(r.monthly_alert)}">$${r.month_usd.toFixed(2)}</b> / $${r.monthly_cap_usd.toFixed(0)}</span>${brk}`;
  } catch (e) {}
}

async function resetBreaker() {
  await fetch("/api/reels/system/breaker/reset", { method: "POST", headers: { "Authorization": `Bearer ${currentToken}` } });
  loadSpend();
}

function initTierSelectors() {
  document.querySelectorAll('input[name="generation_tier"]').forEach(radio => {
    radio.addEventListener('change', updateTierBanner);
  });
  updateTierBanner();
}

// ================= Toast Notification System =================
function showToast(title, msg, type = 'info', duration = 5000) {
  const container = document.getElementById("toastContainer");
  if (!container) return;
  if (container.parentElement !== document.body || document.body.lastElementChild !== container) document.body.appendChild(container);   // above the header and any open window
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  title = esc(title); msg = esc(msg);
  const id = "toast_" + Date.now();
  const borderCol = type === 'error' 
    ? 'border-rose-500/50 bg-rose-950/90 text-rose-200' 
    : type === 'success' 
    ? 'border-emerald-500/50 bg-emerald-950/90 text-emerald-200' 
    : 'border-blue-500/50 bg-slate-900/90 text-blue-200';
  const icon = type === 'error' ? '⚠️' : type === 'success' ? '✓' : 'ℹ️';

  const toast = document.createElement("div");
  toast.id = id;
  toast.className = `pointer-events-auto p-3 rounded-xl border backdrop-blur-md shadow-2xl flex items-start space-x-2.5 transition transform duration-200 translate-y-0 opacity-100 ${borderCol}`;
  toast.innerHTML = `
    <span class="text-base shrink-0">${icon}</span>
    <div class="flex-1 min-w-0">
      <div class="font-bold text-xs text-white">${title}</div>
      <div class="text-[11px] opacity-90 mt-0.5 leading-snug break-words">${msg}</div>
    </div>
    <button onclick="dismissToast('${id}')" class="text-slate-400 hover:text-white shrink-0 ml-1 text-xs">✕</button>
  `;
  container.appendChild(toast);
  setTimeout(() => dismissToast(id), duration);
}

function dismissToast(id) {
  const t = document.getElementById(id);
  if (t) {
    t.classList.add('opacity-0', '-translate-y-2');
    setTimeout(() => t.remove(), 250);
  }
}

// Sign-in, the account badge, loading the reel list, and the exam track's subject hint (moved here when the presenter roster was removed)
function onExamTypeChanged() {
  const examType = document.getElementById("exam_type").value;
  const subjInput = document.getElementById("subject");
  
  // Intelligent Subject auto-suggestion based on curriculum track
  if (examType === "IIT_JEE") {
    if (!subjInput.value || ["Science", "Biology", "Polity & History"].includes(subjInput.value)) subjInput.value = "Physics";
  } else if (examType === "NEET") {
    if (!subjInput.value || ["Physics", "Science", "Polity & History"].includes(subjInput.value)) subjInput.value = "Biology";
  } else if (examType === "UPSC") {
    if (!subjInput.value || ["Physics", "Biology", "Science"].includes(subjInput.value)) subjInput.value = "Polity & History";
  } else if (examType === "SCHOOL") {
    if (!subjInput.value || ["Polity & History"].includes(subjInput.value)) subjInput.value = "Science";
  }
  
}

async function loginDefaultAdmin() {
  try {
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: "admin@conceptly.app", password: "admin123456" })
    });
    if (res.ok) {
      const data = await res.json();
      currentToken = data.access_token;
      localStorage.setItem("token", currentToken);
      renderAuth();
    }
  } catch (e) {
    console.error("Auto login error:", e);
  }
}

function renderAuth() {
  const container = document.getElementById("authSection");
  container.innerHTML = `
    <div class="flex items-center space-x-2">
      <div class="w-7 h-7 rounded-full bg-slate-700 flex items-center justify-center text-xs font-bold text-slate-200">A</div>
      <span class="text-xs text-slate-300 hidden sm:inline">admin@conceptly.app</span>
    </div>
  `;
}

async function fetchJobs() {
  try {
    if (!currentToken) {
      await loginDefaultAdmin();
    }
    let res = await fetch("/api/reels", {
      headers: { "Authorization": `Bearer ${currentToken}` }
    });
    if (res.status === 401) {
      console.warn("Auth token expired, refreshing login...");
      await loginDefaultAdmin();
      res = await fetch("/api/reels", {
        headers: { "Authorization": `Bearer ${currentToken}` }
      });
    }
    if (res.ok) {
      allJobs = await res.json();
      updateSubjectDropdown();
      renderJobs();
    } else {
      console.error("Fetch jobs error: status", res.status);
    }
  } catch (e) {
    console.error("Fetch jobs error:", e);
  }
}
