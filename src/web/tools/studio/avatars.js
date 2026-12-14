// Studio page: avatars (split from index.html; classic script, shares the page's globals, loaded in order)
// ================= Character Presenters & Avatars Catalog =================
let avatarCatalog = [];
let currentAvatarFilter = "ALL";
let activeInspectAvatarId = null;

async function fetchAvatars() {
  try {
    let headers = currentToken ? { "Authorization": `Bearer ${currentToken}` } : {};
    let res = await fetch("/api/avatars", { headers });
    if (res.status === 401) {
      await loginDefaultAdmin();
      headers = { "Authorization": `Bearer ${currentToken}` };
      res = await fetch("/api/avatars", { headers });
    }
    if (res.ok) {
      avatarCatalog = await res.json();
      renderAvatarSelectorDropdown();
      renderAvatarCatalogCards();
    }
  } catch (err) {
    console.error("Failed to load avatars:", err);
  }
}

function renderAvatarSelectorDropdown() {
  const select = document.getElementById("avatar_id");
  if (!select) return;
  const currentVal = select.value || "AUTO";
  
  let html = `<option value="AUTO">✨ Auto-Select (Curriculum Synced)</option>`;
  avatarCatalog.forEach(a => {
    html += `<option value="${a.id}">${a.avatar_icon || '🎭'} ${a.name} (${a.exam_track})</option>`;
  });
  select.innerHTML = html;
  if (currentVal && Array.from(select.options).some(o => o.value === currentVal)) {
    select.value = currentVal;
  } else {
    select.value = "AUTO";
  }
  onAvatarSelectionChange();
}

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
  
  onAvatarSelectionChange();
}

function onAvatarSelectionChange() {
  const select = document.getElementById("avatar_id");
  const previewPill = document.getElementById("avatar_preview_pill");
  const previewIcon = document.getElementById("avatar_preview_icon");
  const previewName = document.getElementById("avatar_preview_name");
  const previewStyle = document.getElementById("avatar_preview_style");
  if (!select || !previewPill) return;

  const selectedId = select.value;
  let matchedAvatar = null;

  if (selectedId === "AUTO") {
    const examType = document.getElementById("exam_type").value;
    if (examType === "IIT_JEE") {
      matchedAvatar = avatarCatalog.find(a => a.id === "einstein_cyber");
    } else if (examType === "NEET") {
      matchedAvatar = avatarCatalog.find(a => a.id === "franklin_dna");
    } else if (examType === "UPSC") {
      matchedAvatar = avatarCatalog.find(a => a.id === "kalam_visionary");
    } else if (examType === "SCHOOL") {
      matchedAvatar = avatarCatalog.find(a => a.id === "arya_youth");
    }
    if (!matchedAvatar && avatarCatalog.length > 0) {
      matchedAvatar = avatarCatalog[0];
    }

    if (matchedAvatar) {
      previewIcon.innerText = matchedAvatar.avatar_icon || "✨";
      previewName.innerText = `Auto: ${matchedAvatar.name}`;
      previewStyle.innerText = `${matchedAvatar.style_badge} • Synced to ${matchedAvatar.exam_track}`;
    }
  } else {
    matchedAvatar = avatarCatalog.find(a => a.id === selectedId);
    if (matchedAvatar) {
      previewIcon.innerText = matchedAvatar.avatar_icon || "🎭";
      previewName.innerText = matchedAvatar.name;
      previewStyle.innerText = `${matchedAvatar.style_badge} • Manual Selection`;
    }
  }
}

function openAvatarsModal() {
  fetchAvatars();
  openModal("avatarsModal");
}

function toggleCustomAvatarForm(forceState) {
  const formCard = document.getElementById("customAvatarCard");
  if (!formCard) return;
  if (typeof forceState === "boolean") {
    if (forceState) formCard.classList.remove("hidden");
    else formCard.classList.add("hidden");
  } else {
    formCard.classList.toggle("hidden");
  }
}

function filterAvatars(track) {
  currentAvatarFilter = track;
  document.querySelectorAll(".avatar-filter-btn").forEach(btn => {
    btn.className = "avatar-filter-btn px-2.5 py-1 rounded-lg font-medium text-slate-400 hover:text-white hover:bg-brand-card transition";
  });
  const activeBtn = document.getElementById(`avatar_filter_${track}`);
  if (activeBtn) {
    activeBtn.className = "avatar-filter-btn px-2.5 py-1 rounded-lg font-medium transition bg-purple-600 text-white shadow-sm";
  }
  renderAvatarCatalogCards();
}

