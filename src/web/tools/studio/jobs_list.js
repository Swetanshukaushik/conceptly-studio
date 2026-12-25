// Studio page: jobs list (split from index.html; classic script, shares the page's globals, loaded in order)
// ================= Search, Filters & Grouping Logic =================
function getSubjectIcon(sub) {
  const s = (sub || '').toLowerCase();
  if (s.includes('phys')) return '⚛️';
  if (s.includes('hist') || s.includes('polity') || s.includes('civic') || s.includes('upsc')) return '🏛️';
  if (s.includes('bio') || s.includes('neet') || s.includes('plant')) return '🧬';
  if (s.includes('chem')) return '🧪';
  if (s.includes('math')) return '📐';
  if (s.includes('econ') || s.includes('fin')) return '📊';
  return '📚';
}

function handleSearch(val) {
  searchQuery = val.trim();
  renderJobs();
}

function handleSubjectFilter(val) {
  selectedSubject = val;
  renderJobs();
}

function handleStatusFilter(val) {
  selectedStatus = val;
  renderJobs();
}

function handleTierFilter(val) {
  selectedTier = val;
  renderJobs();
}

function handleDateFilter(val) {
  selectedDate = val;
  renderJobs();
}

function clearFilters() {
  searchQuery = "";
  selectedSubject = "ALL";
  selectedStatus = "ALL";
  selectedTier = "ALL";
  selectedDate = "all";
  document.getElementById("filterDate").value = "all";
  document.getElementById("jobSearchInput").value = "";
  document.getElementById("filterSubject").value = "ALL";
  document.getElementById("filterStatus").value = "ALL";
  document.getElementById("filterTier").value = "ALL";
  renderJobs();
}

function setViewMode(mode) {
  currentViewMode = mode;
  try { localStorage.setItem("viewMode", mode); } catch (e) {}
  const groupedBtn = document.getElementById("view_grouped_btn");
  const tableBtn = document.getElementById("view_table_btn");
  const groupedContainer = document.getElementById("groupedViewContainer");
  const tableContainer = document.getElementById("tableViewContainer");

  if (mode === "grouped") {
    groupedBtn.className = "px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center space-x-1.5 bg-blue-600 text-white transition shadow";
    tableBtn.className = "px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-1.5 text-slate-400 hover:text-white transition";
    groupedContainer.classList.remove("hidden");
    tableContainer.classList.add("hidden");
  } else {
    tableBtn.className = "px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center space-x-1.5 bg-blue-600 text-white transition shadow";
    groupedBtn.className = "px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-1.5 text-slate-400 hover:text-white transition";
    groupedContainer.classList.add("hidden");
    tableContainer.classList.remove("hidden");
  }
  renderJobs();
}

function toggleSubjectCollapse(subject) {
  collapsedSubjects[subject] = !collapsedSubjects[subject];
  renderJobs();
}

function updateSubjectDropdown() {
  const select = document.getElementById("filterSubject");
  if (!select) return;
  const subjects = {};
  allJobs.forEach(j => {
    const s = j.subject || "General Studies";
    subjects[s] = (subjects[s] || 0) + 1;
  });

  const currentVal = selectedSubject;
  let html = `<option value="ALL">All Subjects (${allJobs.length})</option>`;
  for (const [sub, count] of Object.entries(subjects)) {
    html += `<option value="${sub}">${getSubjectIcon(sub)} ${sub} (${count})</option>`;
  }
  select.innerHTML = html;
  if (subjects[currentVal] || currentVal === "ALL") {
    select.value = currentVal;
  }
}

function getFilteredJobs() {
  return allJobs.filter(j => {
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const matchTitle = (j.topic_title || "").toLowerCase().includes(q);
      const matchSubject = (j.subject || "").toLowerCase().includes(q);
      const matchExam = (j.exam_type || "").toLowerCase().includes(q);
      const matchHook = (j.script_data?.hook || "").toLowerCase().includes(q);
      if (!matchTitle && !matchSubject && !matchExam && !matchHook) return false;
    }
    if (selectedSubject !== "ALL" && j.subject !== selectedSubject) return false;
    if (selectedStatus !== "ALL" && j.status !== selectedStatus) return false;
    if (selectedTier !== "ALL" && resolveTierKey(j.generation_tier) !== selectedTier) return false;
    if (jobTime(j) < rangeStart(selectedDate)) return false;
    return true;
  });
}

