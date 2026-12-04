/* Faceless Studio AI — Studio-Frontend gegen die echte Studio-API.
   Alle angezeigten Zustände stammen aus SQLite/HTTP; es gibt keine
   simulierten Agentenfortschritte oder Demo-Clips. */

const state = {
  project: null,
  timeline: null,
  selectedClipId: null,
  agents: [],
  events: [],
  eventCursor: 0,
  renderPoll: null,
  fps: 30,
};

const $ = (id) => document.getElementById(id);

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
}

function toast(message, isError = false) {
  const box = $("toast");
  box.textContent = message;
  box.className = "toast" + (isError ? " error" : "");
  box.hidden = false;
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => { box.hidden = true; }, isError ? 6000 : 3200);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let payload = null;
  try { payload = await response.json(); } catch (_) { payload = null; }
  if (!response.ok) {
    const detail = (payload && (payload.detail || payload.error)) || `HTTP ${response.status}`;
    throw new Error(detail);
  }
  return payload;
}

function timecode(seconds) {
  const fps = state.fps || 30;
  const total = Math.max(0, seconds || 0);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = Math.floor(total % 60);
  const f = Math.floor((total % 1) * fps);
  return [h, m, s, f].map((n) => String(n).padStart(2, "0")).join(":");
}

function clock(iso) {
  const date = new Date(iso);
  return isNaN(date) ? "--:--:--" : date.toTimeString().slice(0, 8);
}

/* ---------------- Projekt ---------------- */

async function boot() {
  try {
    const status = await api("/api/studio/status");
    $("connectionStatus").textContent = "Online (Live)";
    $("connectionStatus").className = "connection-status connected";
    state.agents = status.agents || [];

    const { projects } = await api("/api/studio/projects");
    let project = projects[0];
    if (!project) {
      const created = await api("/api/studio/projects", {
        method: "POST",
        body: JSON.stringify({ title: "Mein erstes Projekt" }),
      });
      project = created.project;
    }
    await loadProject(project.id);
    await loadProductions();
    await loadProviders();
    setInterval(refreshEvents, 4000);
  } catch (error) {
    $("connectionStatus").textContent = "Offline";
    $("connectionStatus").className = "connection-status";
    toast(`Backend nicht erreichbar: ${error.message}`, true);
  }
}

async function loadProject(projectId) {
  const { project } = await api(`/api/studio/projects/${projectId}`);
  state.project = project;
  state.fps = project.fps || 30;
  $("projectTitleDisplay").textContent = project.title;
  $("projectTitleDisplay").title = `${project.id} · Revision ${project.revision}`;
  await Promise.all([loadTimeline(), loadEvents(), loadRevisions()]);
  const { render } = await api(`/api/studio/projects/${projectId}/renders/latest`);
  if (render && render.status === "done" && render.url) {
    setPreview(render.url, "Timeline-Preview");
  }
}

async function loadTimeline() {
  state.timeline = await api(`/api/studio/projects/${state.project.id}/timeline`);
  if (state.selectedClipId && !state.timeline.clips.some((c) => c.clip_id === state.selectedClipId)) {
    state.selectedClipId = null;
  }
  renderTimeline();
}

