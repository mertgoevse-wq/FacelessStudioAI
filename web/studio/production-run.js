const terminal = new Set(["done", "failed", "cancelled"]);
const FILM = new Set(["auto", "code", "ltx", "wan", "open-generative"]);
const ENGINE_LABELS = {
  auto: "Auto local film", code: "Code film", ltx: "LTX-Video", wan: "Wan2.1",
  "open-generative": "Open Generative AI (Wan2GP)",
  comfy: "ComfyUI images", motion: "Illustrated motion", cards: "Shot cards",
};
const QUALITY_NOTE = {
  code: "Preview renders 480 px frames on the local GPU; Standard and Final take longer.",
  ltx: "The selected LTX-Video checkpoint runs on the local ComfyUI server.",
  wan: "The selected Wan2.1 model runs on the local ComfyUI server.",
  "open-generative": "One shot per local Wan2GP MCP job; the model stays on the GPU machine.",
};
function stages(visualStyle) {
  const motion = visualStyle === "auto" ? "Auto local film"
    : visualStyle === "open-generative" ? "Wan2GP shots"
    : FILM.has(visualStyle)
    ? visualStyle === "code" ? "Code film" : `${visualStyle.toUpperCase()} shots`
    : visualStyle === "comfy" ? "ComfyUI images"
      : visualStyle === "cards" ? "Shot cards" : "Illustrated motion";
  return [["crew", "Parallel crew"], ["motion", motion], ["narration", "Local voice"], ["render", "MP4 export"]];
}

