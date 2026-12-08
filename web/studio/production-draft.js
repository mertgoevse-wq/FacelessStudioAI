const ACTIVE = new Set(["queued", "running", "cancelling"]);
const ROLE_LABELS = {
  writer: "Script",
  researcher: "Audience & references",
  cinematographer: "Shot plan",
  sound: "Sound & music",
  qa: "Editorial review",
};
const PARALLEL_ROLES = Object.keys(ROLE_LABELS);
const SEQUENTIAL_ROLES = ["writer", "cinematographer", "qa"];
const TEMPLATES = {
  product: "A 20-second product launch for [product] aimed at [audience]. Show its material and one useful detail in close-up. End on a clean product shot. Describe the format, sound and any claims that can be verified.",
  explainer: "A 60-second animated explainer about [topic] for [audience]. Open with a question, show one process visually and end with what the viewer can do next. Use a consistent visual style.",
  short: "A 45-second documentary about [subject] for [audience]. Open with a concrete scene, build around one verified fact and close on an image that carries the idea.",
  train: "A cinematic view from inside a moving train. Rain trails across the window while distant lights drift past. Build depth through foreground droplets and soft background motion. Use a cool, restrained palette and a slow camera.",
  turntable: "A premium product film featuring [product] on a slowly rotating dark surface. Outline its shape with a narrow rim light, add subtle atmospheric depth, and hold the final frame. No logos or unsupported claims.",
};
const ROLE_STATUS = {
  ready: "Ready", waiting: "Queued", running: "Working", done: "Saved", stopped: "Stopped",
};
const STORYBOARD_STYLES = {
  cards: ["Place editable shot cards on an empty timeline.", "Building storyboard…", "shot cards"],
  illustrated: ["Generate a stylized still per shot on this device.", "Creating local illustrations…", "illustrated shots"],
  motion: ["Animate local illustrations as silent clips.", "Rendering local motion shots…", "animated shots"],
  comfy: ["Generate one ComfyUI image per shot, then animate locally.", "Generating ComfyUI shot images; the first image can take minutes…", "ComfyUI shots"],
  code: ["Render one code-based film clip per shot on the local GPU.", "Rendering code-film shots locally…", "code-film shots"],
  ltx: ["Generate one LTX-Video shot per shot through ComfyUI.", "Generating LTX-Video shots locally…", "LTX shots"],
  wan: ["Generate one Wan2.1 shot per shot through ComfyUI.", "Generating Wan2.1 shots locally…", "Wan shots"],
  "open-generative": ["Generate one Wan2GP shot per shot through the local MCP endpoint.", "Generating Wan2GP shots locally…", "Wan2GP shots"],
};
const FILM_STYLES = new Set(["code", "ltx", "wan", "open-generative"]);

