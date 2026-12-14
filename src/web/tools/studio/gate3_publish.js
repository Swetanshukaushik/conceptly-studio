// Studio page: gate3 publish (split from index.html; classic script, shares the page's globals, loaded in order)
async function submitGate1Approval() {
  if (!activeJob) return;
  const script = activeJob.script_data;
  if (script.acts) {
    script.acts.forEach((act, i) => {
      const el = document.getElementById(`act_spoken_${i}`);
      if (el) act.spoken_text = el.value;
    });
  }
  if (script.storyboard?.scenes) {
    script.storyboard.scenes.forEach(scene => {
      const pEl = document.getElementById(`g1_scene_prompt_${scene.scene_number}`);
      if (pEl) scene.visual_prompt = pEl.value;
      const mEl = document.getElementById(`g1_scene_motion_${scene.scene_number}`);
      if (mEl) scene.camera_motion = mEl.value;
    });
  }

  const res = await fetch(`/api/reels/${activeJob.id}/gate1/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "Authorization": `Bearer ${currentToken}` },
    body: JSON.stringify({ script_data: script })
  });
  if (res.ok) {
    closeModal("gate1Modal");
    fetchJobs();
  } else {
    const err = await res.json();
    alert("Gate 1 approval failed: " + (err.detail || "Server error"));
  }
}

async function retryJob(jobId) {
  const res = await fetch(`/api/reels/${jobId}/retry`, { method: "POST", headers: { "Authorization": `Bearer ${currentToken}` } });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    alert("Retry failed: " + (err.detail || "Server error"));
  }
  fetchJobs();
}

async function openGate2Modal(jobId) {
  const res = await fetch(`/api/reels/${jobId}`, { headers: { "Authorization": `Bearer ${currentToken}` } });
  activeJob = await res.json();
  
  const qz = activeJob.quiz_data;
  const container = document.getElementById("g2_questions_container");
  container.innerHTML = qz.questions.map((q, qIndex) => `
    <div class="p-4 bg-brand-card rounded-xl border border-brand-border space-y-3">
      <div class="text-xs font-bold text-blue-400">QUESTION ${qIndex + 1}</div>
      <input type="text" id="q_text_${qIndex}" value="${q.text}" class="w-full bg-brand-dark border border-brand-border rounded-lg p-2 text-sm text-white font-medium">
      <div class="space-y-1.5">
        ${q.options.map(opt => `
          <div class="flex items-center space-x-2 text-xs">
            <input type="radio" name="correct_${qIndex}" value="${opt.id}" ${opt.id === q.correctOptionId ? 'checked' : ''} class="text-blue-500">
            <span class="font-mono text-slate-400 uppercase">${opt.id})</span>
            <span class="text-slate-200">${opt.text}</span>
          </div>
        `).join('')}
      </div>
      <div class="text-xs text-slate-400 bg-brand-dark/50 p-2 rounded-lg">Explanation: <span class="text-slate-300">${q.explanation}</span></div>
    </div>
  `).join('');

  openModal("gate2Modal");
}

async function submitGate2Approval() {
  if (!activeJob) return;
  const qz = activeJob.quiz_data;
  qz.questions.forEach((q, i) => {
    q.text = document.getElementById(`q_text_${i}`).value;
    const selected = document.querySelector(`input[name="correct_${i}"]:checked`);
    if (selected) q.correctOptionId = selected.value;
  });

  const res = await fetch(`/api/reels/${activeJob.id}/gate2/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "Authorization": `Bearer ${currentToken}` },
    body: JSON.stringify({ quiz_data: qz })
  });
  if (res.ok) {
    closeModal("gate2Modal");
    fetchJobs();
  }
}