function renderAvatarCatalogCards() {
  const container = document.getElementById("avatarCardsContainer");
  if (!container) return;

  const filtered = avatarCatalog.filter(a => {
    if (currentAvatarFilter === "ALL") return true;
    if (currentAvatarFilter === "MASCOT") return a.id.includes("duck") || a.style_badge === "STUDIO_MASCOT";
    return a.exam_track === currentAvatarFilter;
  });

  const countBadge = document.getElementById("count_all_avatars");
  if (countBadge) countBadge.innerText = avatarCatalog.length;

  if (filtered.length === 0) {
    container.innerHTML = `
      <div class="col-span-full p-8 text-center bg-brand-card/50 rounded-2xl border border-brand-border text-slate-400">
        No character personas found for this filter. Click "+ Custom Persona" to add one!
      </div>
    `;
    return;
  }

  container.innerHTML = filtered.map(a => {
    const accent = a.accent_color || "from-purple-600 to-indigo-600";
    const promptPreview = a.prompt.length > 120 ? a.prompt.substring(0, 120) + "..." : a.prompt;
    
    return `
      <div class="bg-brand-card rounded-2xl border border-brand-border hover:border-purple-500/50 transition-all duration-200 overflow-hidden flex flex-col justify-between shadow-lg group">
        
        <!-- Top Gradient Accent Header -->
        <div class="h-1.5 w-full bg-gradient-to-r ${accent}"></div>
        
        <div class="p-4 space-y-3 flex-1">
          <!-- Name & Icon Row -->
          <div class="flex items-start justify-between">
            <div class="flex items-center space-x-2.5">
              <div class="w-10 h-10 rounded-xl bg-gradient-to-br ${accent} flex items-center justify-center text-xl shadow-md shrink-0">
                ${a.avatar_icon || '🎭'}
              </div>
              <div>
                <h4 class="font-bold text-white text-sm group-hover:text-purple-300 transition">${a.name}</h4>
                <p class="text-[11px] text-slate-400 leading-snug line-clamp-1">${a.title}</p>
              </div>
            </div>
            <span class="px-2 py-0.5 rounded text-[9px] font-mono font-bold uppercase bg-brand-dark text-purple-300 border border-purple-500/30 shrink-0">
              ${a.exam_track}
            </span>
          </div>

          <!-- Tags / Modality Pills -->
          <div class="flex flex-wrap items-center gap-1.5 text-[10px]">
            <span class="px-2 py-0.5 rounded bg-purple-500/10 text-purple-300 border border-purple-500/20 font-medium">
              🎨 ${a.style_badge}
            </span>
            <span class="px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700 font-medium">
              📚 ${a.subject}
            </span>
            <span class="px-2 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/20 font-medium" title="Turnaround Reference Ready">
              ✓ #808080 Gray Sheet
            </span>
          </div>

          <!-- Prompt Snippet -->
          <div class="p-2.5 bg-brand-dark/80 rounded-xl border border-brand-border/60 space-y-1.5">
            <div class="text-[9px] uppercase font-mono text-slate-400 flex items-center justify-between">
              <span>Prompt Blueprint</span>
              <button onclick="openAvatarPromptModal('${a.id}')" class="text-purple-400 hover:text-purple-300 hover:underline">
                Inspect Full Prompt &rarr;
              </button>
            </div>
            <p class="text-[10px] text-slate-300 font-mono leading-relaxed line-clamp-2">
              "${promptPreview}"
            </p>
          </div>

          <!-- Voice Pairing Tag -->
          <div class="flex items-center space-x-1.5 text-[10px] text-slate-400">
            <i data-lucide="mic" class="w-3 h-3 text-brand-amber shrink-0"></i>
            <span class="truncate">Voice: <code class="text-slate-300">${a.voice_id || 'EdgeTTS Neural'}</code></span>
          </div>
        </div>

        <!-- Footer Action Buttons -->
        <div class="p-3 border-t border-brand-border/70 bg-brand-dark/40 flex items-center space-x-2">
          <button onclick="openAvatarPromptModal('${a.id}')" class="flex-1 py-1.5 px-2.5 rounded-xl text-xs font-medium text-slate-300 hover:text-white bg-brand-card hover:bg-slate-800 border border-brand-border transition text-center flex items-center justify-center space-x-1">
            <i data-lucide="eye" class="w-3 h-3"></i>
            <span>Inspect</span>
          </button>
          <button onclick="selectAvatarForJob('${a.id}')" class="flex-1 py-1.5 px-2.5 rounded-xl text-xs font-semibold text-white bg-purple-600 hover:bg-purple-500 transition text-center flex items-center justify-center space-x-1 shadow-md shadow-purple-600/30">
            <span>Use Persona</span> &rarr;
          </button>
        </div>

      </div>
    `;
  }).join('');
  
  lucide.createIcons();
}