export function createProductionDraft({ $, api, el, getTimeline, refreshTimeline }) {
  const form = $("productionDraftForm");
  const brief = $("productionBrief");
  const start = $("draftStart");
  const cancel = $("draftCancel");
  const parallel = $("draftParallel");
  const flow = $("draftFlow");
  const flowPrompt = $("draftFlowPrompt");
  const flowShotsPanel = $("flowShotsPanel");
  const flowShot = $("flowShot");
  const flowShotText = $("flowShotText");
  const openFlowShot = $("openFlowShot");
  const flowShotsNote = $("flowShotsNote");
  const template = $("draftTemplate");
  const crew = $("draftCrew");
  const storyboard = $("draftStoryboard");
  const storyboardStyle = $("draftStoryboardStyle");
  const storyboardPanel = $("draftStoryboardPanel");
  const storyboardNote = $("draftStoryboardNote");
  const storyboardFilm = $("draftStoryboardFilm");
  const storyboardLook = $("draftStoryboardLook");
  const storyboardQuality = $("draftStoryboardQuality");
  const storyboardQualityLabel = $("draftStoryboardQualityLabel");
  const results = $("draftResults");
  const status = $("draftStatus");
  const narrationPanel = $("draftNarrationPanel");
  const narrationText = $("draftNarrationText");
  const narratorVoice = $("draftVoice");
  const narratorRate = $("draftVoiceRate");
  const narrate = $("draftNarrate");
  const narrationNote = $("draftNarrationNote");
  let projectId = null;
  let draft = null;
  let comfyReachable = false;
  let filmEngines = null;
  let filmEngineError = false;
  let filmEngineRequest = null;
  let actionInFlight = false;
  let productionActive = false;
  let request = null;
  let timer = null;
  let crewKey = "";
  let narrationDraftId = null;
  let narrationStatus = "";
  let narrationStatusRevision = null;
  let neuralVoices = false;

  function narrationHintText() {
    if (narratorVoice.value.startsWith("piper:")) {
      return "A local neural voice reads this script sentence by sentence, then FFmpeg masters the take to broadcast level. No provider is called.";
    }
    if (narratorVoice.value.startsWith("sapi:")) {
      return "Windows SAPI reads this script locally and places the mastered WAV on the audio track.";
    }
    return neuralVoices
      ? "Automatic picks the best installed voice for the script language (neural when one is available), then FFmpeg masters the take to broadcast level. No provider is called."
      : "Windows SAPI reads this script locally and places it on the audio track.";
  }
  let flowShots = null;

  function endpoint(id) {
    return `/api/studio/projects/${encodeURIComponent(id)}/production-draft`;
  }

  function narrationTake() {
    const timeline = getTimeline();
    if (!draft?.id || !timeline) return null;
    const prefix = `Narration ${draft.id.slice(0, 8)}`;
    const clip = timeline.clips.find((item) =>
      item.asset?.kind === "audio" && (item.asset.name || "").startsWith(prefix));
    return clip?.asset?.asset_id || null;
  }

  function loadFilmEngines() {
    if (filmEngineRequest) return filmEngineRequest;
    filmEngineRequest = api("/api/studio/film/engines").then(({ engines, looks }) => {
      filmEngines = engines || [];
      const selected = storyboardLook.value;
      if (looks?.length) {
        storyboardLook.replaceChildren(...looks.map((item) =>
          new Option(`${item.label}: ${item.summary}`, item.key)));
        if (looks.some((item) => item.key === selected)) storyboardLook.value = selected;
      }
      filmEngineError = false;
    }).catch(() => {
      filmEngines = [];
      filmEngineError = true;
    }).finally(() => {
      filmEngineRequest = null;
      controls();
    });
    return filmEngineRequest;
  }

  function controls() {
    const active = ACTIVE.has(draft?.status);
    start.disabled = !projectId || active || actionInFlight || productionActive;
    brief.disabled = !projectId || active;
    template.disabled = brief.disabled;
    parallel.disabled = !projectId || active || actionInFlight;
    cancel.hidden = !active;
    cancel.disabled = actionInFlight || draft?.status === "cancelling";
    if (flow) flow.disabled = !projectId || actionInFlight;
    flowShotsPanel.hidden = draft?.status !== "done";
    const timeline = getTimeline();
    storyboardPanel.hidden = draft?.status !== "done";
    const comfyStyle = storyboardStyle.value === "comfy";
    const filmStyle = FILM_STYLES.has(storyboardStyle.value);
    const filmEngine = filmStyle
      ? (filmEngines || []).find((item) => item.id === storyboardStyle.value)
      : null;
    const filmBlocked = filmStyle && (filmEngineError || !filmEngines || !filmEngine?.available);
    const comfyCheckpoint = $("comfyCheckpoint")?.value || "";
    storyboard.disabled = actionInFlight || productionActive || timeline?.project_id !== projectId
      || Boolean(timeline?.clips.length) || filmBlocked
      || (comfyStyle && (!comfyCheckpoint || !comfyReachable));
    storyboardStyle.disabled = actionInFlight || productionActive
      || timeline?.project_id !== projectId || Boolean(timeline?.clips.length);
    storyboardFilm.hidden = !filmStyle;
    storyboardLook.disabled = storyboardStyle.disabled;
    storyboardQuality.disabled = storyboardStyle.disabled;
    storyboardQualityLabel.hidden = storyboardQuality.hidden = storyboardStyle.value !== "code";
    storyboardNote.textContent = timeline?.clips.length
      ? "Render the sequence or clear the timeline to build a new storyboard."
      : comfyStyle && !comfyReachable
        ? "ComfyUI is offline. Start its local server before building shot images."
        : comfyStyle && !comfyCheckpoint
          ? "Select a ComfyUI checkpoint above before generating shot images."
          : comfyStyle
            ? `One local image per shot with ${comfyCheckpoint} at ${Number($("comfySteps")?.value) || 20} steps, then a local camera move.`
            : filmStyle && filmEngineError
              ? "Local film engine status is unavailable. Reload the page or restart the Studio."
              : filmStyle && !filmEngines
                ? "Checking the local film engines…"
                : filmStyle && !filmEngine?.available
                  ? (filmEngine?.reason || "This local film engine is not ready.")
                  : STORYBOARD_STYLES[storyboardStyle.value][0];
    narrationPanel.hidden = draft?.status !== "done";
    narrationText.disabled = actionInFlight;
    narrate.disabled = !projectId || actionInFlight || productionActive || draft?.status !== "done"
      || timeline?.project_id !== projectId || !narrationText.value.trim();
    const placedAsset = narrationTake();
    const placed = Boolean(placedAsset);
    const earlier = Boolean(
      placed && draft?.narration?.asset_id && placedAsset !== draft.narration.asset_id,
    );
    narrate.textContent = placed ? "Replace local narration" : "Generate local narration";
    if (narrationStatus && timeline?.revision === narrationStatusRevision) {
      narrationNote.textContent = narrationStatus;
    } else {
      narrationStatus = "";
      narrationStatusRevision = null;
      narrationNote.textContent = earlier
        ? "An earlier take is on the timeline. Generate again to replace it with this script."
        : placed
          ? "Narration is on the audio track. Generate again to replace every earlier take in one step."
          : draft?.narration?.asset_id
            ? "Narration is not on the timeline. Generate it again to place a fresh take."
            : narrationHintText();
    }
  }

  function renderCrew() {
    const roles = draft?.crew ?? (parallel.checked ? PARALLEL_ROLES : SEQUENTIAL_ROLES)
      .map((role) => ({ role, status: "ready" }));
    const key = JSON.stringify([draft?.id, roles]);
    if (key === crewKey) return;
    crewKey = key;
    crew.replaceChildren(...roles.map(({ role, status: phase }) => {
      const item = el("li", "crew-card");
      item.dataset.phase = phase;
      item.append(el("span", "crew-indicator"), el("span", "crew-name", ROLE_LABELS[role]));
      if (phase === "done") {
        const view = el("button", "crew-result", "Open result");
        view.type = "button";
        view.setAttribute("aria-label", `Open ${ROLE_LABELS[role]} result`);
        view.addEventListener("click", () => {
          const detail = results.querySelector(`[data-role="${role}"]`);
          if (!detail) return;
          detail.open = true;
          detail.querySelector("summary").focus();
        });
        item.append(view);
      } else {
        item.append(el("span", "crew-state", ROLE_STATUS[phase]));
      }
      return item;
    }));
  }

  function render(next) {
    const previous = draft;
    draft = next;
    if (previous?.id !== draft?.id) {
      flowShots = null;
      flowShot.hidden = flowShotText.hidden = openFlowShot.hidden = true;
      flowShotsNote.textContent = "Generate in your Flow account, then download and import the result here.";
    }
    const messages = {
      queued: "Draft is queued.",
      running: (draft?.crew ?? []).some((item) => item.status === "running")
        ? (draft?.crew ?? []).filter((item) => item.status === "running")
          .map((item) => ROLE_LABELS[item.role]).join(" and ") + " working"
        : "Saving crew results…",
      cancelling: "Stop requested. The current provider request may finish.",
      cancelled: "Draft stopped.",
      done: `${draft?.results.length ?? 0} crew results ready`,
      failed: draft?.error || "The studio could not complete this draft.",
    };
    const message = draft ? messages[draft.status] : "Ready for your brief";
    if (status.textContent !== message) status.textContent = message;
    if (!previous || previous.id !== draft?.id || previous.results.length !== draft?.results.length) {
      const open = new Set(Array.from(results.querySelectorAll("details[open]"), (node) => node.dataset.role));
      results.replaceChildren(...(draft?.results ?? []).map((item) => {
        const detail = el("details", "draft-result");
        detail.dataset.role = item.role;
        detail.open = previous?.id === draft.id && open.has(item.role);
        const model = item.resolved_model || item.model_id;
        detail.append(
          el("summary", null, ROLE_LABELS[item.role]),
          el("p", "mono dim", `${item.provider_id} · ${model}`),
          el("p", null, item.text),
        );
        return detail;
      }));
    }
    if ((draft?.id ?? null) !== narrationDraftId) {
      narrationDraftId = draft?.id ?? null;
      narrationText.value = draft?.narration?.text || "";
      narrationNote.textContent = narrationHintText();
    }
    renderCrew();
    controls();
    clearTimeout(timer);
    if (ACTIVE.has(draft?.status)) timer = setTimeout(load, 1500);
  }

  async function load() {
    if (!projectId || request || actionInFlight) return;
    const controller = new AbortController();
    request = controller;
    try {
      const response = await api(endpoint(projectId), { signal: controller.signal });
      if (controller.signal.aborted) return;
      if (!draft && !brief.value) brief.value = response.draft?.brief || "";
      render(response.draft);
    } catch (error) {
      if (controller.signal.aborted) return;
      status.textContent = `Draft unavailable · ${error.message}`;
      if (ACTIVE.has(draft?.status)) timer = setTimeout(load, 2500);
    } finally {
      if (request === controller) request = null;
    }
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      const area = document.createElement("textarea");
      area.value = text;
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.append(area);
      area.select();
      const copied = document.execCommand("copy");
      area.remove();
      return copied;
    }
  }

  async function handoffToFlow() {
    if (!projectId || actionInFlight) return;
    const id = projectId;
    const text = brief.value.trim();
    if (text.length < 5) {
      status.textContent = "Enter a production brief before preparing a Flow handoff.";
      return;
    }
    actionInFlight = true;
    controls();
    flowPrompt.hidden = true;
    const tab = window.open("about:blank", "_blank");
    try {
      const response = await api("/api/studio/google-flow/handoff", {
        method: "POST",
        body: JSON.stringify({ brief: text }),
      });
      const copied = await copyText(response.prompt);
      if (id === projectId && (!copied || !tab)) {
        flowPrompt.querySelector("textarea").value = response.prompt;
        flowPrompt.hidden = false;
      }
      if (tab) {
        tab.opener = null;
        tab.location.href = response.url;
        status.textContent = copied
          ? "Flow prompt copied. Sign in to Flow and run it manually."
          : "Flow opened. Copy the prepared prompt from the studio manually.";
      } else {
        status.textContent = "Flow was blocked by the browser. Allow pop-ups or open Flow manually.";
      }
    } catch (error) {
      if (tab) tab.close();
      status.textContent = `Flow handoff unavailable · ${error.message}`;
    } finally {
      actionInFlight = false;
      controls();
      if (id !== projectId || ACTIVE.has(draft?.status)) void load();
    }
  }

  function showFlowShot() {
    const item = flowShots?.shots[Number(flowShot.value)];
    flowShotText.value = item?.prompt || "";
    flowShotText.hidden = openFlowShot.hidden = !item;
  }

  $("loadFlowShots").addEventListener("click", async (event) => {
    if (!draft || draft.status !== "done") return;
    const id = projectId;
    const draftId = draft.id;
    const button = event.currentTarget;
    button.disabled = true;
    try {
      const prepared = await api(`${endpoint(id)}/${encodeURIComponent(draftId)}/flow-shots`);
      if (projectId !== id || draft?.id !== draftId) return;
      flowShots = prepared;
      flowShot.replaceChildren(...prepared.shots.map((item, index) =>
        new Option(`Shot ${item.number} · ${item.target_seconds} s`, String(index)),
      ));
      flowShot.hidden = !prepared.shots.length;
      showFlowShot();
      flowShotsNote.textContent = prepared.shots.length
        ? `${prepared.shots.length} prompts · ${prepared.format}. Select the actual model and duration in Flow.`
        : "The crew did not save a usable shot plan.";
    } catch (error) {
      if (projectId === id && draft?.id === draftId) flowShotsNote.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });
  flowShot.addEventListener("change", showFlowShot);
  openFlowShot.addEventListener("click", async () => {
    if (!flowShots || !flowShotText.value) return;
    const url = flowShots.url;
    const win = window.open("about:blank", "_blank");
    const copied = await copyText(flowShotText.value);
    if (win) {
      win.opener = null;
      win.location.href = url;
    }
    flowShotsNote.textContent = copied ? "Shot prompt copied." : "Select and copy the prompt above.";
    if (!win) flowShotsNote.textContent += " Open flow.google.com in your signed-in browser.";
  });
  $("importFlowShot").addEventListener("click", () => $("fileInput").click());

  async function action(path, payload) {
    if (!projectId || actionInFlight) return;
    const id = projectId;
    request?.abort();
    request = null;
    actionInFlight = true;
    controls();
    try {
      const response = await api(endpoint(id) + path, { method: "POST", body: JSON.stringify(payload) });
      if (id === projectId) render(response.draft);
    } catch (error) {
      if (id === projectId) status.textContent = error.message;
    } finally {
      actionInFlight = false;
      controls();
      if (id !== projectId) void load();
      else if (ACTIVE.has(draft?.status)) {
        clearTimeout(timer);
        timer = setTimeout(load, 1500);
      }
    }
  }

  async function generateNarration() {
    if (!draft || narrate.disabled) return;
    const id = projectId;
    const text = narrationText.value.trim();
    const timeline = getTimeline();
    if (!timeline || timeline.project_id !== id) return;
    actionInFlight = true;
    controls();
    narrationNote.textContent = "Synthesizing with the local voice and importing the audio…";
    try {
      const created = await api(`${endpoint(id)}/${encodeURIComponent(draft.id)}/narration`, {
        method: "POST",
        body: JSON.stringify({
          text, revision: timeline.revision, voice: narratorVoice.value || null, rate: Number(narratorRate.value),
        }),
      });
      if (id !== projectId) return;
      await refreshTimeline(id);
      const current = getTimeline();
      const seconds = (created.duration_frames / (current?.fps || timeline.fps || 30)).toFixed(2);
      const trimmed = created.trimmed_frames ? ` ${created.trimmed_frames} frames trimmed.` : "";
      const voiceName = created.engine === "piper"
        ? "neural voice"
        : created.engine === "sapi" ? "SAPI" : "local voice";
      narrationStatus = created.fit
        ? `Narration placed 0–${seconds}s (${voiceName}). Shots retimed from ${created.fit.from_frames} to ${created.fit.to_frames} frames to match it.`
        : created.fit_skipped
          ? `Narration placed 0–${seconds}s; the picture keeps its cuts: ${created.fit_skipped}${trimmed}`
          : created.trimmed_frames
            ? `Narration placed 0–${seconds}s and trimmed to the picture length (${created.trimmed_frames} frames removed).`
            : `Narration placed on the audio track 0–${seconds}s (${voiceName}). Undo removes it in one step.`;
      narrationStatusRevision = current?.revision ?? null;
      narrationNote.textContent = narrationStatus;
      render(created.draft);
    } catch (error) {
      if (id === projectId) {
        narrationStatus = `Narration unavailable · ${error.message}`;
        narrationStatusRevision = getTimeline()?.revision ?? null;
        narrationNote.textContent = narrationStatus;
      }
    } finally {
      actionInFlight = false;
      controls();
      if (id !== projectId) void load();
    }
  }

  async function placeStoryboard() {
    if (storyboard.disabled || !draft) return;
    const id = projectId;
    const revision = getTimeline().revision;
    const style = storyboardStyle.value;
    const [, pending, label] = STORYBOARD_STYLES[style];
    actionInFlight = true;
    controls();
    status.textContent = pending;
    try {
      const placed = await api(`${endpoint(id)}/${encodeURIComponent(draft.id)}/storyboard`, {
        method: "POST",
        body: JSON.stringify({
          revision,
          style,
          ...(style === "comfy" ? {
            comfy_checkpoint: $("comfyCheckpoint").value,
            comfy_steps: Number($("comfySteps").value) || 20,
            comfy_animate: true,
          } : {}),
          ...(FILM_STYLES.has(style) ? {
            film_look: storyboardLook.value || "paper-diorama",
            film_quality: storyboardQuality.value || "preview",
          } : {}),
        }),
      });
      if (id !== projectId) return;
      await refreshTimeline(id);
      const warning = placed.warnings?.length ? ` ${placed.warnings[0]}` : "";
      const provenance = placed.provenance
        ? ` ${placed.provenance.engine}${placed.provenance.look ? ` / ${placed.provenance.look}` : ""}${placed.provenance.quality ? ` / ${placed.provenance.quality}` : ""} / seed ${placed.provenance.seed}.`
        : "";
      if (id === projectId) status.textContent = `${placed.shots} ${label} placed.${warning}${provenance} Ready to render.`;
    } catch (error) {
      if (id === projectId) status.textContent = error.message;
    } finally {
      actionInFlight = false;
      controls();
      if (id !== projectId) void load();
    }
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    void action("", { brief: brief.value.trim(), parallel: parallel?.checked !== false });
  });
  cancel.addEventListener("click", () => {
    if (draft) void action(`/${encodeURIComponent(draft.id)}/cancel`, {});
  });
  flow?.addEventListener("click", () => void handoffToFlow());
  narrate.addEventListener("click", () => void generateNarration());
  narrationText.addEventListener("input", controls);
  narratorVoice.addEventListener("change", controls);
  storyboard.addEventListener("click", () => void placeStoryboard());
  storyboardStyle.addEventListener("change", controls);
  storyboardLook.addEventListener("change", controls);
  storyboardQuality.addEventListener("change", controls);
  parallel.addEventListener("change", renderCrew);
  document.addEventListener("comfy-status", (event) => {
    comfyReachable = Boolean(event.detail?.reachable);
    controls();
  });
  $("comfyCheckpoint").addEventListener("change", controls);
  $("comfySteps").addEventListener("input", controls);
  template.addEventListener("change", () => {
    const text = TEMPLATES[template.value];
    if (!text) return;
    const preview = { train: "cinema.gif", turntable: "product.gif" }[template.value];
    $("templatePreview").hidden = !preview;
    if (preview) $("templatePreviewImage").src = `previews/${preview}`;
    const insertion = text + (brief.value ? "\n\n" : "");
    if (insertion.length + brief.value.length <= brief.maxLength) {
      brief.setRangeText(insertion, 0, 0, "select");
    } else {
      status.textContent = "The template and brief exceed 4,000 characters.";
    }
    template.value = "";
    brief.focus();
  });
  $("tab-btn-draft").addEventListener("click", load);
  void loadFilmEngines();
  void api("/api/studio/narration/voices").then(({ voices, neural }) => {
    narratorVoice.replaceChildren(new Option("Automatic (best local voice)", ""));
    narratorVoice.append(...voices.map((voice) => new Option(voice.name, voice.id)));
    neuralVoices = Boolean(neural);
    if (!draft?.narration?.asset_id) narrationNote.textContent = narrationHintText();
  }).catch(() => {
    narrationNote.textContent = "Installed voices could not be loaded.";
  });

  return {
    updateSequence: controls,
    setProductionActive(active) {
      if (productionActive === active) return;
      productionActive = active;
      controls();
    },
    refresh: load,
    setProject(next) {
      if (projectId === next) return;
      projectId = next;
      request?.abort();
      request = null;
      brief.value = "";
      flowPrompt.hidden = true;
      narrationDraftId = null;
      narrationText.value = "";
      narrationStatus = "";
      narrationStatusRevision = null;
      render(null);
      void load();
    },
  };
}
