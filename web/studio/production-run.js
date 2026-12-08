const terminal = new Set(["done", "failed", "cancelled"]);
function stages(visualStyle) {
  return [
    ["crew", "Parallel crew"],
    ["motion", visualStyle === "comfy" ? "ComfyUI images"
      : visualStyle === "cards" ? "Shot cards" : "Illustrated motion"],
    ["narration", "Local voice"], ["render", "MP4 export"],
  ];
}

export function createProductionRun({ $, api, el, getTimeline, onReady, onActive }) {
  const start = $("produceFilm");
  const voice = $("produceNarration");
  const scriptMode = $("produceScriptMode");
  const visualStyle = $("produceVisualStyle");
  const visualNote = $("produceVisualNote");
  const usePlan = $("producePlanWriter");
  const planOptions = $("productionPlanOptions");
  const planModel = $("productionPlanModel");
  let comfyReachable = false;
  const planNote = $("productionPlanNote");
  const brief = $("productionBrief");
  const progress = $("productionProgress");
  const list = $("productionStages");
  const status = $("productionStatus");
  const download = $("productionDownload");
  let projectId = null;
  let run = null;
  let starting = false;
  let polling = null;
  let timer = null;

  function display() {
    const active = Boolean(starting || run && !terminal.has(run.phase));
    const timeline = getTimeline();
    const comfy = visualStyle.value === "comfy";
    const checkpoint = $("comfyCheckpoint")?.value || "";
    const steps = Number($("comfySteps")?.value) || 20;
    start.disabled = active || !timeline || timeline.project_id !== projectId || Boolean(timeline.clips.length)
      || brief.value.trim().length < 5 || (usePlan.checked && !planModel.value)
      || (comfy && (!checkpoint || !comfyReachable));
    voice.disabled = active;
    scriptMode.disabled = active;
    visualStyle.disabled = active;
    usePlan.disabled = planModel.disabled = active;
    planOptions.hidden = !usePlan.checked;
    visualNote.textContent = comfy
      ? !comfyReachable
        ? "ComfyUI is offline. Start its local server before producing with ComfyUI."
        : checkpoint
          ? `One ComfyUI image per shot with ${checkpoint} at ${steps} steps. Runs locally and can take several minutes.`
          : "Select a ComfyUI checkpoint in the Crew panel before producing with ComfyUI."
      : visualStyle.value === "cards"
        ? "Editable shot cards are placed without image generation."
        : "Illustrated motion is generated locally without a model.";
    onActive(active);
    progress.hidden = !run;
    const activeStages = stages(visualStyle.value).filter(([id]) => id !== "narration" || run?.narration !== false);
    const current = activeStages.findIndex(([id]) => id === run?.phase);
    list.replaceChildren(...activeStages.map(([id, name], index) => {
      const step = el("li", "production-step", name);
      if (run?.phase === "done" || current > index) step.dataset.state = "done";
      if (run?.phase === id) step.setAttribute("aria-current", "step");
      return step;
    }));
    status.textContent = run?.phase === "done" ? `Video ready · ${run.duration_s} s`
      : run?.phase === "failed" ? run.error
      : run?.phase === "cancelled" ? "Production stopped"
      : activeStages[current]?.[1] || "Preparing production";
    download.hidden = !run?.video_url || run.phase !== "done";
    if (!download.hidden) download.href = run.video_url;
  }

  function path(id) {
    return `/api/studio/projects/${encodeURIComponent(id)}/production-run`;
  }

  async function poll() {
    const id = projectId;
    if (!id || starting || polling === id) return;
    clearTimeout(timer);
    polling = id;
    const wasActive = run && !terminal.has(run.phase);
    try {
      const response = await api(path(id));
      if (id !== projectId) return;
      run = response.run;
      display();
      if (run && wasActive && terminal.has(run.phase)) await onReady(id);
    } catch (error) {
      if (id === projectId && run) status.textContent = error.message;
    } finally {
      if (polling === id) polling = null;
      if (id === projectId && run && !terminal.has(run.phase)) timer = setTimeout(poll, 1200);
    }
  }

  start.addEventListener("click", async () => {
    const id = projectId;
    if (start.disabled) return;
    const revision = getTimeline().revision;
    starting = true;
    display();
    let accepted = false;
    try {
      const response = await api(path(id), {
        method: "POST",
        body: JSON.stringify({
          brief: brief.value.trim(), revision, narration: voice.checked,
          input_mode: scriptMode.checked ? "script" : "brief",
          chatgpt_writer: usePlan.checked ? planModel.value : null,
          image_style: visualStyle.value,
          ...(visualStyle.value === "comfy" ? {
            comfy_checkpoint: $("comfyCheckpoint").value,
            comfy_steps: Number($("comfySteps").value) || 20,
            comfy_animate: true,
          } : {}),
        }),
      });
      if (id === projectId) run = response.run;
      accepted = true;
    } catch (error) {
      if (id === projectId) run = { phase: "failed", error: error.message };
    } finally {
      starting = false;
      display();
      if (accepted || id !== projectId) void poll();
    }
  });
  usePlan.addEventListener("change", async () => {
    display();
    if (!usePlan.checked) return;
    planModel.replaceChildren();
    planNote.textContent = "Loading models from the linked ChatGPT account…";
    display();
    try {
      const { models } = await api("/api/chatgpt/models", { method: "POST", body: "{}" });
      planModel.replaceChildren(...models.map((model) => new Option(model.display_name, model.slug)));
      planNote.textContent = models.length ? "Uses the linked account’s allowance for one role."
        : "Connect an eligible ChatGPT account in AI Accounts.";
    } catch (error) {
      planNote.textContent = error.message;
    } finally {
      display();
    }
  });
  brief.addEventListener("input", display);
  visualStyle.addEventListener("change", display);
  document.addEventListener("comfy-status", (event) => {
    comfyReachable = Boolean(event.detail?.reachable);
    display();
  });
  $("comfyCheckpoint").addEventListener("change", display);
  $("comfySteps").addEventListener("input", display);
  return {
    display,
    refresh: poll,
    setProject(id) {
      if (projectId === id) return;
      clearTimeout(timer);
      projectId = id;
      run = null;
      display();
      void poll();
    },
  };
}
