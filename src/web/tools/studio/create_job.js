// Studio page: create job (split from index.html; classic script, shares the page's globals, loaded in order)
async function handleCreateJob(e) {
  e.preventDefault();
  const tierInput = document.querySelector('input[name="generation_tier"]:checked');
  if (!tierInput) { showToast("No tier", "Pick an available tier first.", "error"); return; }
  const tier = tierInput.value.toUpperCase();
  
  // Client-side key validation: prevent launch if tier is disabled
  if (systemConfig && systemConfig.tiers && systemConfig.tiers[tierInput.value] && !systemConfig.tiers[tierInput.value].enabled) {
    const tInfo = systemConfig.tiers[tierInput.value];
    showToast("Tier Disabled", tInfo.tooltip || `Missing required API keys: ${tInfo.missing_keys.join(', ')}`, "error", 7000);
    openApiKeyModal();
    return;
  }

  const notReady = window.createReel && window.createReel.validate();
  if (notReady) { showToast("Pick a topic", notReady, "error", 5000); return; }
  if (window.createReel && window.createReel.scope() !== "topic") {   // a whole chapter or book: queued as one ordered batch
    const eng = document.querySelector('input[name="script_generator"]:checked');
    try {
      const r = await window.createReel.submitBulk({ tier: tierInput.value, script_generator: eng ? eng.value : "CLAUDE_CODE", avatar_id: document.getElementById("avatar_id") ? document.getElementById("avatar_id").value : "AUTO" });
      if (r) { showToast("Batch queued", `${r.queued.length} reels queued for ${r.label}${r.skipped.length ? ` (${r.skipped.length} already had one)` : ""}. They are made one at a time, in order.`, "success", 7000); closeModal("createModal"); fetchJobs(); }
    } catch (err) { showToast("Could not queue the batch", err.message || String(err), "error", 8000); }
    return;
  }
  if (!document.getElementById("topic_title").value.trim()) { showToast("Topic needed", "Type a topic, or pick one from the syllabus.", "error", 5000); return; }
  const scriptGenRadio = document.querySelector('input[name="script_generator"]:checked');
  const scriptGenerator = scriptGenRadio ? scriptGenRadio.value : "CLAUDE_CODE";

  const payload = {
    topic_title: document.getElementById("topic_title").value,
    exam_type: document.getElementById("exam_type").value,
    class_level: parseInt(document.getElementById("class_level").value),
    subject: document.getElementById("subject").value,
    generation_tier: tier,
    custom_prompt: (document.getElementById("custom_prompt") || {}).value || null,
    script_generator: scriptGenerator,
    avatar_id: document.getElementById("avatar_id") ? document.getElementById("avatar_id").value : "AUTO",
    pack_id: window.createReel ? window.createReel.packId() : null,
    direct_synthesis: !(document.getElementById("cr_review") || {}).checked,
    options: window.createReel ? window.createReel.options() : null
  };

  try {
    const res = await fetch("/api/reels/create", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${currentToken}`
      },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      showToast("Reel Generation Launched", `Pipeline initiated for "${payload.topic_title}"`, "success", 4000);
      closeModal("createModal");
      fetchJobs();
    } else {
      const err = await res.json();
      showToast("Could not start the reel", err.detail || "The server refused the request.", "error", 8000);
      if (/key|credential|sign in|not ready/i.test(err.detail || "")) openApiKeyModal();
    }
  } catch (err) {
    showToast("Request Failed", err.message || String(err), "error", 6000);
  }
}

let currentGate1Tab = 'storyboard';