function renderJobs() {
  const filtered = getFilteredJobs();
  
  // Update count & clear button
  const countBadge = document.getElementById("filterCountBadge");
  const clearBtn = document.getElementById("clearFiltersBtn");
  const isFiltered = searchQuery || selectedSubject !== "ALL" || selectedStatus !== "ALL" || selectedTier !== "ALL" || selectedDate !== "all";
  
  if (countBadge) {
    countBadge.innerText = `${filtered.length} reel${filtered.length === 1 ? "" : "s"}${selectedDate === "all" ? "" : " created " + DATE_LABEL[selectedDate]}` + (filtered.length !== allJobs.length ? ` (of ${allJobs.length} in total)` : "");
  }
  if (clearBtn) {
    if (isFiltered) clearBtn.classList.remove("hidden");
    else clearBtn.classList.add("hidden");
  }

  if (currentViewMode === "grouped") {
    renderGroupedView(filtered);
  } else {
    renderTableView(filtered);
  }
  lucide.createIcons();
}

function renderGroupedView(jobs) {
  const container = document.getElementById("groupedViewContainer");
  if (!jobs || jobs.length === 0) {
    container.innerHTML = `
      <div class="text-center py-16 bg-brand-card/40 rounded-2xl border border-brand-border p-8">
        <i data-lucide="inbox" class="w-10 h-10 text-slate-500 mx-auto mb-2"></i>
        <div class="text-sm font-semibold text-slate-300">No reels match your current filters.</div>
        <p class="text-xs text-slate-500 mt-1">Try clearing your search query or selecting "All Subjects".</p>
        <button onclick="clearFilters()" class="mt-4 px-4 py-2 text-xs font-semibold bg-brand-cobalt text-white rounded-xl shadow">Clear Filters</button>
      </div>
    `;
    return;
  }

  // Group jobs by subject
  const grouped = {};
  jobs.forEach(j => {
    const sub = j.subject || "General Studies";
    if (!grouped[sub]) grouped[sub] = [];
    grouped[sub].push(j);
  });

  let html = "";
  for (const [sub, subJobs] of Object.entries(grouped)) {
    const isCollapsed = !!collapsedSubjects[sub];
    const icon = getSubjectIcon(sub);

    html += `
      <div class="bg-brand-card/50 rounded-2xl border border-brand-border overflow-hidden shadow-sm transition">
        <!-- Subject Accordion Header -->
        <div class="p-4 px-5 bg-brand-card/90 border-b border-brand-border/60 flex items-center justify-between cursor-pointer hover:bg-brand-card transition" onclick="toggleSubjectCollapse('${sub}')">
          <div class="flex items-center space-x-3">
            <span class="text-2xl">${icon}</span>
            <div>
              <h3 class="font-bold text-base text-white flex items-center space-x-2">
                <span>${sub}</span>
                <span class="text-xs font-mono font-semibold px-2.5 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">${subJobs.length} ${subJobs.length === 1 ? 'Reel' : 'Reels'}</span>
              </h3>
              <div class="text-[11px] text-slate-400">${subJobs.map(j => j.exam_type).filter((v, i, a) => a.indexOf(v) === i).join(' • ')} Curricula</div>
            </div>
          </div>
          <div class="flex items-center space-x-2">
            <span class="text-xs text-slate-400 hidden sm:inline">${isCollapsed ? 'Expand' : 'Collapse'}</span>
            <i data-lucide="${isCollapsed ? 'chevron-down' : 'chevron-up'}" class="w-4 h-4 text-slate-400 transition-transform"></i>
          </div>
        </div>

        <!-- Subject Reel Cards Grid -->
        ${!isCollapsed ? `
          <div class="p-5 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            ${subJobs.map(j => renderReelCard(j)).join('')}
          </div>
        ` : ''}
      </div>
    `;
  }

  container.innerHTML = html;
}

