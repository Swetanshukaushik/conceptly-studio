// Studio page: gate1 review (split from index.html; classic script, shares the page's globals, loaded in order)
function switchGate1Tab(tab) {
  currentGate1Tab = tab;
  const sbView = document.getElementById("g1_storyboard_view");
  const scView = document.getElementById("g1_script_view");
  const dosView = document.getElementById("g1_dossier_view");
  const sbBtn = document.getElementById("g1_tab_sb_btn");
  const scBtn = document.getElementById("g1_tab_sc_btn");
  const dosBtn = document.getElementById("g1_tab_dos_btn");
  
  sbView.classList.add("hidden");
  scView.classList.add("hidden");
  if (dosView) dosView.classList.add("hidden");

  sbBtn.className = "px-4 py-2.5 text-xs font-medium text-slate-400 hover:text-white border-b-2 border-transparent flex items-center space-x-1.5 transition";
  scBtn.className = "px-4 py-2.5 text-xs font-medium text-slate-400 hover:text-white border-b-2 border-transparent flex items-center space-x-1.5 transition";
  if (dosBtn) dosBtn.className = "px-4 py-2.5 text-xs font-medium text-purple-400 hover:text-purple-300 border-b-2 border-transparent flex items-center space-x-1.5 transition";

  if (tab === 'storyboard') {
    sbView.classList.remove("hidden");
    sbBtn.className = "px-4 py-2.5 text-xs font-bold text-white border-b-2 border-brand-amber flex items-center space-x-1.5 transition";
  } else if (tab === 'script') {
    scView.classList.remove("hidden");
    scBtn.className = "px-4 py-2.5 text-xs font-bold text-white border-b-2 border-brand-amber flex items-center space-x-1.5 transition";
  } else if (tab === 'dossier' && dosView && dosBtn) {
    dosView.classList.remove("hidden");
    dosBtn.className = "px-4 py-2.5 text-xs font-bold text-purple-300 border-b-2 border-purple-500 flex items-center space-x-1.5 transition";
  }
  lucide.createIcons();
}