function renderTimeline() {
  const container = $("timelineTracksContainer");
  container.innerHTML = "";
  const timeline = state.timeline;
  if (!timeline) return;

  const totalFrames = Math.max(timeline.duration_frames, 300);
  for (const track of timeline.tracks) {
    const row = el("div", "timeline-track");
    row.dataset.trackId = track.track_id;
    row.dataset.type = track.track_type;
    const header = el("div", "track-header");
    header.append(el("span", "track-label", track.name));
    const content = el("div", "track-content");
    content.dataset.trackId = track.track_id;

    for (const clip of timeline.clips.filter((c) => c.track_id === track.track_id)) {
      const node = el("div", "timeline-clip" + (track.track_type === "audio" ? " audio" : ""));
      node.dataset.clipId = clip.clip_id;
      node.style.left = `${(clip.start_frame / totalFrames) * 100}%`;
      node.style.width = `${Math.max((clip.duration_frames / totalFrames) * 100, 3)}%`;
      node.title = `${clip.asset_id} · ${clip.start_frame}–${clip.start_frame + clip.duration_frames} Frames`;
      node.append(el("span", null, clip.asset_id));
      if (clip.clip_id === state.selectedClipId) node.classList.add("selected");
      node.addEventListener("click", () => selectClip(clip.clip_id));
      content.append(node);
    }

    row.append(header, content);
    container.append(row);
  }

  const status = $("timelineStatus");
  const problems = timeline.problems || [];
  status.textContent = problems.length
    ? `⚠ ${problems.length} Strukturproblem(e): ${problems.join(" · ")}`
    : `${timeline.clips.length} Clips · ${timeline.tracks.length} Spuren · Revision ${timeline.revision} · ${(timeline.duration_frames / state.fps).toFixed(1)} s`;
  status.style.color = problems.length ? "#f4a261" : "";

  if (state.selectedClipId) {
    const clip = timeline.clips.find((c) => c.clip_id === state.selectedClipId);
    if (clip) fillInspector(clip);
  } else {
    clearInspector();
  }
}

function clearInspector() {
  $("inspectorTitle").value = "";
  $("inspectorStart").value = 0;
  $("inspectorDuration").value = 0;
}

function selectClip(clipId) {
  state.selectedClipId = clipId;
  renderTimeline();
  const clip = state.timeline.clips.find((c) => c.clip_id === clipId);
  if (clip) fillInspector(clip);
}

function fillInspector(clip) {
  $("inspectorTitle").value = clip.asset_id;
  $("inspectorStart").value = clip.start_frame;
  $("inspectorDuration").value = clip.duration_frames;
}

/* ---------------- Events / Agenten ---------------- */

async function loadEvents() {
  const { events } = await api(`/api/studio/projects/${state.project.id}/events?since_id=0`);
  state.events = events;
  state.eventCursor = events.length ? events[events.length - 1].id : 0;
  renderFeed();
  renderAgents();
}

async function refreshEvents() {
  if (!state.project) return;
  try {
    const { events } = await api(`/api/studio/projects/${state.project.id}/events?since_id=${state.eventCursor}`);
    if (events.length) {
      state.events = state.events.concat(events);
      state.eventCursor = events[events.length - 1].id;
      renderFeed();
      renderAgents();
      loadRevisions();
    }
  } catch (_) { /* stiller Poll-Fehler */ }
}

function renderFeed() {
  const feed = $("activityFeed");
  feed.innerHTML = "";
  const items = state.events.slice(-40).reverse();
  if (!items.length) {
    feed.append(el("div", "agent-empty", "Noch keine Aktivität."));
    return;
  }
  for (const event of items) {
    const item = el("div", "feed-item");
    item.append(el("span", "feed-time", clock(event.ts)), el("span", "feed-text", event.message));
    item.title = `${event.agent} · ${event.kind}`;
    feed.append(item);
  }
}

function renderAgents() {
  const list = $("agentListContainer");
  list.innerHTML = "";
  const lastByAgent = {};
  for (const event of state.events) lastByAgent[event.agent] = event;
  let activeCount = 0;
  for (const agent of state.agents) {
    const last = lastByAgent[agent.id];
    const age = last ? Date.now() - new Date(last.ts).getTime() : Infinity;
    const active = age < 120000;
    if (active) activeCount += 1;
    const card = el("div", "agent-card" + (active ? " active" : ""));
    const info = el("div", "agent-info");
    const name = el("span", "agent-name", agent.name);
    const status = el("span", "agent-state " + (active ? "working" : "idle"), active ? "Zuletzt aktiv" : "Bereit");
    info.append(name, status);
    card.append(info);
    card.append(el("span", "agent-last", last ? `${clock(last.ts)} · ${last.message}` : agent.role));
    list.append(card);
  }
  $("agentCount").textContent = `${activeCount} aktiv`;
}