function renderReelCard(j) {
  const tierBadge = getTierBadgeHtml(j.generation_tier);

  let statusBadge = "";
  let actionBtn = "";

  if (j.status === "GATE_1_READY") {
    statusBadge = `<span class="px-2.5 py-1 text-[11px] font-bold rounded-full bg-amber-500/20 text-amber-400 border border-amber-500/30 animate-pulse">GATE 1: Review Script</span>`;
    actionBtn = `<button onclick="openGate1Modal('${j.id}')" class="w-full py-2 px-3 text-xs font-bold bg-amber-500 hover:bg-amber-400 text-slate-950 rounded-xl transition shadow flex items-center justify-center space-x-1.5"><i data-lucide="edit-3" class="w-3.5 h-3.5"></i><span>Review Script & Storyboard</span></button>`;
  } else if (j.status === "GATE_2_READY") {
    statusBadge = `<span class="px-2.5 py-1 text-[11px] font-bold rounded-full bg-blue-500/20 text-blue-400 border border-blue-500/30 animate-pulse">GATE 2: Review Quiz</span>`;
    actionBtn = `<button onclick="openGate2Modal('${j.id}')" class="w-full py-2 px-3 text-xs font-bold bg-blue-600 hover:bg-blue-500 text-white rounded-xl transition shadow flex items-center justify-center space-x-1.5"><i data-lucide="check-circle" class="w-3.5 h-3.5"></i><span>Review Checkpoint Quiz</span></button>`;
  } else if (j.status === "GATE_3_READY") {
    statusBadge = `<span class="px-2.5 py-1 text-[11px] font-bold rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 animate-pulse">GATE 3: Reel Synthesized!</span>`;
    actionBtn = `<button onclick="openGate3Modal('${j.id}')" class="w-full py-2 px-3 text-xs font-bold bg-emerald-500 hover:bg-emerald-400 text-slate-950 rounded-xl transition shadow flex items-center justify-center space-x-1.5"><i data-lucide="play" class="w-3.5 h-3.5 fill-current"></i><span>Watch Reel & Publish</span></button>`;
  } else if (j.status === "PUBLISHED") {
    statusBadge = `<span class="px-2.5 py-1 text-[11px] font-bold rounded-full bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">LIVE ON CONCEPTLY</span>`;
    actionBtn = `<button onclick="openGate3Modal('${j.id}')" class="w-full py-2 px-3 text-xs font-medium bg-brand-card hover:bg-slate-800 text-slate-200 rounded-xl border border-brand-border transition flex items-center justify-center space-x-1.5"><i data-lucide="play" class="w-3.5 h-3.5"></i><span>Watch Reel</span></button>`;
  } else if (j.status === "PROCESSING") {
    statusBadge = `<span class="px-2.5 py-1 text-[11px] font-medium rounded-full bg-indigo-500/20 text-indigo-400 animate-pulse">Rendering 30fps Video...</span>`;
    actionBtn = `<button disabled class="w-full py-2 px-3 text-xs font-medium bg-slate-800 text-slate-400 rounded-xl cursor-not-allowed">Rendering Engine Busy...</button>`;
  } else if (j.status === "FAILED") {
    statusBadge = `<span class="px-2.5 py-1 text-[11px] font-bold rounded-full bg-rose-500/20 text-rose-400 border border-rose-500/30">Failed</span>`;
    actionBtn = `<div class="space-y-2"><div class="text-[11px] text-rose-400 font-mono bg-rose-950/40 p-2 rounded-lg border border-rose-900/40 truncate" title="${j.error_message || ''}">${j.error_message || 'Pipeline halted'}</div><button onclick="retryJob('${j.id}')" class="w-full py-2 px-3 text-xs font-bold bg-rose-600 hover:bg-rose-500 text-white rounded-xl transition" title="Resumes at the failed stage and keeps the work already done">Retry failed step only</button></div>`;
  } else {
    statusBadge = `<span class="px-2.5 py-1 text-[11px] font-bold rounded-full bg-slate-500/20 text-slate-400 border border-slate-500/30">${j.status}</span>`;
    actionBtn = `<button disabled class="w-full py-2 px-3 text-xs font-medium bg-slate-800 text-slate-400 rounded-xl cursor-not-allowed">Status: ${j.status}</button>`;
  }

  const hookText = j.script_data?.hook ? `"${j.script_data.hook}"` : "45-second micro-learning conceptual breakdown.";
  const sceneCount = j.script_data?.storyboard?.scenes?.length || 6;
  const wordCount = j.script_data?.total_word_count ? `${j.script_data.total_word_count} words` : "125 words";
  const hasVideo = !!j.video_url;

  return `
    <div class="bg-brand-dark/80 rounded-2xl border border-brand-border p-4 flex flex-col justify-between hover:border-blue-500/40 transition shadow-lg relative group">
      <div class="space-y-3">
        <!-- Header Badges -->
        <div class="flex items-center justify-between">
          <div class="flex items-center space-x-1.5">
            ${tierBadge}
            <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-brand-card text-slate-400 border border-brand-border">${j.exam_type} • Class ${j.class_level || 'Gen'}</span>
          </div>
          ${statusBadge}
        </div>

        <!-- Thumbnail / Video Preview Bar -->
        <div class="relative h-28 w-full rounded-xl overflow-hidden bg-slate-900 border border-brand-border flex items-center justify-center cursor-pointer" onclick="${hasVideo ? `openGate3Modal('${j.id}')` : `openGate1Modal('${j.id}')`}">
          <div class="absolute inset-0 bg-gradient-to-t from-slate-950/90 via-slate-950/30 to-transparent z-10"></div>
          
          <div class="z-20 text-center space-y-1 p-3">
            ${hasVideo ? `
              <div class="w-9 h-9 mx-auto rounded-full bg-emerald-500/90 text-slate-950 flex items-center justify-center shadow-lg group-hover:scale-110 transition">
                <i data-lucide="play" class="w-4 h-4 fill-current ml-0.5"></i>
              </div>
              <div class="text-[10px] font-bold text-white tracking-wide">1080x1920 Full HD Video Ready</div>
            ` : `
              <div class="w-8 h-8 mx-auto rounded-full bg-brand-card text-slate-300 flex items-center justify-center border border-brand-border">
                <i data-lucide="film" class="w-4 h-4 text-brand-amber"></i>
              </div>
              <div class="text-[10px] text-slate-400">Storyboard Draft • ${sceneCount} Cuts</div>
            `}
          </div>
        </div>

        <!-- Topic Title -->
        <div>
          <h4 class="font-bold text-sm text-white line-clamp-2 leading-snug group-hover:text-blue-400 transition">${j.topic_title}</h4>
          <p class="text-xs text-slate-400 italic line-clamp-2 mt-1 leading-relaxed">${hookText}</p>
        </div>

        <!-- Specs Bar -->
        <div class="flex items-center justify-between text-[11px] text-slate-400 pt-2 border-t border-brand-border/60">
          <span class="flex items-center space-x-1"><i data-lucide="clock" class="w-3 h-3 text-slate-400"></i><span>45s Reel</span></span>
          <span>•</span>
          <span class="flex items-center space-x-1"><i data-lucide="film" class="w-3 h-3 text-slate-400"></i><span>${sceneCount} Cuts</span></span>
          <span>•</span>
          <span class="flex items-center space-x-1"><i data-lucide="mic" class="w-3 h-3 text-slate-400"></i><span>${wordCount}</span></span>
        </div>
      </div>

      <!-- Bottom Action Button -->
      <div class="pt-4 mt-2">
        ${actionBtn}
      </div>
    </div>
  `;
}