async function openGate1Modal(jobId) {
  const res = await fetch(`/api/reels/${jobId}`, { headers: { "Authorization": `Bearer ${currentToken}` } });
  activeJob = await res.json();
  
  const s = activeJob.script_data || {};
  document.getElementById("g1_hook").innerText = s.hook || "No hook paradox found";
  document.getElementById("g1_takeaway").innerText = s.key_takeaway || "No takeaway defined";
  document.getElementById("g1_word_count").innerText = `${s.total_word_count || 0} words (about ${Math.round((s.total_word_count || 0) / 2.6)} s; target 30–70 s)`;
  document.getElementById("g1_subtitle").innerText = `${activeJob.topic_title} • ${activeJob.exam_type} Class ${activeJob.class_level || 'All'} • ${resolveTierKey(activeJob.generation_tier)} tier • ${(s.quality_gate) ? 'Quality ' + s.quality_gate.score + (s.quality_gate.passed ? '' : ' ⚠ ' + s.quality_gate.checks.filter(c => !c.ok && c.blocking).map(c => c.label).join(', ')) + ' • ' : ''}${(s.cost || (s.premium && s.premium.cost)) ? 'Spend $' + (s.cost || s.premium.cost).spent_usd.toFixed(3) + ' of $' + (s.cost || s.premium.cost).cap_usd.toFixed(2) + ' • ' + ((s.premium && s.premium.images) ? s.premium.images.generated + ' generated stills • ' + (s.premium.clips ? s.premium.clips.made + ' of ' + s.premium.clips.planned + ' video clips • ' : '') : '') : ''}${(s.math_verification && s.math_verification.status === 'verified') ? '✓ ' + s.math_verification.claims + ' narrated numbers verified • ' : ''}${(s.storyboard && s.storyboard.route) ? 'Pack: ' + s.storyboard.route.label + ' (' + s.storyboard.route.method + ', ' + s.storyboard.route.status + ') • ' : ''}[Script Engine: ${activeJob.script_generator || 'AUTO'}]`;

  // Presenter Avatar Pill
  const avatarPill = document.getElementById("g1_avatar_pill");
  if (avatarPill) {
    const avatar = (activeJob.script_data && activeJob.script_data.avatar) || activeJob.avatar;
    if (avatar) {
      avatarPill.classList.remove("hidden");
      document.getElementById("g1_avatar_icon").innerText = avatar.avatar_icon || "🎭";
      document.getElementById("g1_avatar_name").innerText = avatar.name;
      avatarPill.title = `${avatar.title} (${avatar.style_badge})`;
    } else {
      avatarPill.classList.add("hidden");
    }
  }

  // 1. Populate Storyboard Grid
  const scenes = (s.storyboard && s.storyboard.scenes) ? s.storyboard.scenes : [];
  document.getElementById("g1_scenes_count_tab").innerText = scenes.length;

  const grid = document.getElementById("g1_storyboard_grid");
  if (scenes.length === 0) {
    grid.innerHTML = `
      <div class="col-span-full p-8 text-center text-slate-400 bg-brand-card rounded-xl border border-brand-border">
        No visual storyboard beats generated. Switch to the Screenplay Blueprint tab to review the 4-act text.
      </div>
    `;
  } else {
    grid.innerHTML = scenes.map(scene => {
      const motions = ["ZOOM_IN", "PAN_RIGHT", "PAN_LEFT", "PULL_BACK"];
      const motionOptions = motions.map(m => `
        <option value="${m}" ${scene.camera_motion === m ? 'selected' : ''}>🎥 ${m}</option>
      `).join('');

      let modalityBadge = 'text-amber-400 bg-amber-400/10 border-amber-400/20';
      if (scene.visual_modality === 'GLOWING_VECTOR_DIAGRAM') {
        modalityBadge = 'text-cyan-400 bg-cyan-400/10 border-cyan-400/20';
      } else if (scene.visual_modality === 'ANATOMICAL_3D') {
        modalityBadge = 'text-emerald-400 bg-emerald-400/10 border-emerald-400/20';
      }

      const imgUrl = scene.image_url || '/placeholder.png';

      return `
        <div class="bg-brand-card/90 rounded-xl border border-brand-border overflow-hidden flex flex-col p-3.5 space-y-3 shadow-md hover:border-slate-600 transition">
          <div class="flex items-center justify-between text-[11px]">
            <span class="font-bold text-white bg-slate-800 px-2 py-0.5 rounded">Beat #${scene.scene_number}</span>
            <span class="font-mono text-slate-400">${scene.start_sec ? scene.start_sec.toFixed(1) : '0.0'}s – ${scene.end_sec ? scene.end_sec.toFixed(1) : '4.0'}s</span>
            <span class="px-1.5 py-0.5 rounded text-[10px] font-mono border ${modalityBadge}">${scene.visual_modality || 'CINEMATIC'}</span>
          </div>

          <div class="relative w-full aspect-[9/16] max-h-[260px] bg-slate-950 rounded-lg overflow-hidden border border-brand-border flex items-center justify-center group">
            <img id="g1_scene_img_${scene.scene_number}" src="${imgUrl}" alt="Scene ${scene.scene_number}" class="w-full h-full object-cover">
            <div class="absolute bottom-1 right-1 bg-black/75 px-1.5 py-0.5 rounded text-[9px] font-mono text-slate-300">
              ${scene.camera_motion || 'ZOOM_IN'}
            </div>
          </div>

          <div class="p-2 bg-brand-dark/70 rounded-lg border border-brand-border/60">
            <div class="text-[9px] uppercase font-mono text-slate-400 flex items-center space-x-1">
              <i data-lucide="mic" class="w-2.5 h-2.5 text-brand-amber"></i>
              <span>Spoken Line</span>
            </div>
            <div class="text-xs text-amber-200 italic mt-0.5 leading-snug">"${scene.spoken_line}"</div>
          </div>

          <div class="space-y-1">
            <div class="text-[10px] uppercase font-mono text-slate-400">Visual Prompt Direction</div>
            <textarea id="g1_scene_prompt_${scene.scene_number}" rows="3" class="w-full bg-brand-dark border border-brand-border rounded-lg p-2 text-xs text-slate-200 focus:outline-none focus:border-brand-amber leading-tight">${scene.visual_prompt}</textarea>
          </div>

          <div class="flex items-center space-x-2 pt-1">
            <select id="g1_scene_motion_${scene.scene_number}" class="bg-brand-dark border border-brand-border rounded-lg px-2 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-brand-amber w-1/2">
              ${motionOptions}
            </select>
            <button type="button" id="g1_regen_btn_${scene.scene_number}" onclick="regenerateScene(${scene.scene_number})" class="flex-1 py-1.5 px-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 border border-slate-600 rounded-lg text-slate-200 flex items-center justify-center space-x-1 transition">
              <i data-lucide="refresh-cw" class="w-3 h-3 text-brand-amber"></i>
              <span>Re-roll</span>
            </button>
            ${((s.premium && s.premium.clips && (s.premium.clips.beats || []).some(b => b.beat === scene.scene_number)) || (s.premium && s.premium.per_beat && s.premium.per_beat[scene.scene_number] && s.premium.per_beat[scene.scene_number].clip)) ? `<button type="button" onclick="regenerateClip(${scene.scene_number})" title="Pays for one new clip for this scene (about $${((s.premium.clips && s.premium.clips.estimate_usd) ? s.premium.clips.estimate_usd / Math.max(1, s.premium.clips.planned) : 0.85).toFixed(2)})" class="py-1.5 px-2 text-xs font-semibold bg-slate-800 hover:bg-slate-700 border border-slate-600 rounded-lg text-slate-200">New clip</button>` : ''}
          </div>
        </div>
      `;
    }).join('');
  }

  renderClipsPanel(s);

  // 2. Populate Screenplay Acts Container
  const actsContainer = document.getElementById("g1_acts_container");
  actsContainer.innerHTML = (s.acts || []).map((act, i) => `
    <div class="p-3 bg-brand-card rounded-xl border border-brand-border space-y-2">
      <div class="flex items-center justify-between">
        <span class="text-xs font-bold text-slate-300">ACT ${act.act_number}: ${act.title} (${act.start_sec}s - ${act.end_sec}s)</span>
        <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400">${act.card_type}</span>
      </div>
      <textarea id="act_spoken_${i}" class="w-full bg-brand-dark border border-brand-border rounded-lg p-2 text-xs text-white focus:outline-none focus:border-brand-amber" rows="2">${act.spoken_text}</textarea>
      <div class="text-[11px] text-slate-400">Visual Direction: <span class="italic text-slate-300">${act.visual_direction}</span></div>
    </div>
  `).join('');

  // 3. Populate Stage 0 Domain & Pedagogical Intelligence Dossier
  const dossier = s.domain_dossier || activeJob.domain_dossier;
  const dossierContent = document.getElementById("g1_dossier_content");
  const providerBadge = document.getElementById("g1_dossier_provider_badge");

  if (dossier && dossierContent) {
    if (providerBadge) {
      providerBadge.innerText = dossier.provider_used || "";
    }
    const keywords = (dossier.marking_scheme_keywords || []).map(k => `
      <span class="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-500/10 text-emerald-300 border border-emerald-500/30">${k}</span>
    `).join(' ');
    
    const excluded = (dossier.strictly_excluded_topics || []).map(e => `
      <li class="flex items-start space-x-1.5 text-slate-400">
        <span class="text-rose-400 shrink-0">✕</span>
        <span>${e}</span>
      </li>
    `).join('');

    dossierContent.innerHTML = `
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        
        <!-- Card 1: 75% Misconception Trap -->
        <div class="p-4 rounded-2xl bg-brand-card border border-rose-500/30 space-y-2 shadow-sm">
          <div class="flex items-center space-x-2 text-rose-400 font-bold text-xs">
            <span>⚠️</span>
            <span>The #1 Student Misconception Trap</span>
          </div>
          <p class="text-xs text-rose-200/90 font-medium leading-relaxed">
            "${dossier.core_misconception}"
          </p>
          <div class="text-[11px] text-slate-400 pt-1 border-t border-brand-border">
            <strong>Why the brain fails:</strong> ${dossier.root_flaw || 'Intuitive macroscopic projection'}
          </div>
        </div>

        <!-- Card 2: 3-Second Scroll-Stopping Paradox -->
        <div class="p-4 rounded-2xl bg-brand-card border border-amber-500/30 space-y-2 shadow-sm">
          <div class="flex items-center space-x-2 text-amber-400 font-bold text-xs">
            <span>⚡</span>
            <span>3-Second Hook Paradox (Scroll-Stopper)</span>
          </div>
          <p class="text-xs text-amber-100 font-semibold leading-relaxed">
            "${dossier.counter_intuitive_hook}"
          </p>
          <div class="text-[11px] text-slate-400 pt-1 border-t border-brand-border">
            <strong>Curiosity Gap:</strong> ${dossier.curiosity_gap || 'Creates urgency to resolve paradox'}
          </div>
        </div>

        <!-- Card 3: 45-Second Scope Boundary -->
        <div class="p-4 rounded-2xl bg-brand-card border border-blue-500/30 space-y-2 shadow-sm">
          <div class="flex items-center space-x-2 text-blue-400 font-bold text-xs">
            <span>🎯</span>
            <span>45-Second Syllabus Scope Guardrail</span>
          </div>
          <div class="text-xs text-slate-200">
            <span class="text-blue-300 font-bold">Must Include:</span> ${dossier.must_include_concept}
          </div>
          <div class="text-[11px] text-slate-400 pt-1 border-t border-brand-border">
            <span class="font-bold text-slate-300">Strictly Excluded (Prevents Rush):</span>
            <ul class="mt-1 space-y-1">
              ${excluded || '<li>None</li>'}
            </ul>
          </div>
        </div>

        <!-- Card 4: Kinetic Visual Metaphor -->
        <div class="p-4 rounded-2xl bg-brand-card border border-cyan-500/30 space-y-2 shadow-sm">
          <div class="flex items-center space-x-2 text-cyan-400 font-bold text-xs">
            <span>🎥</span>
            <span>Physical Metaphor (For Manim / Kling Diffusion)</span>
          </div>
          <p class="text-xs text-cyan-100 leading-relaxed">
            "${dossier.concrete_visual_metaphor}"
          </p>
          <div class="text-[11px] text-slate-400 pt-1 border-t border-brand-border">
            <strong>Visual Climax Beat:</strong> ${dossier.visual_transformation_beat || 'Vector shift'}
          </div>
        </div>

        <!-- Card 5: Marking Scheme Keywords -->
        <div class="p-4 rounded-2xl bg-brand-card border border-emerald-500/30 space-y-2 shadow-sm">
          <div class="flex items-center space-x-2 text-emerald-400 font-bold text-xs">
            <span>📝</span>
            <span>Official Marking-Scheme Keywords (NCERT / JEE)</span>
          </div>
          <div class="flex flex-wrap gap-1.5 pt-1">
            ${keywords}
          </div>
          <div class="text-[11px] text-slate-300 pt-1 border-t border-brand-border">
            <strong>One-Sentence Law:</strong> "${dossier.atomic_takeaway}"
          </div>
        </div>

        <!-- Card 6: Pre-formed Diagnostic Trap MCQ -->
        <div class="p-4 rounded-2xl bg-brand-card border border-purple-500/30 space-y-2 shadow-sm">
          <div class="flex items-center space-x-2 text-purple-400 font-bold text-xs">
            <span>🧩</span>
            <span>Pre-formed Diagnostic Checkpoint (Gate 2 Ready)</span>
          </div>
          <p class="text-xs text-white font-medium">
            ${dossier.diagnostic_question || 'Diagnostic question'}
          </p>
          <div class="text-[11px] space-y-1 pt-1 border-t border-brand-border">
            <div class="text-emerald-300"><strong>✓ Correct:</strong> ${dossier.correct_answer || 'Correct'}</div>
            <div class="text-rose-300"><strong>✕ Trapping Distractor:</strong> ${dossier.distractor_misconception_answer || 'Distractor'}</div>
          </div>
        </div>

      </div>
    `;
  } else if (dossierContent) {
    dossierContent.innerHTML = `
      <div class="p-8 text-center text-slate-400 bg-brand-card rounded-xl border border-brand-border">
        No Stage 0 Domain Dossier recorded for this reel.
      </div>
    `;
  }

  // Default to Storyboard tab
  switchGate1Tab(scenes.length > 0 ? 'storyboard' : 'script');
  lucide.createIcons();
  openModal("gate1Modal");
}