async function loadRevisions() {
  if (!state.project) return;
  const { revisions } = await api(`/api/studio/projects/${state.project.id}/revisions`);
  const list = $("revisionListContainer");
  list.innerHTML = "";
  if (!revisions.length) {
    list.append(el("div", "revision-empty", "Noch keine Revisionen."));
    return;
  }
  revisions.forEach((rev, index) => {
    const item = el("div", "revision-item");
    const meta = el("div", "revision-meta");
    meta.append(el("span", "rev-agent", rev.agent), el("span", "rev-version", `#${revisions.length - index}`));
    item.append(meta, el("span", "rev-desc", `${clock(rev.ts)} · ${rev.message}`));
    list.append(item);
  });
}

/* ---------------- Timeline-Aktionen ---------------- */

async function saveInspector() {
  if (!state.selectedClipId) { toast("Kein Clip ausgewählt.", true); return; }
  const body = {
    asset_id: $("inspectorTitle").value.trim(),
    start_frame: Number($("inspectorStart").value),
    duration_frames: Number($("inspectorDuration").value),
  };
  try {
    await api(`/api/studio/projects/${state.project.id}/clips/${state.selectedClipId}`, {
      method: "PATCH", body: JSON.stringify(body),
    });
    toast("Clip gespeichert.");
    await loadTimeline(); await loadEvents(); await loadRevisions();
  } catch (error) { toast(`Speichern fehlgeschlagen: ${error.message}`, true); }
}

async function addClip() {
  const videoTrack = state.timeline.tracks.find((t) => t.track_type === "video");
  if (!videoTrack) { toast("Keine Video-Spur vorhanden.", true); return; }
  const asset = prompt("Asset-Name (Beschriftung im Preview):", "shot_01");
  if (!asset) return;
  const duration = Number(prompt("Dauer in Frames (30 fps):", "120")) || 120;
  const start = state.timeline.duration_frames;
  try {
    await api(`/api/studio/projects/${state.project.id}/clips`, {
      method: "POST",
      body: JSON.stringify({ track_id: videoTrack.track_id, asset_id: asset, start_frame: start, duration_frames: duration }),
    });
    toast(`Clip „${asset}“ eingefügt.`);
    await loadTimeline(); await loadEvents(); await loadRevisions();
  } catch (error) { toast(`Einfügen fehlgeschlagen: ${error.message}`, true); }
}

async function addTrack() {
  const name = prompt("Spurname:", "V2 — Overlay");
  if (!name) return;
  const type = /^(a|audio|voice)/i.test(name) ? "audio" : "video";
  try {
    await api(`/api/studio/projects/${state.project.id}/tracks`, {
      method: "POST", body: JSON.stringify({ track_type: type, name }),
    });
    toast("Spur hinzugefügt.");
    await loadTimeline(); await loadEvents(); await loadRevisions();
  } catch (error) { toast(`Spur fehlgeschlagen: ${error.message}`, true); }
}

async function splitClip() {
  if (!state.selectedClipId) { toast("Kein Clip ausgewählt.", true); return; }
  const clip = state.timeline.clips.find((c) => c.clip_id === state.selectedClipId);
  const at = clip.start_frame + Math.floor(clip.duration_frames / 2);
  try {
    await api(`/api/studio/projects/${state.project.id}/clips/${clip.clip_id}/split`, {
      method: "POST", body: JSON.stringify({ at_frame: at }),
    });
    toast(`Clip bei Frame ${at} geteilt.`);
    await loadTimeline(); await loadEvents(); await loadRevisions();
  } catch (error) { toast(`Teilen fehlgeschlagen: ${error.message}`, true); }
}

async function addTransition() {
  if (!state.selectedClipId) { toast("Kein Clip ausgewählt.", true); return; }
  const clip = state.timeline.clips.find((c) => c.clip_id === state.selectedClipId);
  const next = state.timeline.clips
    .filter((c) => c.track_id === clip.track_id && c.start_frame >= clip.start_frame + clip.duration_frames)
    .sort((a, b) => a.start_frame - b.start_frame)[0];
  if (!next) { toast("Kein Folgeclip auf derselben Spur.", true); return; }
  try {
    await api(`/api/studio/projects/${state.project.id}/transitions`, {
      method: "POST",
      body: JSON.stringify({ from_clip: clip.clip_id, to_clip: next.clip_id, transition_type: "dissolve", duration_frames: 12 }),
    });
    toast("Übergang hinzugefügt.");
    await loadTimeline(); await loadEvents(); await loadRevisions();
  } catch (error) { toast(`Übergang fehlgeschlagen: ${error.message}`, true); }
}