function renderTableView(jobs) {
  const tbody = document.getElementById("jobsTableBody");
  if (!jobs || jobs.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" class="text-center py-10 text-slate-500">No reels match your current filters.</td></tr>`;
    return;
  }

  tbody.innerHTML = jobs.map(j => {
    let statusBadge = `<span class="px-2.5 py-1 text-xs font-medium rounded-full bg-slate-800 text-slate-300">${j.status}</span>`;
    let actionBtn = "";

    if (j.status === "GATE_1_READY") {
      statusBadge = `<span class="px-2.5 py-1 text-xs font-semibold rounded-full bg-amber-500/20 text-amber-400 border border-amber-500/30 animate-pulse">GATE 1: Review Script</span>`;
      actionBtn = `<button onclick="openGate1Modal('${j.id}')" class="px-3 py-1 text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-slate-950 rounded-lg transition">Review Script</button>`;
    } else if (j.status === "GATE_2_READY") {
      statusBadge = `<span class="px-2.5 py-1 text-xs font-semibold rounded-full bg-blue-500/20 text-blue-400 border border-blue-500/30 animate-pulse">GATE 2: Review Quiz</span>`;
      actionBtn = `<button onclick="openGate2Modal('${j.id}')" class="px-3 py-1 text-xs font-semibold bg-blue-500 hover:bg-blue-400 text-white rounded-lg transition">Review Quiz</button>`;
    } else if (j.status === "GATE_3_READY") {
      statusBadge = `<span class="px-2.5 py-1 text-xs font-semibold rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 animate-pulse">GATE 3: Final Reel Ready</span>`;
      actionBtn = `<button onclick="openGate3Modal('${j.id}')" class="px-3 py-1 text-xs font-semibold bg-emerald-500 hover:bg-emerald-400 text-slate-950 rounded-lg transition">Inspect & Publish</button>`;
    } else if (j.status === "PUBLISHED") {
      statusBadge = `<span class="px-2.5 py-1 text-xs font-semibold rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">LIVE ON CONCEPTLY</span>`;
      actionBtn = `<button onclick="openGate3Modal('${j.id}')" class="px-3 py-1 text-xs font-medium bg-brand-card hover:bg-slate-800 text-slate-300 rounded-lg border border-brand-border transition">View Reel</button>`;
    } else if (j.status === "PROCESSING") {
      statusBadge = `<span class="px-2.5 py-1 text-xs font-medium rounded-full bg-indigo-500/20 text-indigo-400 animate-pulse">Rendering Video...</span>`;
    } else if (j.status === "FAILED") {
      statusBadge = `<span class="px-2.5 py-1 text-xs font-bold rounded-full bg-rose-500/20 text-rose-400 border border-rose-500/30" title="${(j.error_message || '').replace(/"/g, "'")}">Failed</span>`;
      actionBtn = `<button onclick="retryJob('${j.id}')" class="px-3 py-1 text-xs font-bold bg-rose-600 hover:bg-rose-500 text-white rounded-lg transition" title="Resumes at the failed stage and keeps the work already done">Retry</button>`;
    }

    const tierBadge = getTierBadgeHtml(j.generation_tier);

    const words = j.script_data?.total_word_count ? `${j.script_data.total_word_count}w` : "—";
    const jt = jobTime(j), sameDay = jt.toDateString() === new Date().toDateString();
    const dateStr = sameDay ? jt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      : jt.toLocaleDateString([], { day: 'numeric', month: 'short' }) + ', ' + jt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    return `
      <tr class="hover:bg-brand-card/40 transition">
        <td class="py-3.5 px-4">
          <div class="font-semibold text-white flex items-center space-x-1.5">
            <span>${getSubjectIcon(j.subject)}</span>
            <span>${j.topic_title}</span>
          </div>
          <div class="text-xs text-slate-400">${j.exam_type} • Class ${j.class_level || 'Gen'} • ${j.subject}</div>
        </td>
        <td class="py-3.5 px-4">${tierBadge}</td>
        <td class="py-3.5 px-4">${statusBadge}</td>
        <td class="py-3.5 px-4 font-mono text-xs text-slate-300">45s • ${words}</td>
        <td class="py-3.5 px-4 text-xs text-slate-400">${dateStr}</td>
        <td class="py-3.5 px-4 text-right">${actionBtn}</td>
      </tr>
    `;
  }).join('');
}
