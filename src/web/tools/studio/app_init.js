// Studio page: app init (split from index.html; classic script, shares the page's globals, loaded in order)
async function openGate3Modal(jobId) {
  const res = await fetch(`/api/reels/${jobId}`, { headers: { "Authorization": `Bearer ${currentToken}` } });
  activeJob = await res.json();
  
  document.getElementById("g3_title").innerText = activeJob.topic_title;
  document.getElementById("g3_takeaway").innerText = activeJob.script_data?.key_takeaway || "";
  
  const player = document.getElementById("g3_video_player");
  player.src = activeJob.video_url;
  const specs = document.getElementById("g3_specs");
  if (specs) {   // read from the video itself, not assumed
    specs.textContent = "Reading the video…";
    const nq = ((activeJob.quiz_data || {}).questions || []).length;
    player.onloadedmetadata = () => {
      const w = player.videoWidth, h = player.videoHeight, ok = w && h && Math.abs(w / h - 9 / 16) < 0.01;
      specs.innerHTML = `<div>• Size: <span class="${ok ? "text-emerald-400" : "text-rose-400"} font-mono">${w}×${h}${ok ? " (9:16)" : " (not 9:16)"}</span></div>
        <div>• Length: <span class="text-brand-amber font-mono">${player.duration.toFixed(1)} s</span></div>
        <div>• Quiz: <span class="text-brand-amber font-mono">${nq} question${nq === 1 ? "" : "s"}</span></div>
        <div>• Captions: <span class="text-brand-amber font-mono">burned in, word by word</span></div>`;
    };
  }
  player.load();

  const dl = document.getElementById("g3_download_btn");
  dl.href = activeJob.video_url;

  openModal("gate3Modal");
}

async function publishToConceptlyLive() {
  if (!activeJob) return;
  const headers = { "Content-Type": "application/json", "Authorization": `Bearer ${currentToken}` };
  let force = false;
  const pre = await (await fetch(`/api/reels/${activeJob.id}/publish/preview`, { headers })).json();
  if (!pre.ready) {
    const soft = pre.problems.every(p => p.startsWith("quality gate") || p.startsWith("quiz still"));
    if (!soft || !confirm("Conceptly Core publishing is blocked:\n- " + pre.problems.join("\n- ") + "\n\nPublish anyway?")) {
      if (!soft) alert("Cannot publish yet:\n- " + pre.problems.join("\n- "));
      return;
    }
    force = true;
  }
  const res = await fetch(`/api/reels/${activeJob.id}/gate3/publish`, { method: "POST", headers, body: JSON.stringify({ publish_to_conceptly: true, force }) });
  if (res.ok) {
    alert("Published: Conceptly Core confirmed the reel and its quiz.");
    closeModal("gate3Modal");
    fetchJobs();
  } else {
    const err = await res.json().catch(() => ({}));
    alert("Publishing failed: " + (err.detail || res.status));
  }
}

function toggleOverlays() {
  const show = document.getElementById("toggleSafeZones").checked;
  document.getElementById("safeOverlayTop").style.display = show ? "flex" : "none";
  document.getElementById("safeOverlayBottom").style.display = show ? "flex" : "none";
}

function openModal(id) { document.getElementById(id).classList.remove("hidden"); lucide.createIcons(); }
function closeModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.add("hidden");
  if (id === "gate3Modal") {
    const player = document.getElementById("g3_video_player");
    if (player) {
      player.pause();
      player.currentTime = 0;
    }
  }
}
function openCreateModal() { 
  checkApiConfiguration();
  openModal("createModal"); 
  updateTierBanner();
  updateAdvancedSummary();
  document.querySelectorAll('input[name="script_generator"]').forEach(r => r.onchange = updateAdvancedSummary);
  setTimeout(() => { const t = document.getElementById("topic_title"); if (t) t.focus(); }, 50);
}
function openPricingModal() { 
  checkApiConfiguration();
  openModal("pricingModal"); 
}

window.onload = init;