function renderClipsPanel(s) {
  const el = document.getElementById("g1_clips_panel");
  if (!el) return;
  const c = s.premium && s.premium.clips;
  if (!c) { el.classList.add("hidden"); return; }
  el.classList.remove("hidden");
  const spent = (s.premium.cost && s.premium.cost.spent_usd) || 0;
  if (c.held && !c.planned) {
    el.innerHTML = `<div class="font-bold text-white mb-1">No video clips planned</div><div>No beat was long and plain enough to need a clip, so this reel stays on pictures. Spent so far: $${spent.toFixed(3)}.</div>`;
  } else if (c.held) {
    const beats = (c.beats || []).map(b => `<li>Scene ${b.beat}: ${b.motion}${b.camera ? ' (camera: ' + b.camera + ')' : ''}</li>`).join("");
    el.innerHTML = `<div class="font-bold text-white mb-1">Video clips are on hold — nothing has been paid for yet</div>
      <div class="mb-2">Spent so far: $${spent.toFixed(3)}. Making ${c.planned} clips is expected to cost about $${(c.estimate_usd || 0).toFixed(2)}. Review the pictures first; a clip is made from the accepted picture.</div>
      <ul class="list-disc ml-4 mb-2 text-slate-400">${beats}</ul>
      <button type="button" id="g1_clips_btn" onclick="approveClips(${c.estimate_usd || 0})" class="px-3 py-1.5 font-semibold bg-brand-amber text-slate-900 rounded-lg">Make ${c.planned} clips (~$${(c.estimate_usd || 0).toFixed(2)})</button>`;
  } else {
    el.innerHTML = `<span class="font-bold text-white">${c.made} of ${c.planned} video clips made</span> • clips cost $${(c.cost_usd || 0).toFixed(2)} • total spend $${spent.toFixed(3)}${(c.notes || []).length ? '<ul class="list-disc ml-4 mt-1 text-slate-400">' + c.notes.map(n => `<li>${n}</li>`).join("") + '</ul>' : ''}`;
  }
}