function openAvatarPromptModal(avatarId) {
  const a = avatarCatalog.find(item => item.id === avatarId);
  if (!a) return;

  activeInspectAvatarId = avatarId;
  document.getElementById("inspect_avatar_icon").innerText = a.avatar_icon || '🎭';
  document.getElementById("inspect_avatar_name").innerText = a.name;
  document.getElementById("inspect_avatar_title").innerText = `${a.title} • ${a.style_badge}`;
  document.getElementById("inspect_cinematic_prompt").innerText = a.prompt;
  document.getElementById("inspect_neutral_prompt").innerText = a.neutral_prompt || a.prompt;
  document.getElementById("inspect_avatar_voice").innerText = a.voice_id || 'en-US-ChristopherNeural';

  document.getElementById("copy_cinematic_label").innerText = "Copy Prompt";
  document.getElementById("copy_neutral_label").innerText = "Copy Sheet Prompt";

  openModal("avatarPromptModal");
}

function copyInspectorPrompt(type) {
  let text = "";
  let labelEl = null;
  if (type === 'cinematic') {
    text = document.getElementById("inspect_cinematic_prompt").innerText;
    labelEl = document.getElementById("copy_cinematic_label");
  } else {
    text = document.getElementById("inspect_neutral_prompt").innerText;
    labelEl = document.getElementById("copy_neutral_label");
  }
  navigator.clipboard.writeText(text).then(() => {
    if (labelEl) {
      const original = labelEl.innerText;
      labelEl.innerText = "✓ Copied!";
      setTimeout(() => { labelEl.innerText = original; }, 2000);
    }
    showToast("Copied to Clipboard", "Prompt ready to paste into Midjourney / FLUX / Kling", "success", 3000);
  });
}

function selectAvatarForJob(avatarId) {
  closeModal("avatarsModal");
  closeModal("avatarPromptModal");
  openCreateModal();
  
  const select = document.getElementById("avatar_id");
  if (select) {
    select.value = avatarId;
    onAvatarSelectionChange();
  }
  
  const a = avatarCatalog.find(item => item.id === avatarId);
  if (a && a.exam_track && a.exam_track !== 'ALL') {
    const examSelect = document.getElementById("exam_type");
    if (examSelect && Array.from(examSelect.options).some(o => o.value === a.exam_track)) {
      examSelect.value = a.exam_track;
    }
    if (a.subject) {
      document.getElementById("subject").value = a.subject.split('&')[0].trim();
    }
  }
}

function selectAvatarForJobFromInspector() {
  if (activeInspectAvatarId) {
    selectAvatarForJob(activeInspectAvatarId);
  }
}

async function handleCreateCustomAvatar(e) {
  e.preventDefault();
  const payload = {
    name: document.getElementById("custom_avatar_name").value,
    title: document.getElementById("custom_avatar_title").value,
    exam_track: document.getElementById("custom_avatar_track").value,
    subject: document.getElementById("custom_avatar_subject").value,
    style_badge: document.getElementById("custom_avatar_style").value,
    prompt: document.getElementById("custom_avatar_prompt").value,
    neutral_prompt: document.getElementById("custom_avatar_neutral").value || document.getElementById("custom_avatar_prompt").value,
    voice_id: document.getElementById("custom_avatar_voice").value || "en-US-ChristopherNeural"
  };

  try {
    const res = await fetch("/api/avatars", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${currentToken}`
      },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      showToast("Custom Persona Created", `"${payload.name}" added to Studio Catalog`, "success", 4000);
      document.getElementById("customAvatarForm").reset();
      toggleCustomAvatarForm(false);
      await fetchAvatars();
    } else {
      const err = await res.json();
      showToast("Error", err.detail || "Failed to create custom avatar", "error");
    }
  } catch (err) {
    showToast("Error", err.message || String(err), "error");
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