async function deleteClip() {
  if (!state.selectedClipId) { toast("Kein Clip ausgewählt.", true); return; }
  if (!confirm("Ausgewählten Clip entfernen?")) return;
  try {
    await api(`/api/studio/projects/${state.project.id}/clips/${state.selectedClipId}`, { method: "DELETE" });
    state.selectedClipId = null;
    toast("Clip entfernt.");
    await loadTimeline(); await loadEvents(); await loadRevisions();
  } catch (error) { toast(`Löschen fehlgeschlagen: ${error.message}`, true); }
}

/* ---------------- Render / Produktionen ---------------- */

async function renderTimelineJob() {
  if (!state.timeline || !state.timeline.clips.length) {
    toast("Die Timeline ist leer. Füge zuerst einen Clip hinzu.", true);
    return;
  }
  const button = $("btnRunAutonomous");
  button.disabled = true;
  button.textContent = "Rendert …";
  try {
    const { render } = await api(`/api/studio/projects/${state.project.id}/render`, { method: "POST" });
    await pollRender(render.id);
  } catch (error) {
    toast(`Render fehlgeschlagen: ${error.message}`, true);
  } finally {
    button.disabled = false;
    button.textContent = "Timeline rendern";
  }
}

async function pollRender(renderId) {
  for (let attempt = 0; attempt < 240; attempt += 1) {
    const { render } = await api(`/api/studio/renders/${renderId}`);
    if (render.status === "done") {
      setPreview(render.url, "Timeline-Preview");
      toast(`Render fertig: ${render.meta.duration_s}s · ${render.meta.clips} Clips.`);
      await loadEvents();
      return;
    }
    if (render.status === "failed") {
      toast(`Render fehlgeschlagen: ${render.error || "unbekannt"}`, true);
      return;
    }
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  toast("Render dauert ungewöhnlich lange – Status im Feed prüfen.", true);
}

function setPreview(url, label) {
  const video = $("previewVideo");
  const placeholder = $("previewPlaceholder");
  video.src = url;
  video.hidden = false;
  placeholder.hidden = true;
  $("productionSelect").value = "";
  video.play().catch(() => {});
  toast(`${label} geladen.`);
}

async function loadProductions() {
  const { productions } = await api("/api/studio/productions");
  const select = $("productionSelect");
  select.innerHTML = "";
  select.append(new Option("Produktionen …", ""));
  let available = 0;
  for (const item of productions) {
    if (!item.available || !item.url) continue;
    const name = item.file || item.path.split(/[\\/]/).pop();
    select.append(new Option(`${name} · ${item.duration_s}s`, item.url));
    available += 1;
  }
  if (available === 0) {
    select.append(new Option("Keine Produktionsmedien im Paket", ""));
  }
  select.disabled = available === 0;
}

/* ---------------- Provider ---------------- */

async function loadProviders() {
  const panel = $("providerPresetList");
  try {
    const [{ providers }, runtime] = await Promise.all([
      api("/api/providers"),
      api("/api/runtime/config").catch(() => ({ enabled: false })),
    ]);
    panel.innerHTML = "";
    if (runtime.enabled) {
      const runtimeRow = el("div", "provider-item");
      runtimeRow.append(
        el("span", null, `Champion v${runtime.champion.version} · ${runtime.workflow.strategy}`),
      );
      runtimeRow.append(
        el("span", "badge connected", `max. ${runtime.workflow.max_attempts} Versuche`),
      );
      panel.append(runtimeRow);
    }
    if (!providers.length) {
      panel.append(el("div", "agent-empty", "Keine Provider verbunden."));
      return;
    }
    for (const provider of providers) {
      const row = el("div", "provider-item");
      row.append(el("span", null, provider.display_name || provider.provider_id));
      const ok = provider.has_credential;
      row.append(el("span", "badge" + (ok ? " connected" : ""), ok ? "Credential" : "Kein Key"));
      panel.append(row);
    }
  } catch (error) {
    panel.innerHTML = "";
    panel.append(el("div", "agent-empty", `Provider-Status nicht verfügbar: ${error.message}`));
  }
}

/* ---------------- Header-Aktionen ---------------- */

function bindUi() {
  const tabButtons = document.querySelectorAll(".tab-btn");
  tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.getAttribute("data-tab");
      tabButtons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      document.querySelectorAll(".tab-content").forEach((c) => c.classList.remove("active"));
      const map = { inspector: "tabInspector", revisions: "tabRevisions", providers: "tabProviders" };
      if (map[target]) $(map[target]).classList.add("active");
      if (target === "revisions") loadRevisions();
      if (target === "providers") loadProviders();
    });
  });

  $("btnSaveInspector").addEventListener("click", saveInspector);
  $("btnAddClip").addEventListener("click", addClip);
  $("btnAddTrack").addEventListener("click", addTrack);
  $("btnSplitClip").addEventListener("click", splitClip);
  $("btnTransition").addEventListener("click", addTransition);
  $("btnDeleteClip").addEventListener("click", deleteClip);
  $("btnRunAutonomous").addEventListener("click", renderTimelineJob);

  $("btnNewProject").addEventListener("click", async () => {
    const title = prompt("Projektname:", "Neues Projekt");
    if (!title) return;
    try {
      const { project } = await api("/api/studio/projects", {
        method: "POST", body: JSON.stringify({ title }),
      });
      state.selectedClipId = null;
      setPreviewEmpty();
      await loadProject(project.id);
      toast(`Projekt „${project.title}“ erstellt.`);
    } catch (error) { toast(`Projekt fehlgeschlagen: ${error.message}`, true); }
  });

  $("btnExportManifest").addEventListener("click", async () => {
    try {
      const manifest = await api(`/api/studio/projects/${state.project.id}/manifest`);
      const blob = new Blob([JSON.stringify(manifest, null, 2)], { type: "application/json" });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = `manifest_${state.project.id}.json`;
      link.click();
      URL.revokeObjectURL(link.href);
      toast("Projektmanifest heruntergeladen.");
    } catch (error) { toast(`Manifest fehlgeschlagen: ${error.message}`, true); }
  });

  $("productionSelect").addEventListener("change", (event) => {
    const url = event.target.value;
    if (url) {
      const label = event.target.options[event.target.selectedIndex].textContent;
      setPreview(url, label);
    } else {
      setPreviewEmpty();
    }
  });

  const video = $("previewVideo");
  $("btnPlay").addEventListener("click", () => {
    if (!video.src) { toast("Kein Render geladen.", true); return; }
    if (video.paused) video.play().catch(() => {}); else video.pause();
  });
  $("btnStop").addEventListener("click", () => { video.pause(); video.currentTime = 0; });
  $("btnRewind").addEventListener("click", () => { video.currentTime = 0; });
  $("btnToggleAudio").addEventListener("click", () => {
    video.muted = !video.muted;
    $("btnToggleAudio").textContent = video.muted ? "Audio an" : "Audio Mute";
  });
  $("btnFullscreen").addEventListener("click", () => {
    if (video.requestFullscreen) video.requestFullscreen().catch(() => {});
  });
  video.addEventListener("timeupdate", () => { $("timecodeDisplay").textContent = timecode(video.currentTime); });
  video.addEventListener("loadedmetadata", () => { $("timecodeDisplay").textContent = timecode(0); });
}

function setPreviewEmpty() {
  const video = $("previewVideo");
  video.pause();
  video.removeAttribute("src");
  video.load();
  video.hidden = true;
  $("previewPlaceholder").hidden = false;
  $("timecodeDisplay").textContent = "00:00:00:00";
}

document.addEventListener("DOMContentLoaded", () => {
  bindUi();
  boot();
});
