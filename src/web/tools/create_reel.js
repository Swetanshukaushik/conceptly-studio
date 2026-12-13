// New reel form: topic from the NCERT syllabus (or any topic), visual world, engagement options.
// Fills window.createReel, which handleCreateJob (index.html) reads for pack_id and options.
(function () {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const auth = () => ({ Authorization: `Bearer ${localStorage.getItem('token') || ''}` });
  let SYL = null, OPTS = null, mode = 'syllabus', pack = null, look = 'auto';
  const SUBJ = { science: 'Science', maths: 'Mathematics', physics: 'Physics', chemistry: 'Chemistry' };

  async function load() {
    try {
      const [s, o] = await Promise.all([fetch('/api/tools/syllabus', { headers: auth() }).then((r) => r.json()), fetch('/api/tools/create-options', { headers: auth() }).then((r) => r.json())]);
      SYL = s; OPTS = o; fillClasses(); drawLooks();
    } catch (e) { setMode('free'); }
  }

  // ---------------- topic source
  function setMode(m) {
    mode = m;
    document.querySelectorAll('[data-src]').forEach((b) => b.classList.toggle('src-on', b.dataset.src === m));
    $('cr_syllabus').classList.toggle('hidden', m !== 'syllabus');
    $('cr_free').classList.toggle('hidden', m !== 'free');
    $('topic_title').required = m === 'free';
    if (m === 'free') pack = null;
    summary();
  }
  function fillClasses() {
    if (!SYL || !SYL.tree) return;
    $('cr_class').innerHTML = SYL.tree.map((c) => `<option value="${c.class}">Class ${c.class}</option>`).join('');
    $('cr_class').value = '6'; fillSubjects();
  }
  function fillSubjects() {
    const c = SYL.tree.find((x) => String(x.class) === $('cr_class').value);
    $('cr_subject').innerHTML = c.subjects.map((s) => `<option value="${s.subject}">${SUBJ[s.subject] || s.subject}</option>`).join('');
    fillChapters();
  }
  function fillChapters() {
    const c = SYL.tree.find((x) => String(x.class) === $('cr_class').value), s = c.subjects.find((x) => x.subject === $('cr_subject').value);
    $('cr_chapter').innerHTML = (s ? s.chapters : []).map((ch) => `<option value="${ch.no}">Ch ${ch.no}. ${esc(ch.title)}</option>`).join('');
    fillTopics();
  }
  function chapter() {
    const c = SYL.tree.find((x) => String(x.class) === $('cr_class').value), s = c && c.subjects.find((x) => x.subject === $('cr_subject').value);
    return s && s.chapters.find((ch) => String(ch.no) === $('cr_chapter').value);
  }
  function fillTopics() {
    const ch = chapter();
    $('cr_topics').innerHTML = (ch ? ch.topics : []).map((t) => {
      const j = SYL.jobs[t.id], has = j && j.status !== 'FAILED';
      return `<button type="button" data-pack="${t.id}" class="text-left p-2.5 rounded-xl border border-brand-border bg-brand-card hover:border-brand-cobalt transition">
        <div class="flex items-start justify-between gap-2"><span class="text-sm font-semibold text-white">${esc(t.title)}</span>${has ? `<span class="text-[9px] px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300 shrink-0">has a reel</span>` : ''}</div>
        <p class="text-[11px] text-slate-400 mt-0.5 line-clamp-2">${esc(t.fact || '')}</p></button>`;
    }).join('') || '<p class="text-xs text-slate-500">No topics in this chapter.</p>';
    $('cr_topics').querySelectorAll('[data-pack]').forEach((b) => b.onclick = () => pick(b.dataset.pack));
    pick(null);
  }
  function pick(id) {
    const ch = chapter(), t = id && ch && ch.topics.find((x) => x.id === id);
    pack = t ? id : null;
    $('cr_topics').querySelectorAll('[data-pack]').forEach((b) => b.classList.toggle('pack-on', b.dataset.pack === pack));
    if (t) {   // the hidden fields the existing submit reads
      $('topic_title').value = t.title; $('exam_type').value = 'SCHOOL'; $('subject').value = SUBJ[$('cr_subject').value] || $('cr_subject').value;
      ensureClass($('cr_class').value); $('class_level').value = $('cr_class').value;
    }
    $('cr_picked').innerHTML = t ? `<span class="text-emerald-300">✓ Grounded in NCERT Class ${esc($('cr_class').value)} · ${esc(ch.title)}</span>` : '<span class="text-slate-500">Pick a topic above.</span>';
    summary();
  }
  function ensureClass(v) {   // the free-topic class list starts at 9; syllabus topics go down to Class 1
    const sel = $('class_level');
    if (![...sel.options].some((o) => o.value === String(v))) {
      sel.innerHTML = Array.from({ length: 12 }, (_, i) => `<option value="${i + 1}">Class ${i + 1}</option>`).join('');
    }
  }

  // ---------------- visual world
  function drawLooks() {
    const cards = [{ name: 'auto', label: 'Auto', description: 'The designer picks the best world for each topic.', thumb: null }].concat(OPTS.looks);
    $('cr_looks').innerHTML = cards.map((l) => `<button type="button" data-look="${l.name}" title="${esc(l.description)}" class="look-card relative rounded-xl overflow-hidden border border-brand-border bg-brand-card text-left">
      <div class="aspect-square ${l.thumb ? '' : 'flex items-center justify-center bg-gradient-to-br from-indigo-600/40 to-cyan-500/30'}">${l.thumb ? `<img src="${l.thumb}" class="w-full h-full object-cover" loading="lazy">` : '<span class="text-2xl">✨</span>'}</div>
      <div class="px-2 py-1.5"><p class="text-[11px] font-semibold text-white truncate">${esc(l.label)}</p>${l.photographed ? '<p class="text-[9px] text-emerald-300">real photo world</p>' : ''}</div></button>`).join('');
    $('cr_looks').querySelectorAll('[data-look]').forEach((b) => b.onclick = () => { look = b.dataset.look; markLook(); summary(); });
    markLook();
  }
  function markLook() {
    $('cr_looks').querySelectorAll('[data-look]').forEach((b) => b.classList.toggle('look-on', b.dataset.look === look));
    const l = look === 'auto' ? null : OPTS.looks.find((x) => x.name === look);
    $('cr_look_desc').textContent = l ? l.description : 'Auto: the designer picks the world that teaches this topic best (a photographed field for plants and animals, a lab for chemistry, space for astronomy, a clean board for maths).';
  }

  // ---------------- options and summary
  function options() {
    return { look, grounding: $('cr_grounding').checked ? 'on' : 'off', quiz: $('cr_quiz').checked ? 'end' : 'off', keywords: $('cr_keywords').checked ? 'auto' : 'off', camera: $('cr_camera').value };
  }
  function summary() {
    const o = options(), bits = [];
    bits.push(mode === 'syllabus' ? (pack ? 'NCERT topic' : 'pick a topic') : 'any topic');
    bits.push(o.look === 'auto' ? 'auto world' : (OPTS && (OPTS.looks.find((x) => x.name === o.look) || {}).label) || o.look);
    if (o.quiz === 'end') bits.push('quiz'); if (o.keywords === 'auto') bits.push('key terms'); if (o.grounding === 'on') bits.push('grounded');
    const el = $('cr_summary'); if (el) el.textContent = bits.join(' · ');
  }
  function validate() {
    if (mode === 'syllabus' && !pack) { return 'Pick a topic from the syllabus, or switch to "Any topic".'; }
    return null;
  }

  window.createReel = { packId: () => (mode === 'syllabus' ? pack : null), options, validate };
  window.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('[data-src]').forEach((b) => b.onclick = () => setMode(b.dataset.src));
    $('cr_class').onchange = fillSubjects; $('cr_subject').onchange = fillChapters; $('cr_chapter').onchange = fillTopics;
    ['cr_grounding', 'cr_quiz', 'cr_keywords', 'cr_camera'].forEach((id) => $(id).addEventListener('change', summary));
    setMode('syllabus'); load();
  });
})();