export function createProductionRun({ $, api, el, getTimeline, onReady, onActive }) {
  const start = $("produceFilm");
  const voice = $("produceNarration");
  const scriptMode = $("produceScriptMode");
  const visualStyle = $("produceVisualStyle");
  const visualNote = $("produceVisualNote");
  const filmLook = $("produceFilmLook");
  const filmLookRow = $("produceFilmLookRow");
  const filmQuality = $("produceFilmQuality");
  const filmQualityRow = $("produceFilmQualityRow");
  const usePlan = $("producePlanWriter");
  const planOptions = $("productionPlanOptions");
  const planModel = $("productionPlanModel");
  const planNote = $("productionPlanNote");
  const brief = $("productionBrief");
  const progress = $("productionProgress");
  const list = $("productionStages");
  const status = $("productionStatus");
  const provenance = $("productionProvenance");
  const qcList = $("productionQc");
  const download = $("productionDownload");
  let projectId = null;
  let run = null;
  let starting = false;
  let polling = null;
  let timer = null;
  let comfyReachable = false;
  let filmEngines = null;
  let engineRequest = null;
  let engineError = false;

  function engineFor(style) {
    return (filmEngines || []).find((item) => item.id === style) || null;
  }

  function lookLabel() {
    const label = filmLook.selectedOptions?.[0]?.textContent || "Paper diorama";
    return label.split(":")[0];
  }

  function filmNote(style, engine) {
    if (style === "auto") {
      const candidate = ["code", "open-generative", "ltx", "wan"]
        .map((key) => engineFor(key)).find((item) => item?.available);
      return `Picks the best installed local engine${candidate ? ` (currently ${candidate.label})` : ""}, then uses the selected look and quality.`;
    }
    if (!engine) return engineError
      ? "Could not read the local film engines. Check the Studio server, then reload."
      : "Checking the local film engines…";
    if (!engine.available) return engine.reason || `${style.toUpperCase()} is unavailable.`;
    if (style === "code") {
      return `Renders every frame on the local GPU with the ${lookLabel()} look. ${QUALITY_NOTE.code}`;
    }
    if (style === "open-generative") return QUALITY_NOTE[style];
    const model = engine.models?.[0] ? ` Model: ${engine.models[0]}.` : "";
    return `${engine.label} through ${engine.comfy}. ${QUALITY_NOTE[style]}${model}`;
  }

  function renderQc(qc) {
    qcList.hidden = !qc;
    if (!qc) {
      qcList.replaceChildren();
      return;
    }
    qcList.replaceChildren(...(qc.checks || []).map((check) => {
      const item = el("li", null, check.detail);
      item.dataset.state = check.status;
      return item;
    }));
  }

  function display() {
    const active = Boolean(starting || run && !terminal.has(run.phase));
    const timeline = getTimeline();
    const style = visualStyle.value;
    const film = FILM.has(style);
    const needsCheckpoint = style === "comfy";
    const engine = film ? engineFor(style) : null;
    const checkpoint = $("comfyCheckpoint")?.value || "";
    const steps = Number($("comfySteps")?.value) || 20;
    const blocked = (needsCheckpoint && (!checkpoint || !comfyReachable))
      || (film && style !== "auto" && (!engine || !engine.available));
    start.disabled = active || !timeline || timeline.project_id !== projectId
      || Boolean(timeline.clips.length) || brief.value.trim().length < 5
      || (usePlan.checked && !planModel.value) || blocked;
    voice.disabled = active;
    scriptMode.disabled = active;
    visualStyle.disabled = active;
    filmLook.disabled = active;
    filmQuality.disabled = active;
    usePlan.disabled = planModel.disabled = active;
    planOptions.hidden = !usePlan.checked;
    filmLookRow.hidden = !film;
    filmQualityRow.hidden = style !== "code" && style !== "auto";
    visualNote.textContent = film
      ? filmNote(style, engine)
      : needsCheckpoint
        ? !comfyReachable
          ? "ComfyUI is offline. Start its local server before producing with ComfyUI."
          : checkpoint
            ? `One ComfyUI image per shot with ${checkpoint} at ${steps} steps. Runs locally and can take several minutes.`
            : "Select a ComfyUI checkpoint in the Crew panel before producing with ComfyUI."
        : style === "cards"
          ? "Editable shot cards are placed without image generation."
          : "Illustrated motion is generated locally without a model.";
    onActive(active);
    progress.hidden = !run;
    const activeStages = stages(style).filter(([id]) => id !== "narration" || run?.narration !== false);
    const current = activeStages.findIndex(([id]) => id === run?.phase);
    list.replaceChildren(...activeStages.map(([id, name], index) => {
      const step = el("li", "production-step", name);
      if (run?.phase === "done" || current > index) step.dataset.state = "done";
      if (run?.phase === id) step.setAttribute("aria-current", "step");
      return step;
    }));
    status.textContent = run?.phase === "done" ? `Video ready, ${run.duration_s} s`
      : run?.phase === "failed" ? run.error
      : run?.phase === "cancelled" ? "Production stopped"
      : activeStages[current]?.[1] || "Preparing production";
    provenance.hidden = !run?.film_engine;
    if (run?.film_engine) {
      const parts = [ENGINE_LABELS[run.film_engine] || run.film_engine];
      if (run.film_look) parts.push(run.film_look);
      if (run.film_quality) parts.push(run.film_quality);
      if (run.film_seed) parts.push(`seed ${run.film_seed}`);
      provenance.textContent = `Produced with ${parts.join(", ")}.`;
    }
    renderQc(run?.qc);
    download.hidden = !run?.video_url || run.phase !== "done";
    if (!download.hidden) download.href = run.video_url;
  }

  function path(id) {
    return `/api/studio/projects/${encodeURIComponent(id)}/production-run`;
  }

  async function loadEngines() {
    if (engineRequest) return engineRequest;
    engineRequest = (async () => {
      try {
        const response = await api("/api/studio/film/engines");
        filmEngines = response.engines || [];
        engineError = false;
        const looks = response.looks || [];
        if (looks.length) {
          const selected = filmLook.value;
          filmLook.replaceChildren(...looks.map((item) => new Option(`${item.label}: ${item.summary}`, item.key)));
          if (selected && looks.some((item) => item.key === selected)) filmLook.value = selected;
        }
      } catch {
        filmEngines = [];
        engineError = true;
      } finally {
        engineRequest = null;
        display();
      }
    })();
    return engineRequest;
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
    const style = visualStyle.value;
    const film = FILM.has(style);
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
          image_style: style,
          ...(film ? {
            film_look: filmLook.value || "paper-diorama",
            film_quality: filmQuality.value || "preview",
          } : {}),
          ...(style === "comfy" ? {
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
  visualStyle.addEventListener("change", () => {
    display();
    if (FILM.has(visualStyle.value) && !filmEngines) void loadEngines();
  });
  filmLook.addEventListener("change", display);
  filmQuality.addEventListener("change", display);
  document.addEventListener("comfy-status", (event) => {
    comfyReachable = Boolean(event.detail?.reachable);
    display();
    if (comfyReachable && !filmEngines) void loadEngines();
  });
  $("comfyCheckpoint").addEventListener("change", display);
  $("comfySteps").addEventListener("input", display);
  void loadEngines();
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
