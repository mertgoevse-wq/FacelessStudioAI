const terminal = new Set(["done", "failed", "cancelled"]);
const FILM = new Set(["auto", "code", "ltx", "wan", "open-generative"]);
const CREW_LABELS = {
  writer: "Writer", researcher: "Researcher", cinematographer: "Cinematographer",
  sound: "Sound", qa: "Review",
};
const ENGINE_LABELS = {
  auto: "Auto local film", code: "Code film", ltx: "LTX-Video", wan: "Wan2.1",
  "open-generative": "Open Generative AI (Wan2GP)",
  comfy: "ComfyUI images", motion: "Illustrated motion", cards: "Shot cards",
  tech: "Faceless tech short", github: "GitHub with Sascha",
};
const QUALITY_NOTE = {
  code: "Preview renders 480 px frames on the local GPU; Standard and Final take longer.",
  ltx: "The selected LTX-Video checkpoint runs on the local ComfyUI server.",
  wan: "The selected Wan2.1 model runs on the local ComfyUI server.",
  "open-generative": "One shot per local Wan2GP MCP job; the model stays on the GPU machine.",
};
function stages(visualStyle) {
  if (visualStyle === "github") return [
    ["research", "GitHub source"], ["crew", "Parallel crew"], ["motion", "Graphics"],
    ["narration", "Sascha voice"], ["render", "Timeline"], ["presenter", "Sascha shot"],
    ["captions", "Local subtitles"],
  ];
  const motion = visualStyle === "auto" ? "Auto local film"
    : visualStyle === "open-generative" ? "Wan2GP shots"
    : FILM.has(visualStyle)
    ? visualStyle === "code" ? "Code film" : `${visualStyle.toUpperCase()} shots`
    : visualStyle === "tech" ? "Animated explainer" : visualStyle === "comfy" ? "ComfyUI images"
      : visualStyle === "cards" ? "Shot cards" : "Illustrated motion";
  return [["crew", "Parallel crew"], ["motion", motion], ["narration", "Local voice"],
    ["render", "MP4 export"], ["captions", "Local subtitles"]];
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
  const dictate = $("dictateBrief");
  const dictationState = $("dictationState");
  let recorder = null;
  let chunks = [];
  const progress = $("productionProgress");
  const list = $("productionStages");
  const status = $("productionStatus");
  const provenance = $("productionProvenance");
  const repository = $("productionRepository");
  const qcList = $("productionQc");
  const download = $("productionDownload");
  const crew = $("productionCrew");
  const preview = $("productionPreview");
  const captionTrack = $("productionCaptionTrack");
  const captionDownload = $("productionCaptions");
  const captionNote = $("productionCaptionNote");
  let crewSignature = "";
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
      const candidate = ["open-generative", "ltx", "wan", "code"]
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

  function renderCrew(roles) {
    const signature = JSON.stringify(roles);
    if (signature === crewSignature) return;
    crewSignature = signature;
    crew.hidden = !roles.length;
    const expanded = new Set([...crew.querySelectorAll("details[open]")].map((item) => item.dataset.role));
    crew.replaceChildren(...roles.map((role) => {
      const item = el("li");
      item.dataset.state = role.status;
      const label = `${CREW_LABELS[role.role]} · ${role.status}`;
      if (!role.text) {
        item.textContent = label;
        return item;
      }
      const detail = el("details");
      detail.dataset.role = role.role;
      detail.open = expanded.has(role.role);
      detail.append(el("summary", null, label));
      const source = [role.provider, role.model, role.cost_status].filter(Boolean).join(" · ");
      if (source) detail.append(el("p", "crew-note", source));
      detail.append(el("p", "crew-note", role.text));
      item.append(detail);
      return item;
    }));
  }

  function renderPreview(ready) {
    const videoUrl = ready ? run.video_url : null;
    const captionsUrl = ready ? run.captions_url : null;
    const trackUrl = ready && !run.captions_burned ? captionsUrl : null;
    preview.hidden = !videoUrl;
    captionTrack.toggleAttribute("default", Boolean(trackUrl));
    if (captionTrack.getAttribute("src") !== trackUrl) {
      if (trackUrl) captionTrack.src = trackUrl;
      else captionTrack.removeAttribute("src");
    }
    if (preview.getAttribute("src") !== videoUrl) {
      if (videoUrl) preview.src = videoUrl;
      else {
        preview.removeAttribute("src");
        preview.load();
      }
    }
    captionDownload.hidden = !captionsUrl;
    if (captionsUrl) captionDownload.href = captionsUrl;
    captionNote.hidden = !ready || !run.narration;
    captionNote.textContent = ready && run.captions_burned ? "Word-highlighted subtitles are in the MP4."
      : captionsUrl ? "Subtitles transcribed locally from the final audio."
        : "Subtitles unavailable for this render.";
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
    const needsVertical = ["tech", "github"].includes(style) && (!timeline || timeline.height <= timeline.width);
    const needsVoice = style === "github" && !voice.checked;
    const blocked = (needsCheckpoint && (!checkpoint || !comfyReachable))
      || (film && style !== "auto" && (!engine || !engine.available)) || needsVertical || needsVoice;
    start.disabled = active || !timeline || timeline.project_id !== projectId
      || Boolean(timeline.clips.length) || brief.value.trim().length < 5
      || (usePlan.checked && !planModel.value) || blocked;
    voice.disabled = active;
    scriptMode.disabled = active || style === "github";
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
        : style === "github"
          ? needsVertical ? "Create a vertical sequence for this format."
            : needsVoice ? "Enable narration to use Sascha."
              : "Use today’s GitHub Trending list or include a public GitHub repository link."
        : style === "tech"
          ? needsVertical ? "Create a vertical sequence for this format."
            : "Creates animated diagrams and embeds word-highlighted subtitles with local narration."
        : style === "cards"
          ? "Editable shot cards are placed without image generation."
          : "Illustrated motion is generated locally without a model.";
    onActive(active);
    progress.hidden = !run;
    const activeStages = stages(run?.film_engine || style).filter(([id]) =>
      !["narration", "captions"].includes(id) || run?.narration !== false);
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
    repository.hidden = !run?.repository;
    if (run?.repository) repository.href = run.repository;
    renderCrew(run?.crew || []);
    download.hidden = !run?.video_url || run.phase !== "done";
    if (!download.hidden) download.href = run.video_url;
    renderPreview(!download.hidden);
  }

  function path(id) {
    return `/api/studio/projects/${encodeURIComponent(id)}/production-run`;
  }

  async function loadDictation() {
    try {
      const { engine } = await api("/api/studio/dictation/status");
      const supported = Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
      dictate.disabled = !engine.available || !supported;
      dictationState.textContent = engine.available
        ? supported ? "Speak or type — local Whisper fills the brief."
          : "Your browser cannot record audio; type the brief instead."
        : engine.reason;
      dictate.title = engine.available ? "Record a brief with local Whisper" : engine.reason;
    } catch {
      dictate.disabled = true;
      dictationState.textContent = "Dictation status unavailable.";
    }
  }

  async function toggleDictation() {
    if (recorder?.state === "recording") {
      recorder.stop();
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      recorder = new MediaRecorder(stream);
      chunks = [];
      recorder.addEventListener("dataavailable", (event) => {
        if (event.data.size) chunks.push(event.data);
      });
      recorder.addEventListener("stop", async () => {
        stream.getTracks().forEach((track) => track.stop());
        dictate.disabled = true;
        dictate.textContent = "Dictate brief";
        dictationState.textContent = "Transcribing locally…";
        try {
          const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
          const form = new FormData();
          form.append("file", blob, "brief.webm");
          const response = await fetch("/api/studio/dictation/transcribe-upload", {
            method: "POST", body: form,
          });
          const payload = await response.json().catch(() => ({}));
          if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`);
          const text = payload.dictation?.text?.trim();
          if (text) brief.value = brief.value.trim() ? `${brief.value.trim()} ${text}` : text;
          dictationState.textContent = text ? "Brief transcribed locally." : "No speech recognized.";
          brief.dispatchEvent(new Event("input"));
        } catch (error) {
          dictationState.textContent = error.message;
        } finally {
          dictate.disabled = false;
        }
      });
      recorder.start();
      dictate.textContent = "Stop dictation";
      dictationState.textContent = "Recording — press Stop when you are done.";
    } catch (error) {
      dictationState.textContent = `Microphone unavailable: ${error.message}`;
    }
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
          input_mode: scriptMode.checked && style !== "github" ? "script" : "brief",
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
  voice.addEventListener("change", display);
  dictate.addEventListener("click", toggleDictation);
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
  void loadDictation();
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