async function _clipCall(url, body, btn) {
  const orig = btn ? btn.innerHTML : "";
  if (btn) { btn.disabled = true; btn.innerText = "Making clips... (about a minute each)"; }
  try {
    const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", "Authorization": `Bearer ${currentToken}` }, body: JSON.stringify(body) });
    const out = await res.json();
    if (!res.ok) { alert("Clip request failed: " + (out.detail || "Server error")); return; }
    await openGate1Modal(activeJob.id);   // reloads the job and redraws the storyboard with the new clips
  } catch (err) {
    alert("Request failed: " + err);
  } finally {
    if (btn) { btn.disabled = false; btn.innerHTML = orig; }
  }
}

function approveClips(estimate) {
  if (!activeJob) return;
  if (!confirm(`Make the planned clips now? Expected cost about $${estimate.toFixed(2)} (capped). Earlier pictures and voice are not paid for again.`)) return;
  _clipCall(`/api/reels/${activeJob.id}/clips`, { confirm_usd: estimate }, document.getElementById("g1_clips_btn"));
}

function regenerateClip(sceneNum) {
  if (!activeJob) return;
  const c = (activeJob.script_data.premium || {}).clips || {};
  const est = c.estimate_usd ? c.estimate_usd / Math.max(1, c.planned) : 0.85;
  if (!confirm(`Make one new clip for scene ${sceneNum}? Expected cost about $${est.toFixed(2)}. Other clips are untouched.`)) return;
  _clipCall(`/api/reels/${activeJob.id}/scenes/${sceneNum}/clip`, { confirm_usd: est, force: true }, null);
}

