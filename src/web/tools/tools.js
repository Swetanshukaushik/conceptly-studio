// Studio Tools page: syllabus browser, quality panel, regeneration control, asset library.
// Talks to /api/tools/* with the token the main Studio page stores after sign-in.
const API = '/api/tools';
const token = localStorage.getItem('token') || '';
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

async function api(path, opts = {}) {
  const res = await fetch(API + path, { ...opts, headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json', ...(opts.headers || {}) } });
  if (res.status === 401) { $('authNote').classList.remove('hidden'); throw new Error('not signed in'); }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || `HTTP ${res.status}`);
  return body;
}
const post = (path, body) => api(path, { method: 'POST', body: JSON.stringify(body || {}) });
function toast(msg, bad) {
  const t = document.createElement('div');
  t.className = `fixed bottom-5 left-1/2 -translate-x-1/2 text-sm px-4 py-2 rounded-lg shadow-xl z-50 ${bad ? 'bg-red-700' : 'bg-gray-700'}`;
  t.textContent = msg; document.body.append(t); setTimeout(() => t.remove(), 4500);
}

// ---------------------------------------------------------------- tabs
const loaded = {};
function show(tab) {
  document.querySelectorAll('.tab').forEach((b) => b.classList.toggle('on', b.dataset.tab === tab));
  ['syllabus', 'quality', 'regen', 'assets'].forEach((t) => $(`tab-${t}`).classList.toggle('hidden', t !== tab));
  history.replaceState(null, '', `#${tab}`);
  if (!loaded[tab]) { loaded[tab] = true; ({ syllabus: loadSyllabus, quality: loadLive, regen: loadLive, assets: loadAssets })[tab](); }
}
document.querySelectorAll('.tab').forEach((b) => b.addEventListener('click', () => show(b.dataset.tab)));

// ---------------------------------------------------------------- 1. syllabus
let SYL = null; const selected = new Set();
const statusPill = (j) => !j ? '' : `<span class="pill ${j.status === 'PUBLISHED' ? 'bg-emerald-800 text-emerald-200' : j.status === 'FAILED' ? 'bg-red-900 text-red-200' : 'bg-amber-900 text-amber-200'}">${esc(j.status.toLowerCase())}</span>`;
async function loadSyllabus() {
  SYL = await api('/syllabus');
  const classes = SYL.tree.map((c) => c.class);
  $('sClass').innerHTML = classes.map((c) => `<option value="${c}">Class ${c}</option>`).join('');
  $('sClass').onchange = fillSubjects; fillSubjects();
}
function fillSubjects() {
  const c = SYL.tree.find((x) => String(x.class) === $('sClass').value);
  $('sSubject').innerHTML = c.subjects.map((s) => `<option value="${s.subject}">${s.subject[0].toUpperCase() + s.subject.slice(1)}</option>`).join('');
  $('sSubject').onchange = drawTree; $('sSearch').oninput = drawTree; drawTree();
}
function drawTree() {
  const c = SYL.tree.find((x) => String(x.class) === $('sClass').value), s = c.subjects.find((x) => x.subject === $('sSubject').value);
  const q = $('sSearch').value.trim().toLowerCase();
  $('sTree').innerHTML = (s ? s.chapters : []).map((ch) => {
    const topics = ch.topics.filter((t) => !q || t.title.toLowerCase().includes(q) || (t.fact || '').toLowerCase().includes(q) || ch.title.toLowerCase().includes(q));
    if (!topics.length) return '';
    return `<details ${q ? 'open' : ''} class="rounded-lg"><summary class="px-2 py-1.5 hover:bg-gray-800 rounded-lg font-medium">Ch ${ch.no}. ${esc(ch.title)} <span class="text-gray-500 text-xs">(${ch.topics.length})</span></summary>
      ${topics.map((t) => `<div class="flex items-center gap-2 pl-5 pr-2 py-1 hover:bg-gray-800/60 rounded">
        <input type="checkbox" data-id="${t.id}" ${selected.has(t.id) ? 'checked' : ''} ${t.live || (SYL.jobs[t.id] && SYL.jobs[t.id].status !== 'FAILED') ? 'disabled title="already has a reel"' : ''}>
        <button class="text-left flex-1 hover:text-white" data-open="${t.id}">${esc(t.title)}</button>${t.live ? '<span class="pill bg-emerald-800 text-emerald-200">live</span>' : statusPill(SYL.jobs[t.id])}</div>`).join('')}</details>`;
  }).join('') || '<p class="text-gray-500">No topics.</p>';
  $('sTree').querySelectorAll('input[data-id]').forEach((i) => i.onchange = () => { i.checked ? selected.add(i.dataset.id) : selected.delete(i.dataset.id); $('sSelCount').textContent = selected.size; });
  $('sTree').querySelectorAll('[data-open]').forEach((b) => b.onclick = () => openTopic(b.dataset.open));
}
async function openTopic(id) {
  $('sDetail').innerHTML = 'Loading…';
  const p = await api(`/syllabus/topic/${encodeURIComponent(id)}`), L = p.learning || {};
  const shots = (p.storyboard || []).map((s) => `<li><span class="text-gray-500 text-xs">${esc(s.role || '')} · ${esc(s.seconds || '')}s · ${esc(s.framing || '')}</span><br>${esc(s.beat || '')}</li>`).join('');
  $('sDetail').innerHTML = `<p class="text-xs text-gray-500">Class ${p.ncert.class} · ${esc(p.ncert.book || '')} · Ch ${p.ncert.chapter_no} ${esc(p.ncert.chapter_title || '')}</p>
    <h2 class="text-lg font-semibold mt-1">${esc(p.topic.title)}</h2>
    <p class="mt-3"><span class="text-gray-400">Must teach:</span> ${esc(L.core_fact || '')}</p>
    <p class="text-gray-400 text-xs mt-1">${p.seconds ? `${p.seconds} s reel · ` : ''}${esc(L.pace || '')}</p>
    ${shots ? `<h3 class="mt-4 font-medium">Storyboard</h3><ol class="list-decimal pl-5 text-gray-300 space-y-1 mt-1">${shots}</ol>` : ''}
    <h3 class="mt-4 font-medium">Syllabus grounding</h3>
    ${p.syllabus ? `<pre class="whitespace-pre-wrap text-xs bg-gray-900/70 p-3 rounded-lg mt-1 max-h-72 overflow-auto">${esc(p.syllabus)}</pre>` : `<p class="text-xs text-amber-300 mt-1">${esc(p.syllabus_note || 'No local NCERT text indexed for this topic yet.')}</p>`}
    <button class="mt-4 text-sm px-3 py-1.5 rounded-lg border border-gray-600 hover:bg-gray-800" id="sOne">Select this topic</button>`;
  $('sOne').onclick = () => { selected.add(id); $('sSelCount').textContent = selected.size; drawTree(); };
}
$('sGen').onclick = async () => {
  if (!selected.size) return toast('Select topics first');
  if (!confirm(`Create and queue ${selected.size} reel job(s) on the ${$('sTier').selectedOptions[0].text} tier? Script engine: ${$('sEngine').selectedOptions[0].text}.`)) return;
  try {
    const r = await post('/syllabus/generate', { topic_ids: [...selected], tier: $('sTier').value, script_generator: $('sEngine').value });
    toast(`Queued ${r.queued.length}; skipped ${r.skipped.length}`); selected.clear(); $('sSelCount').textContent = 0; await loadSyllabus();
  } catch (e) { toast(e.message, true); }
};

// ---------------------------------------------------------------- live reels (quality + regeneration)
let LIVE = [];
async function loadLive() {
  LIVE = (await api('/live')).reels;
  drawQualityList(); drawRegen();
}
const scoreBadge = (q) => !q ? '<span class="text-gray-500 text-xs">not checked</span>'
  : `<span class="pill ${q.hard ? 'bg-red-900 text-red-200' : q.total >= 85 ? 'bg-emerald-800 text-emerald-200' : 'bg-amber-900 text-amber-200'}">${q.total}/100${q.hard ? ` · ${q.hard} blocking` : ''}</span>`;
function drawQualityList() {
  $('qList').innerHTML = LIVE.map((r) => `<button data-q="${r.short}" class="w-full text-left flex justify-between items-center gap-2 px-2 py-1.5 rounded hover:bg-gray-800">
    <span class="truncate">${esc(r.title)}</span>${scoreBadge(r.quality)}</button>`).join('') || '<p class="text-gray-500">No live reels found (output/class6_app_bundle.json).</p>';
  $('qList').querySelectorAll('[data-q]').forEach((b) => b.onclick = () => openQuality(b.dataset.q));
}
const METRIC = { framing: 'Framing', sync: 'Voice sync', motion: 'Motion', depth: 'Depth', surface: 'Surfaces', lighting: 'Lighting', audio: 'Audio', realism: 'Realism', readability: 'Readability', science: 'Accuracy' };
async function openQuality(short) {
  const r = LIVE.find((x) => x.short === short), q = await api(`/quality/${short}`);
  const head = `<div class="flex justify-between items-start"><div><h2 class="text-lg font-semibold">${esc(r.title)}</h2><p class="text-xs text-gray-500">${esc(r.chapter || '')} · job ${short}${q.when ? ` · checked ${esc(q.when)}` : ''}</p></div>
    <button id="qRun" class="text-sm px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500">${q.missing ? 'Run check' : 'Run again'}</button></div>`;
  if (q.missing) { $('qDetail').innerHTML = head + '<p class="text-sm text-gray-400 mt-4">Not checked yet. A check renders the reel’s scenes and takes about a minute.</p>'; }
  else {
    const bars = Object.entries(q.scores).map(([k, v]) => `<div class="flex items-center gap-2"><span class="w-24 text-xs text-gray-400">${METRIC[k] || k}</span><div class="flex-1 h-2 bg-gray-800 rounded"><div class="h-2 rounded ${v >= 8 ? 'bg-emerald-500' : v >= 5 ? 'bg-amber-500' : 'bg-red-500'}" style="width:${v * 10}%"></div></div><span class="w-8 text-xs text-right">${v}</span></div>`).join('');
    const list = (xs, cls) => xs.map((p) => `<li class="${cls}">${esc(p)}</li>`).join('');
    $('qDetail').innerHTML = head + `<p class="mt-3 text-2xl font-bold">${q.total}<span class="text-sm text-gray-500">/100</span></p>
      <div class="grid md:grid-cols-2 gap-6 mt-3"><div class="space-y-1.5">${bars}</div>
      <div class="flex gap-2 flex-wrap">${(q.stills || []).map((s) => `<img src="/quality/${s}?v=${Date.now()}" class="w-28 rounded-lg border border-gray-700">`).join('') || '<p class="text-xs text-gray-500">No frames.</p>'}</div></div>
      <h3 class="mt-5 font-medium">Blocking problems <span class="text-gray-500 text-sm">(${q.hard.length})</span></h3><ul class="text-sm mt-1 space-y-1 list-disc pl-5">${list(q.hard, 'text-red-300') || '<li class="text-emerald-300 list-none -ml-5">None: this reel can be published.</li>'}</ul>
      <h3 class="mt-4 font-medium">Advisories <span class="text-gray-500 text-sm">(${q.advisory.length})</span></h3><ul class="text-sm mt-1 space-y-1 list-disc pl-5 text-gray-300">${list(q.advisory, '')}</ul>`;
  }
  $('qRun').onclick = async () => { try { await post(`/quality/${short}/run`); toast('Quality check queued'); openTasks(); } catch (e) { toast(e.message, true); } };
}

// ---------------------------------------------------------------- 3. regeneration
function drawRegen() {
  $('rRows').innerHTML = LIVE.map((r) => `<tr class="border-b border-gray-800/70 hover:bg-gray-800/30">
    <td class="p-2 text-center"><input type="checkbox" data-r="${r.short}"></td>
    <td class="p-2"><div class="font-medium">${esc(r.title)}</div><div class="text-xs text-gray-500">${esc(r.chapter || '')} · ${r.short}</div></td>
    <td class="p-2 text-xs">${r.design ? `<span class="pill ${r.design.kind === 'real' ? 'bg-emerald-900 text-emerald-200' : 'bg-indigo-900 text-indigo-200'}">${r.design.kind === 'real' ? 'outdoor real' : 'redesign'}</span>` : '<span class="text-gray-500">original</span>'}</td>
    <td class="p-2">${scoreBadge(r.quality)}</td>
    <td class="p-2 text-xs">${r.previews.length ? `<button class="underline text-indigo-300" data-cmp="${r.short}">compare ${esc(r.previews.at(-1).match(/_v\d+/)?.[0] || '')}</button>` : '<span class="text-gray-500">none</span>'}</td>
    <td class="p-2 text-xs space-x-1 whitespace-nowrap">
      <button class="px-2 py-1 rounded border border-gray-600 hover:bg-gray-800" data-act="preview" data-j="${r.short}">Preview</button>
      <button class="px-2 py-1 rounded bg-emerald-800 hover:bg-emerald-700" data-act="publish" data-j="${r.short}">Publish…</button>
      ${r.previous_url ? `<button class="px-2 py-1 rounded border border-amber-700 text-amber-300 hover:bg-amber-900/30" data-act="rollback" data-j="${r.short}">Rollback…</button>` : ''}
    </td></tr>`).join('');
  $('rRows').querySelectorAll('[data-act]').forEach((b) => b.onclick = () => regen(b.dataset.act, [b.dataset.j]));
  $('rRows').querySelectorAll('[data-cmp]').forEach((b) => b.onclick = () => compare(b.dataset.cmp));
}
const picked = () => [...document.querySelectorAll('[data-r]:checked')].map((i) => i.dataset.r);
$('rAll').onchange = (e) => document.querySelectorAll('[data-r]').forEach((i) => { i.checked = e.target.checked; });
$('rPreviewSel').onclick = () => regen('preview', picked());
$('rPublishSel').onclick = () => regen('publish', picked());
async function regen(act, jobs) {
  if (!jobs.length) return toast('Select reels first');
  const names = jobs.map((j) => LIVE.find((r) => r.short === j)?.title || j).join(', ');
  if (act !== 'preview' && !confirm(`${act === 'publish' ? 'Publish' : 'Roll back'} ${jobs.length} reel(s) in the live Conceptly app?\n\n${names}\n\n${act === 'publish' ? 'Each is rendered, checked, uploaded as a new file and switched live; the old link is logged for rollback.' : 'Each goes back to the video it showed before its last republish.'}`)) return;
  try { const r = await post(`/regen/${act}`, { jobs, confirm: act !== 'preview' }); toast(`${r.tasks.length} task(s) queued`); openTasks(); } catch (e) { toast(e.message, true); }
}
function compare(short) {
  const r = LIVE.find((x) => x.short === short), v = r.previews.at(-1);
  $('rCompare').classList.remove('hidden');
  $('rCompare').innerHTML = `<div class="flex justify-between mb-3"><h3 class="font-semibold">${esc(r.title)}: live vs new render</h3><button class="text-gray-400" onclick="this.closest('#rCompare').classList.add('hidden')">✕</button></div>
    <div class="flex gap-4 flex-wrap"><figure><figcaption class="text-xs text-gray-400 mb-1">Live now</figcaption>${r.live_url ? `<video src="${esc(r.live_url)}" controls class="w-64 rounded-lg"></video>` : '<p class="text-xs">no link</p>'}</figure>
    <figure><figcaption class="text-xs text-gray-400 mb-1">New render (${esc(v)})</figcaption><video src="/republish/${encodeURIComponent(v)}" controls class="w-64 rounded-lg"></video></figure></div>`;
  $('rCompare').scrollIntoView({ behavior: 'smooth' });
}

// ---------------------------------------------------------------- 4. assets
let ASSETS = null;
async function loadAssets() { ASSETS = await api('/assets'); $('aSearch').oninput = drawAssets; drawAssets(); }
function drawAssets() {
  const q = $('aSearch').value.trim().toLowerCase(), hit = (a) => !q || JSON.stringify(a).toLowerCase().includes(q);
  const card = (a, sub) => `<div class="card overflow-hidden"><div class="aspect-square bg-gray-900 flex items-center justify-center">${a.thumb ? `<img src="${esc(a.thumb)}" loading="lazy" class="w-full h-full object-cover">` : '<span class="text-xs text-gray-600">no thumbnail</span>'}</div>
    <div class="p-2"><p class="text-sm font-medium truncate" title="${esc(a.id)}">${esc(a.name || a.id)}</p><p class="text-[11px] text-gray-400 line-clamp-2">${esc(sub || '')}</p>
    <p class="text-[10px] mt-1 ${String(a.licence || '').includes('CC0') ? 'text-emerald-400' : 'text-amber-300'}">${esc(a.licence || '')}${a.source ? ` · <a href="${esc(a.source)}" target="_blank" class="underline">source</a>` : ''}</p></div></div>`;
  const grid = (title, xs, sub) => { const f = xs.filter(hit); return f.length ? `<h2 class="font-semibold mt-2 mb-2">${title} <span class="text-gray-500 text-sm">(${f.length})</span></h2><div class="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 xl:grid-cols-8 gap-3 mb-6">${f.map((a) => card(a, sub(a))).join('')}</div>` : ''; };
  $('aGrid').innerHTML = grid('3D models', ASSETS.models, (m) => [m.real_height_m ? `${m.real_height_m} m tall` : '', m.clips ? `moves: ${m.clips.join(', ')}` : '', m.about].filter(Boolean).join(' · '))
    + grid('Photographed environments', ASSETS.hdri, (h) => h.use) + grid('Surfaces and textures', ASSETS.textures, (t) => t.about);
  $('aThumbs').textContent = ASSETS.missing_thumbs.length ? `Render ${ASSETS.missing_thumbs.length} missing thumbnails` : 'All thumbnails present';
}
$('aThumbs').onclick = async () => { try { const r = await post('/assets/thumbs'); toast(r.message || 'Thumbnail rendering queued'); if (!r.message) openTasks(); } catch (e) { toast(e.message, true); } };

// ---------------------------------------------------------------- background tasks
function openTasks() { $('tasksPanel').classList.remove('hidden'); pollTasks(); }
$('tasksBtn').onclick = () => $('tasksPanel').classList.toggle('hidden');
$('tasksClose').onclick = () => $('tasksPanel').classList.add('hidden');
let lastActive = 0;
async function pollTasks() {
  try {
    const { tasks } = await api('/tasks'), active = tasks.filter((t) => t.state === 'queued' || t.state === 'running');
    $('taskCount').textContent = active.length;
    $('tasksList').innerHTML = tasks.map((t) => `<div class="border border-gray-800 rounded-lg p-2"><div class="flex justify-between"><span class="font-medium">${esc(t.label)}</span>
      <span class="pill ${t.state === 'done' ? 'bg-emerald-900 text-emerald-200' : t.state === 'failed' ? 'bg-red-900 text-red-200' : 'bg-amber-900 text-amber-200'}">${t.state}</span></div>
      ${t.result && t.result.report ? `<p class="mt-1 text-gray-300">${esc(t.result.report.result || '')}</p>` : ''}
      ${t.state !== 'done' && t.log_tail ? `<pre class="mt-1 text-[10px] text-gray-400 whitespace-pre-wrap max-h-28 overflow-auto">${esc(t.log_tail.split('\n').slice(-6).join('\n'))}</pre>` : ''}</div>`).join('') || '<p class="text-gray-500">No tasks yet.</p>';
    if (lastActive && !active.length && (loaded.quality || loaded.regen)) loadLive();   // something finished: refresh scores and previews
    if (lastActive && !active.length && loaded.assets) loadAssets();
    lastActive = active.length;
  } catch (e) { /* signed out: the note is shown */ }
}
setInterval(pollTasks, 4000);

if (!token) $('authNote').classList.remove('hidden');
show((location.hash || '#syllabus').slice(1));
window.addEventListener('hashchange', () => show((location.hash || '#syllabus').slice(1)));   // links to a tab (and back/forward) switch it without a reload
pollTasks();