async function regenerateScene(sceneNum) {
  if (!activeJob) return;
  const btn = document.getElementById(`g1_regen_btn_${sceneNum}`);
  const promptEl = document.getElementById(`g1_scene_prompt_${sceneNum}`);
  const motionEl = document.getElementById(`g1_scene_motion_${sceneNum}`);
  const imgEl = document.getElementById(`g1_scene_img_${sceneNum}`);

  const origHtml = btn ? btn.innerHTML : "";
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="animate-spin text-brand-amber">⟳</span><span>Rendering...</span>`;
  }

  try {
    const payload = {
      visual_prompt: promptEl ? promptEl.value : undefined,
      camera_motion: motionEl ? motionEl.value : undefined
    };
    const res = await fetch(`/api/reels/${activeJob.id}/scenes/${sceneNum}/regenerate`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${currentToken}`
      },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      const updatedScene = await res.json();
      if (imgEl && updatedScene.image_url) {
        imgEl.src = `${updatedScene.image_url}?t=${Date.now()}`;
      }
      if (activeJob.script_data?.storyboard?.scenes) {
        const idx = activeJob.script_data.storyboard.scenes.findIndex(s => s.scene_number === sceneNum);
        if (idx !== -1) {
          activeJob.script_data.storyboard.scenes[idx] = updatedScene;
        }
      }
    } else {
      const err = await res.json();
      alert("Visual re-roll failed: " + (err.detail || "Server error"));
    }
  } catch (err) {
    alert("Request failed: " + err);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = origHtml;
      lucide.createIcons();
    }
  }
}
