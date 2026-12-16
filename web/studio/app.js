/* Faceless Studio AI — Signal workspace.
   Every value shown here comes from SQLite, ffprobe or the render receipt.
   No simulated progress, no placeholder clips, no invented measurements. */

import { createWorkspaces } from "./workspaces.js?v=8";
import { createProductionDraft } from "./production-draft.js?v=18";
import { createProductionRun } from "./production-run.js?v=13";
import { setupComfy } from "./comfy.js?v=4";
import { setupFlowBrowser } from "./flow-browser.js?v=3";
import { setupHiggsfield } from "./higgsfield.js?v=1";

const state = {
  project: null,
  timeline: null,
  assets: [],
  selectedAssetId: null,
  selectedClipId: null,
  latestRender: null,
  revisions: [],
  status: null,
  playhead: 0,
  pxPerFrame: 2,
  basePxPerFrame: 2,
  zoom: 1,
  rendering: false,
  historyBusy: false,
  pendingDissolve: null,
  suppressClick: false,
  waveforms: new Map(),
  waveformLoading: new Set(),
};

const $ = (id) => document.getElementById(id);
const GUTTER = 132;
const workspaces = createWorkspaces({
  $, el, state, isRenderStale, fitProgramFrame, syncSequence: afterEdit, onProjectEvent, toast,
});
const productionDraft = createProductionDraft({
  $, api, el, getTimeline: () => state.timeline, refreshTimeline: reloadStoryboard,
});
const productionRun = createProductionRun({
  $, api, el, getTimeline: () => state.timeline, onReady: reloadStoryboard,
  onActive: productionDraft.setProductionActive,
});
setupComfy({ $, api, onImported: loadAssets, getProject: () => state.project });
setupFlowBrowser({ $, api, onImported: loadAssets });
setupHiggsfield({
  $, api, getBrief: () => $("productionBrief")?.value || "", onImported: loadAssets,
});

async function reloadStoryboard(projectId) {
  await loadAssets();
  if (state.project.id !== projectId) return;
  await afterEdit();
  if (state.project.id === projectId) {
    fitZoom();
    renderTimeline();
  }
}

function onProjectEvent(event) {
  if (event.project_id !== state.project?.id) return;
  if (event.kind === "production_stage") {
    void productionRun.refresh();
  } else if (event.kind.startsWith("draft_") || event.kind === "narration_ready") {
    void productionDraft.refresh();
  } else if (event.kind === "revision" && ["cinematographer", "agent", "narrator"].includes(event.agent)) {
    void reloadStoryboard(event.project_id).catch((error) => toast(error.message, true));
  } else if (event.kind === "render" && !state.rendering) {
    void loadLatestRender().catch((error) => toast(error.message, true));
  } else if (event.kind === "comfy_image") {
    void loadAssets().catch((error) => toast(error.message, true));
  } else if (event.kind === "comfy_failed") {
    toast(event.message, true);
  }
}

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
}

function icon(name, cls = "i") {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("class", cls);
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", `#i-${name}`);
  svg.append(use);
  return svg;
}

function errorDetail(detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => {
      if (!item || typeof item !== "object") return String(item);
      const field = Array.isArray(item.loc) ? item.loc.filter((part) => part !== "body").join(".") : "";
      return `${field ? `${field}: ` : ""}${item.msg || JSON.stringify(item)}`;
    }).join(" · ");
  }
  if (detail && typeof detail === "object") return detail.message || JSON.stringify(detail);
  return "";
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let payload = null;
  try { payload = await response.json(); } catch (_) { payload = null; }
  if (!response.ok) {
    const detail = errorDetail(payload && (payload.detail || payload.error)) || `HTTP ${response.status}`;
    throw new Error(detail);
  }
  return payload;
}

function toast(message, isError = false) {
  const box = $("toast");
  box.textContent = message;
  box.className = "toast" + (isError ? " error" : "");
  box.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { box.hidden = true; }, isError ? 7000 : 3600);
}

function timecode(frames) {
  const fps = (state.timeline && state.timeline.fps) || (state.project && state.project.fps) || 30;
  const total = Math.max(0, Math.round(frames || 0));
  const h = Math.floor(total / (fps * 3600));
  const m = Math.floor((total % (fps * 3600)) / (fps * 60));
  const s = Math.floor((total % (fps * 60)) / fps);
  const f = total % fps;
  return [h, m, s, f].map((n) => String(n).padStart(2, "0")).join(":");
}

function plural(count, singular, pluralForm = `${singular}s`) {
  return `${count} ${count === 1 ? singular : pluralForm}`;
}

function secondsLabel(value) {
  const seconds = Number(value);
  if (!Number.isFinite(seconds)) return "—";
  if (seconds < 60) return `${seconds.toFixed(seconds < 10 ? 2 : 1)} s`;
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

function clipById(id) {
  return (state.timeline && state.timeline.clips.find((clip) => clip.clip_id === id)) || null;
}

function assetById(id) {
  return state.assets.find((asset) => asset.asset_id === id) || null;
}

function assetFrames(asset) {
  const fps = state.timeline ? state.timeline.fps : 30;
  if (!asset || asset.kind === "image") return null;
  return Math.max(1, Math.floor(asset.duration_s * fps));
}

function trackById(id) {
  return state.timeline && state.timeline.tracks.find((track) => track.track_id === id);
}

function ensureWaveform(asset) {
  const canDecode = asset && (asset.kind === "audio" || (asset.kind === "video" && asset.has_audio));
  if (!canDecode || !asset.url) return;
  if (state.waveforms.has(asset.asset_id) || state.waveformLoading.has(asset.asset_id)) return;
  const AudioContextClass = window.AudioContext || window.webkitAudioContext;
  if (!AudioContextClass) {
    state.waveforms.set(asset.asset_id, null);
    return;
  }
  state.waveformLoading.add(asset.asset_id);
  (async () => {
    let context = null;
    try {
      const response = await fetch(asset.url);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const bytes = await response.arrayBuffer();
      context = new AudioContextClass();
      const buffer = await context.decodeAudioData(bytes);
      const channel = buffer.getChannelData(0);
      const buckets = 96;
      const step = Math.max(1, Math.floor(channel.length / buckets));
      const peaks = [];
      for (let bucket = 0; bucket < buckets; bucket += 1) {
        let peak = 0;
        const start = bucket * step;
        const end = Math.min(channel.length, start + step);
        for (let index = start; index < end; index += 1) {
          const value = Math.abs(channel[index]);
          if (value > peak) peak = value;
        }
        peaks.push(peak);
      }
      const maximum = Math.max(...peaks, 0.0001);
      state.waveforms.set(asset.asset_id, peaks.map((value) => value / maximum));
    } catch (_) {
      state.waveforms.set(asset.asset_id, null);
    } finally {
      if (context) context.close().catch(() => {});
      state.waveformLoading.delete(asset.asset_id);
      if (state.timeline) renderTimeline();
    }
  })();
}

function waveformWindow(peaks, asset, sourceInFrame, durationFrames, fps) {
  if (!peaks || !peaks.length || !asset || asset.kind === "image") return peaks || [];
  const totalFrames = Math.max(1, Math.floor((asset.duration_s || 0) * fps));
  const start = Math.max(0, Math.min(1, (sourceInFrame || 0) / totalFrames));
  const end = Math.max(start, Math.min(1, ((sourceInFrame || 0) + durationFrames) / totalFrames));
  const from = Math.floor(start * peaks.length);
  const to = Math.max(from + 1, Math.ceil(end * peaks.length));
  return peaks.slice(from, to);
}

function buildWaveform(peaks, width) {
  const canvas = document.createElement("canvas");
  canvas.className = "clip-wave";
  canvas.width = Math.max(1, Math.min(Math.round(width), 2000));
  canvas.height = 44;
  const context = canvas.getContext("2d");
  if (!context) return canvas;
  const middle = canvas.height / 2;
  const barWidth = canvas.width / peaks.length;
  context.fillStyle = "rgba(126, 214, 198, 0.55)";
  peaks.forEach((peak, index) => {
    const height = Math.max(1, peak * (middle - 3));
    context.fillRect(index * barWidth, middle - height, Math.max(1, barWidth - 0.6), height * 2);
  });
  return canvas;
}

/* ------------------------------------------------------------- boot / load */

async function boot() {
  bindUi();
  workspaces.bind();
  if (window.ResizeObserver) {
    new ResizeObserver(() => fitProgramFrame()).observe(document.querySelector(".monitor-stage"));
  }
  tickClock();
  setInterval(tickClock, 1000);
  try {
    state.status = await api("/api/studio/status");
    applyStatus();
    await loadAssets();
    const { projects } = await api("/api/studio/projects");
    if (projects.length) {
      await openProject(projects[0].id);
    } else {
      await createProject("Untitled sequence", 1920, 1080, 30, true);
    }
    if (new URLSearchParams(location.search).get("from") === "rea") {
      const brief = sessionStorage.getItem("faceless.rea.brief");
      if (brief) {
        $("workspaceMode").value = "live";
        $("workspaceMode").dispatchEvent(new Event("change"));
        switchTab("draft");
        $("productionBrief").value = brief;
        sessionStorage.removeItem("faceless.rea.brief");
        $("productionBrief").focus();
      }
    }
    await loadRuntime();
  } catch (error) {
    $("statusDot").className = "status-dot bad";
    $("statusMessage").textContent = `Backend unreachable: ${error.message}`;
    toast(`Studio backend unreachable: ${error.message}`, true);
  }
}

function applyStatus() {
  const status = state.status || {};
  $("statusEngine").textContent = "Engine · FFmpeg timeline";
  $("statusVersion").textContent = `v${status.version || "—"} / signal`;
  $("statusDot").className = "status-dot ok";
  $("statusMessage").textContent = "Local workspace · media and renders stay on this machine";
}

async function openProject(projectId) {
  const { project } = await api(`/api/studio/projects/${projectId}`);
  state.project = project;
  state.timeline = null;
  updateHistoryControls();
  state.selectedClipId = null;
  state.selectedAssetId = null;
  state.playhead = 0;
  state.latestRender = null;
  workspaces.update();
  productionDraft.setProject(project.id);
  productionRun.setProject(project.id);
  $("projectMenu").hidden = true;
  setMonitorEmpty();
  await Promise.all([loadTimeline(true), loadRevisions(), loadLatestRender(), loadAssets()]);
  updateProjectChrome();
  renderProjectMenu();
}

async function createProject(title, width, height, fps, silent = false) {
  try {
    const { project } = await api("/api/studio/projects", {
      method: "POST",
      body: JSON.stringify({ title, width, height, fps }),
    });
    await openProject(project.id);
    if (!silent) toast(`Sequence “${project.title}” created.`);
  } catch (error) {
    toast(`Could not create sequence: ${error.message}`, true);
  }
}

function fitProgramFrame() {
  const stage = document.querySelector(".monitor-stage");
  const frame = $("monitorFrame");
  if (!stage || !frame || !state.project) return;
  const style = getComputedStyle(stage);
  const availableWidth = stage.clientWidth
    - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
  const availableHeight = stage.clientHeight
    - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom);
  if (availableWidth <= 0 || availableHeight <= 0) return;
  const aspect = (state.project.width || 16) / (state.project.height || 9);
  let width = availableWidth;
  let height = width / aspect;
  if (height > availableHeight) {
    height = availableHeight;
    width = height * aspect;
  }
  frame.style.width = `${Math.floor(width)}px`;
  frame.style.height = `${Math.floor(height)}px`;
}

function updateProjectChrome() {
  const project = state.project;
  if (!project) return;
  $("projectTitle").textContent = project.title;
  $("canvasMeta").textContent = `${project.width}×${project.height}`;
  $("fpsMeta").textContent = `${project.fps} fps`;
  $("revisionMeta").textContent = `r${project.revision || 1}`;
  $("statusRevision").textContent = `rev ${project.revision || 1}`;
  fitProgramFrame();
  document.title = `${project.title} — Faceless Studio AI`;
  workspaces.update();
}

async function loadTimeline(resetZoom = false) {
  if (!state.project) return;
  const projectId = state.project.id;
  const timeline = await api(`/api/studio/projects/${projectId}/timeline`);
  if (state.project.id !== projectId) return;
  state.timeline = timeline;
  productionRun.display();
  productionDraft.updateSequence();
  updateHistoryControls();
  if (state.selectedClipId && !clipById(state.selectedClipId)) state.selectedClipId = null;
  if (resetZoom || !state.basePxPerFrame) fitZoom();
  else state.pxPerFrame = state.basePxPerFrame * state.zoom;
  renderTimeline();
  updateSequencePane();
  updateProjectChrome();
}

function fitZoom() {
  const available = Math.max(360, $("timelineBody").clientWidth - GUTTER - 24);
  const frames = Math.max(state.timeline ? state.timeline.duration_frames : 0, (state.timeline ? state.timeline.fps : 30) * 6);
  state.basePxPerFrame = Math.min(7, Math.max(0.9, available / Math.max(frames, 1)));
  state.pxPerFrame = state.basePxPerFrame * state.zoom;
  $("zoomLabel").textContent = `${state.pxPerFrame.toFixed(1)}×`;
}

async function loadAssets() {
  const { assets } = await api("/api/studio/assets");
  state.assets = assets;
  if (state.selectedAssetId && !assetById(state.selectedAssetId)) state.selectedAssetId = null;
  renderAssets();
  renderReplacement();
  $("assetCount").textContent = String(assets.length);
  $("statusAssets").textContent = `${assets.length} source${assets.length === 1 ? "" : "s"}`;
}

async function loadRevisions() {
  if (!state.project) return;
  const projectId = state.project.id;
  const { revisions } = await api(`/api/studio/projects/${projectId}/revisions`);
  if (state.project.id !== projectId) return;
  state.revisions = revisions;
  renderRevisions();
}

async function loadLatestRender() {
  if (!state.project) return;
  const projectId = state.project.id;
  const { render } = await api(`/api/studio/projects/${projectId}/renders/latest`);
  if (state.project.id !== projectId) return;
  state.latestRender = render;
  applyRender(render);
}

async function loadRuntime() {
  const card = $("runtimeCard");
  card.innerHTML = "";
  try {
    const [productionPayload, runtime] = await Promise.all([
      api("/api/studio/productions"),
      api("/api/runtime/config").catch(() => null),
    ]);
    const rows = [];
    if (runtime && runtime.enabled) {
      rows.push(["Champion", `v${runtime.champion.version}`]);
      rows.push(["Strategy", runtime.workflow.strategy]);
      rows.push(["Max attempts", String(runtime.workflow.max_attempts)]);
    } else {
      rows.push(["Runtime", "disabled"]);
    }
    const providerTotal = Number(state.status.providers_total || 0);
    rows.push([
      "Providers",
      providerTotal
        ? `${state.status.providers_connected}/${providerTotal} connected`
        : "not configured",
    ]);
    rows.push(["Productions", `${productionPayload.available_count ?? 0}/${productionPayload.count ?? 0} packaged`]);
    rows.push(["Renderer", state.status.renderer || "ffmpeg-timeline"]);
    for (const [label, value] of rows) {
      const row = el("div", "runtime-row");
      row.append(el("span", null, label), el("strong", null, value));
      card.append(row);
    }
  } catch (error) {
    card.append(el("span", "mono dim", `Runtime unavailable: ${error.message}`));
  }
}

/* ---------------------------------------------------------------- media bin */

function renderAssets() {
  const list = $("assetList");
  const filter = $("assetSearch").value.trim().toLowerCase();
  list.innerHTML = "";
  const visible = state.assets.filter((asset) => !filter || asset.name.toLowerCase().includes(filter));
  if (!visible.length) {
    list.append(el("div", "bin-empty", state.assets.length ? "No source matches the filter." : "No media imported yet."));
  }
  for (const asset of visible) {
    const row = el("button", "asset-row" + (asset.asset_id === state.selectedAssetId ? " selected" : ""));
    row.type = "button";
    const box = el("span", "asset-icon");
    box.append(icon(asset.kind === "audio" ? "audio" : asset.kind === "image" ? "image" : "film"));
    const copy = el("span", "asset-copy");
    copy.append(el("span", "asset-name", asset.name));
    const details = asset.kind === "audio"
      ? "AUDIO · timeline source"
      : asset.kind === "image"
        ? `STILL · ${asset.width || "?"}×${asset.height || "?"}`
        : `${asset.width || "?"}×${asset.height || "?"} · ${asset.fps ? asset.fps.toFixed(2) : "?"} fps`;
    copy.append(el("span", "asset-meta", details));
    row.append(box, copy, el("span", "asset-dur", asset.kind === "image" ? "still" : secondsLabel(asset.duration_s)));
    row.addEventListener("click", () => {
      state.selectedAssetId = asset.asset_id;
      renderAssets();
      $("btnAddToTimeline").disabled = false;
    });
    row.addEventListener("dblclick", () => addAssetToTimeline(asset));
    list.append(row);
  }
  const totalSeconds = state.assets.reduce((sum, asset) => sum + (asset.duration_s || 0), 0);
  $("binSummary").textContent = `${state.assets.length} src · ${secondsLabel(totalSeconds)}`;
  $("btnAddToTimeline").disabled = !state.selectedAssetId;
  updateReferenceLink();
  workspaces.update();
}

function updateReferenceLink() {
  const query = new URLSearchParams();
  const asset = assetById(state.selectedAssetId);
  if (asset?.kind === "video") query.set("asset", asset.asset_id);
  if (state.latestRender?.status === "done") query.set("render", state.latestRender.id);
  $("referenceLink").href = query.size ? `/rea/?${query}` : "/rea/";
}

async function uploadFiles(files) {
  if (!files || !files.length) return;
  const zone = $("dropZone");
  zone.classList.add("busy");
  $("uploadProgress").hidden = false;
  let imported = 0;
  for (const file of files) {
    try {
      const response = await fetch(`/api/studio/assets?filename=${encodeURIComponent(file.name)}`, {
        method: "POST",
        headers: { "Content-Type": file.type || "application/octet-stream" },
        body: file,
      });
      const payload = await response.json().catch(() => null);
      if (!response.ok) throw new Error((payload && payload.detail) || `HTTP ${response.status}`);
      imported += 1;
      state.selectedAssetId = payload.asset.asset_id;
    } catch (error) {
      toast(`Import failed for ${file.name}: ${error.message}`, true);
    }
  }
  zone.classList.remove("busy");
  $("uploadProgress").hidden = true;
  await loadAssets();
  if (imported) toast(`${imported} source${imported === 1 ? "" : "s"} imported and probed.`);
}

async function addAssetToTimeline(asset) {
  if (!state.project || !asset) return;
  const fps = state.timeline.fps;
  const duration = asset.kind === "image" ? fps * 5 : assetFrames(asset);
  if (!duration) { toast("This source has no measurable duration.", true); return; }
  let track = state.timeline.tracks.find((item) => item.track_type === (asset.kind === "audio" ? "audio" : "video"));
  try {
    if (!track) {
      const created = await api(`/api/studio/projects/${state.project.id}/tracks`, {
        method: "POST",
        body: JSON.stringify({
          track_type: asset.kind === "audio" ? "audio" : "video",
          name: asset.kind === "audio" ? `A${state.timeline.tracks.filter((t) => t.track_type === "audio").length + 1} — Ton` : "V1 — Bild",
        }),
      });
      await loadTimeline();
      track = trackById(created.track_id);
    }
    const response = await api(`/api/studio/projects/${state.project.id}/clips`, {
      method: "POST",
      body: JSON.stringify({
        track_id: track.track_id,
        asset_id: asset.asset_id,
        start_frame: Math.round(state.playhead),
        duration_frames: duration,
        source_in_frame: 0,
        gain_db: 0,
      }),
    });
    state.selectedClipId = response.clip_id;
    await afterEdit();
    selectClip(response.clip_id);
    toast(`“${asset.name}” placed on ${track.name}.`);
  } catch (error) {
    toast(`Could not place clip: ${error.message}`, true);
  }
}

/* ------------------------------------------------------------------ timeline */

function renderTimeline() {
  if (!state.timeline) return;
  const timeline = state.timeline;
  const fps = timeline.fps;
  const totalFrames = Math.max(timeline.duration_frames, fps * 6);
  const laneWidth = Math.max(totalFrames * state.pxPerFrame + 160, $("timelineBody").clientWidth - GUTTER);
  $("zoomLabel").textContent = `${state.pxPerFrame.toFixed(1)}×`;
  $("tlSummary").textContent = `${plural(timeline.clips.length, "clip")} · ${plural(timeline.tracks.length, "track")} · ${(timeline.duration_frames / fps).toFixed(2)} s`;
  $("seqDuration").value = `${(timeline.duration_frames / fps).toFixed(2)} s · ${timeline.duration_frames} f`;
  $("seqRenderDuration").value = `${(timeline.render_duration_frames / fps).toFixed(2)} s · ${timeline.render_duration_frames} f`;

  renderRuler(laneWidth, totalFrames);
  const rows = $("trackRows");
  rows.innerHTML = "";
  for (const track of timeline.tracks) {
    const row = el("div", "track-row");
    row.dataset.type = track.track_type;
    const gutter = el("div", "track-gutter");
    gutter.append(el("span", "track-name", track.name), el("span", "track-type", track.track_type));
    const lane = el("div", "track-lane");
    lane.style.width = `${laneWidth}px`;
    lane.addEventListener("pointerdown", (event) => {
      if (event.target.closest(".clip")) return;
      seekToFrame(frameFromPointer(event, lane));
    });

    for (const clip of timeline.clips.filter((item) => item.track_id === track.track_id)) {
      lane.append(buildClipNode(clip, laneWidth));
    }
    for (const transition of timeline.transitions.filter((item) => item.track_id === track.track_id)) {
      const cut = transition.cut_frame || 0;
      const band = el("div", "transition-band");
      band.style.left = `${Math.max(0, (cut - transition.duration_frames) * state.pxPerFrame)}px`;
      band.style.width = `${Math.max(6, transition.duration_frames * state.pxPerFrame)}px`;
      band.title = `${transition.type} · ${transition.duration_frames} frames`;
      band.append(el("span", null, `${transition.duration_frames}f`));
      lane.append(band);
    }
    row.append(gutter, lane);
    rows.append(row);
  }

  $("timelineEmpty").hidden = timeline.clips.length > 0;
  updatePlayhead();
  renderIntegrity();
  renderTransitionList();
  renderTrackList();
}

function buildClipNode(clip, laneWidth) {
  const node = el("div", "clip" + (clip.asset && clip.asset.kind === "audio" ? " audio" : "") + (clip.clip_id === state.selectedClipId ? " selected" : ""));
  node.dataset.clipId = clip.clip_id;
  const left = clip.start_frame * state.pxPerFrame;
  const width = Math.max(5, clip.duration_frames * state.pxPerFrame);
  node.style.left = `${left}px`;
  node.style.width = `${width}px`;
  const asset = clip.asset || assetById(clip.asset_id);
  const name = asset ? asset.name : `${clip.asset_id} (missing)`;
  const body = el("div", "clip-body");
  if (asset && (asset.kind === "audio" || (asset.kind === "video" && asset.has_audio))) {
    ensureWaveform(asset);
    const waveform = state.waveforms.get(asset.asset_id);
    if (waveform) {
      const visible = waveformWindow(
        waveform,
        asset,
        clip.source_in_frame || 0,
        clip.duration_frames,
        state.timeline.fps,
      );
      if (visible.length) body.append(buildWaveform(visible, width));
    }
  }
  body.append(el("span", "clip-name", width > 54 ? name : ""));
  const inPoint = clip.source_in_frame || 0;
  const gain = Number(clip.gain_db || 0);
  const meta = width > 86
    ? `${clip.duration_frames}f · in ${inPoint}${gain ? ` · ${gain > 0 ? "+" : ""}${gain.toFixed(1)} dB` : ""}`
    : "";
  body.append(el("span", "clip-meta", meta));
  const handle = el("span", "clip-handle");
  node.append(body, handle);

  node.addEventListener("pointerdown", (event) => {
    if (event.button !== 0) return;
    event.stopPropagation();
    event.preventDefault();
    selectClipVisual(clip.clip_id);
    const trimming = !!event.target.closest(".clip-handle");
    startClipDrag(event, clip, node, trimming);
  });
  node.addEventListener("click", (event) => {
    event.stopPropagation();
    if (state.suppressClick) { state.suppressClick = false; return; }
    selectClip(clip.clip_id);
  });
  node.addEventListener("dblclick", (event) => {
    event.stopPropagation();
    seekToFrame(clip.start_frame);
  });
  return node;
}

function frameFromPointer(event, lane) {
  const rect = lane.getBoundingClientRect();
  return Math.max(0, (event.clientX - rect.left) / state.pxPerFrame);
}

function startClipDrag(event, clip, node, trimming) {
  const startX = event.clientX;
  const originalStart = clip.start_frame;
  const originalDuration = clip.duration_frames;
  const asset = clip.asset || assetById(clip.asset_id);
  const maxDuration = asset && asset.kind !== "image" ? Math.max(1, (assetFrames(asset) || originalDuration) - (clip.source_in_frame || 0)) : null;
  let moved = false;
  let nextStart = originalStart;
  let nextDuration = originalDuration;

  const move = (moveEvent) => {
    const delta = Math.round((moveEvent.clientX - startX) / state.pxPerFrame);
    if (Math.abs(delta) > 0) moved = true;
    if (trimming) {
      nextDuration = Math.max(1, originalDuration + delta);
      if (maxDuration) nextDuration = Math.min(nextDuration, maxDuration);
      node.style.width = `${Math.max(5, nextDuration * state.pxPerFrame)}px`;
    } else {
      nextStart = Math.max(0, originalStart + delta);
      node.style.left = `${nextStart * state.pxPerFrame}px`;
    }
    node.classList.add("dragging");
    if (moved) state.suppressClick = true;
  };
  const up = async () => {
    window.removeEventListener("pointermove", move);
    window.removeEventListener("pointerup", up);
    node.classList.remove("dragging");
    if (!moved) return;
    try {
      const body = trimming ? { duration_frames: nextDuration } : { start_frame: nextStart };
      await api(`/api/studio/projects/${state.project.id}/clips/${clip.clip_id}`, {
        method: "PATCH",
        body: JSON.stringify(body),
      });
      await afterEdit();
      selectClip(clip.clip_id);
    } catch (error) {
      toast(`Edit rejected: ${error.message}`, true);
      await loadTimeline();
    }
  };
  window.addEventListener("pointermove", move);
  window.addEventListener("pointerup", up);
}

function renderRuler(laneWidth, totalFrames) {
  const ruler = $("ruler");
  ruler.innerHTML = "";
  ruler.style.width = `${laneWidth}px`;
  const candidates = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1800, 3600];
  const step = candidates.find((value) => value * state.pxPerFrame >= 64) || 3600;
  for (let frame = 0; frame <= totalFrames + step; frame += step) {
    const major = frame % (step * 2) === 0;
    const tick = el("div", "ruler-tick" + (major ? " major" : ""));
    tick.style.left = `${frame * state.pxPerFrame}px`;
    ruler.append(tick);
    if (major) {
      const label = el("span", "ruler-label", timecode(frame));
      label.style.left = `${frame * state.pxPerFrame}px`;
      ruler.append(label);
    }
  }
  ruler.onpointerdown = (event) => {
    const rect = ruler.getBoundingClientRect();
    seekToFrame(Math.max(0, (event.clientX - rect.left) / state.pxPerFrame));
  };
}

function updatePlayhead() {
  if (!state.timeline) return;
  const frame = Math.max(0, Math.min(state.playhead, state.timeline.duration_frames));
  const left = GUTTER + frame * state.pxPerFrame;
  $("playhead").style.left = `${left}px`;
  $("playheadFrame").textContent = String(Math.round(frame));
  $("timecode").textContent = timecode(frame);
}

/* ------------------------------------------------------- program / transport */

function setMonitorEmpty() {
  const video = $("programVideo");
  video.pause();
  video.removeAttribute("src");
  video.load();
  $("monitorEmpty").hidden = false;
  $("monitorSource").textContent = "No render";
  $("renderBadge").textContent = "STANDBY";
  $("renderBadge").className = "badge";
  $("monitorSize").textContent = "—";
  $("durationLabel").textContent = "—";
  const poster = $("monitorPoster");
  poster.hidden = true;
  poster.removeAttribute("src");
  $("receiptBadge").textContent = "EMPTY";
  $("receiptBadge").className = "badge";
  $("receipt").innerHTML = "";
  $("receipt").append(el("div", "list-empty", "No render recorded for this sequence."));
  updatePlayhead();
}

function isRenderStale(render) {
  if (!render || !state.project) return false;
  if (render.meta?.timeline_revision != null) {
    return render.meta.timeline_revision !== state.project.revision
      || render.meta.project_updated_at !== state.project.updated_at;
  }
  const finished = render.finished_at || render.started_at;
  if (!finished) return false;
  return new Date(state.project.updated_at) > new Date(finished);
}

function applyRender(render) {
  updateReferenceLink();
  workspaces.update();
  if (!render) { setMonitorEmpty(); return; }
  const video = $("programVideo");
  const stale = isRenderStale(render);
  if (render.status === "done" && render.url) {
    if (video.src !== new URL(render.url, location.href).href) {
      video.src = `${render.url}?v=${encodeURIComponent(render.started_at || Date.now())}`;
      video.pause();
      video.load();
    }
    const poster = $("monitorPoster");
    if (render.poster_url) {
      poster.src = `${render.poster_url}?v=${encodeURIComponent(render.started_at || Date.now())}`;
      poster.hidden = false;
    } else {
      poster.hidden = true;
    }
    $("monitorEmpty").hidden = true;
    $("monitorSource").textContent = stale ? "Last render · sequence changed" : `Program · ${plural(render.meta?.transitions || 0, "transition")}`;
    $("renderBadge").textContent = stale ? "STALE" : "MEASURED";
    $("renderBadge").className = "badge " + (stale ? "warn" : "ok");
    $("monitorSize").textContent = `${render.meta?.width || "?"}×${render.meta?.height || "?"} · ${secondsLabel(render.meta?.duration_s)}`;
    $("durationLabel").textContent = secondsLabel(render.meta?.duration_s);
    $("receiptBadge").textContent = stale ? "STALE" : "MEASURED";
    $("receiptBadge").className = "badge " + (stale ? "warn" : "ok");
  } else if (render.status === "failed") {
    video.pause();
    video.removeAttribute("src");
    video.load();
    $("monitorPoster").hidden = true;
    $("monitorEmpty").hidden = true;
    $("monitorSource").textContent = "Render failed";
    $("renderBadge").textContent = "FAILED";
    $("renderBadge").className = "badge bad";
    $("receiptBadge").textContent = "FAILED";
    $("receiptBadge").className = "badge bad";
  }
  renderReceipt(render, stale);
}

function renderReceipt(render, stale) {
  const receipt = $("receipt");
  receipt.innerHTML = "";
  if (!render) {
    receipt.append(el("div", "list-empty", "No render recorded for this sequence."));
    return;
  }
  const meta = render.meta || {};
  const rows = [
    ["Render", render.id],
    ["Status", render.status.toUpperCase(), render.status === "done" ? "ok" : "warn"],
    ["Duration", meta.duration_s != null ? `${meta.duration_s} s` : "—"],
    ["Canvas", meta.width ? `${meta.width}×${meta.height}` : "—"],
    ["Codec", `${meta.video_codec || "—"} / ${meta.audio_codec || "silent"}`],
    ["Clips", `${meta.clips ?? "—"} (${meta.video_clips ?? 0} visual, ${meta.audio_clips ?? 0} with audio)`],
    ["Dissolves", `${meta.transitions ?? 0} · ${meta.collapsed_frames ?? 0} f consumed`],
    ["Gains", (meta.gains_db || []).length ? meta.gains_db.map((g) => `${g > 0 ? "+" : ""}${g} dB`).join(", ") : "0 dB"],
    ["Size", meta.size_bytes ? `${(meta.size_bytes / 1048576).toFixed(2)} MB` : "—"],
    ["SHA-256", meta.sha256 ? `${meta.sha256.slice(0, 16)}…` : "—"],
  ];
  if (render.error) rows.push(["Error", render.error, "warn"]);
  for (const [label, value, cls] of rows) {
    const row = el("div", "receipt-row");
    row.append(el("span", null, label), el("strong", cls || "", String(value)));
    receipt.append(row);
  }
  if (stale) {
    receipt.append(el("div", "receipt-note", "Stale: the sequence was edited after this render finished. Render again for a current receipt."));
  } else if (render.status === "done") {
    receipt.append(el("div", "receipt-note", "Measured by ffprobe from the actual output file. No estimate, no generated placeholder."));
  }
  const actions = el("div", "receipt-actions");
  if (meta.plan_file) {
    const plan = el("a", "btn ghost small", "Plan JSON");
    plan.href = `/studio-media/${meta.plan_file}`;
    plan.target = "_blank";
    plan.rel = "noopener";
    actions.append(plan);
  }
  if (render.url) {
    const download = el("a", "btn ghost small", "Open MP4");
    download.href = render.url;
    download.target = "_blank";
    download.rel = "noopener";
    actions.append(download);
  }
  if (actions.childNodes.length) receipt.append(actions);
}

function timelineToOutput(frame) {
  if (!state.timeline) return frame;
  let shift = 0;
  for (const transition of state.timeline.transitions) {
    if (frame >= transition.cut_frame) shift += transition.duration_frames;
  }
  return Math.max(0, frame - shift);
}

function outputToTimeline(frame) {
  if (!state.timeline) return frame;
  let shift = 0;
  for (const transition of state.timeline.transitions) {
    const compressedCut = transition.cut_frame - shift;
    if (frame >= compressedCut) shift += transition.duration_frames;
  }
  return frame + shift;
}

function seekToFrame(frame) {
  if (!state.timeline) return;
  state.playhead = Math.max(0, Math.min(frame, state.timeline.duration_frames));
  updatePlayhead();
  $("monitorPoster").hidden = true;
  const video = $("programVideo");
  if (video.src && Number.isFinite(video.duration)) {
    const outputFrames = timelineToOutput(state.playhead);
    const target = Math.min(outputFrames / state.timeline.fps, Math.max(0, video.duration - 0.04));
    try { video.currentTime = target; } catch (_) { /* metadata not ready yet */ }
  }
}

function togglePlay() {
  const video = $("programVideo");
  if (!video.src) { toast("Render the sequence to play it on the program monitor.", true); return; }
  if (video.paused) {
    $("monitorPoster").hidden = true;
    video.play().catch((error) => toast(`Playback unavailable: ${error.message}`, true));
  } else {
    video.pause();
  }
}

function syncPlayIcon() {
  const use = $("btnPlay").querySelector("use");
  use.setAttribute("href", $("programVideo").paused ? "#i-play" : "#i-pause");
}

/* ----------------------------------------------------------------- inspector */

function selectClip(clipId, focusTab = true) {
  state.selectedClipId = clipId;
  const clip = clipById(clipId);
  renderTimeline();
  if (!clip) { clearInspector(); return; }
  fillInspector(clip);
  if (focusTab) switchTab("clip");
}

function selectClipVisual(clipId) {
  state.selectedClipId = clipId;
  document.querySelectorAll(".clip").forEach((node) => {
    node.classList.toggle("selected", node.dataset.clipId === clipId);
  });
  const clip = clipById(clipId);
  if (clip) fillInspector(clip);
}

function clearInspector() {
  $("clipForm").hidden = true;
  $("clipEmpty").hidden = false;
}

function fillInspector(clip) {
  const asset = clip.asset || assetById(clip.asset_id);
  $("clipEmpty").hidden = true;
  $("clipForm").hidden = false;
  $("clipKind").textContent = (asset ? asset.kind : "missing").toUpperCase();
  $("clipKind").className = "kind-chip " + (asset ? asset.kind : "");
  $("clipName").textContent = asset ? asset.name : `${clip.asset_id} (missing)`;
  $("clipHash").textContent = asset ? `sha256 ${asset.sha256.slice(0, 12)}…` : "asset not resolvable";
  $("clipStart").value = clip.start_frame;
  $("clipSourceIn").value = clip.source_in_frame || 0;
  $("clipDuration").value = clip.duration_frames;
  $("clipGain").value = clip.gain_db || 0;
  $("gainValue").textContent = `${Number(clip.gain_db || 0).toFixed(1)} dB`;
  const frames = assetFrames(asset);
  $("clipRange").value = `${clip.source_in_frame || 0} – ${(clip.source_in_frame || 0) + clip.duration_frames} f`;
  $("clipRangeUnit").textContent = frames ? `of ${frames} f` : asset && asset.kind === "image" ? "still" : "unknown";
  const note = asset && asset.has_audio
    ? "Applied to this clip's audio in the final mix."
    : "This source has no audio. Gain is stored but inaudible.";
  $("gainNote").textContent = note;
  $("gainNote").className = "field-note" + (asset && asset.has_audio ? "" : " warn");
  renderReplacement();
  renderTransitionList();
}

function renderReplacement() {
  const clip = clipById(state.selectedClipId);
  const panel = $("replaceMediaPanel");
  panel.hidden = !clip || !state.timeline.tracks.some(
    (track) => track.track_id === clip.track_id && track.track_type === "video",
  );
  if (panel.hidden) return;
  const picker = $("replacementAsset");
  const selected = picker.value;
  picker.replaceChildren(new Option("Select a media source", ""));
  for (const asset of state.assets) {
    if (asset.asset_id === clip.asset_id || !["image", "video"].includes(asset.kind)) continue;
    const option = new Option(asset.name, asset.asset_id);
    if (asset.kind === "video" && Math.floor(asset.duration_s * state.timeline.fps + 1e-6) + 1 < clip.duration_frames) {
      option.disabled = true;
      option.textContent += " · too short";
    }
    picker.append(option);
  }
  if (Array.from(picker.options).some((item) => item.value === selected && !item.disabled)) picker.value = selected;
  $("btnReplaceMedia").disabled = !picker.value;
}

async function replaceMedia() {
  const clip = clipById(state.selectedClipId);
  const asset = $("replacementAsset").value;
  if (!clip || !asset) return;
  const projectId = state.project.id;
  $("btnReplaceMedia").disabled = true;
  try {
    await api(`/api/studio/projects/${projectId}/clips/${clip.clip_id}/replace-media`, {
      method: "POST",
      body: JSON.stringify({ asset_id: asset, revision: state.timeline.revision }),
    });
    if (state.project.id !== projectId) return;
    await afterEdit();
    if (state.project.id === projectId) {
      selectClip(clip.clip_id);
      toast("Picture replaced. The shot timing is unchanged.");
    }
  } catch (error) {
    if (state.project.id === projectId) toast(`Could not replace the picture: ${error.message}`, true);
  } finally {
    renderReplacement();
  }
}

function renderTransitionList() {
  const list = $("transitionList");
  if (!list) return;
  list.innerHTML = "";
  const transitions = (state.timeline && state.timeline.transitions) || [];
  if (!transitions.length) {
    list.append(el("div", "list-empty", "No transitions in this sequence."));
    return;
  }
  for (const transition of transitions) {
    const from = clipById(transition.from_clip);
    const to = clipById(transition.to_clip);
    const row = el("div", "transition-row");
    const copy = el("div");
    copy.append(el("strong", null, `Dissolve · ${transition.duration_frames} f`));
    copy.append(el("span", "mono", `${from ? (from.asset?.name || from.asset_id) : "?"} → ${to ? (to.asset?.name || to.asset_id) : "?"} @ ${transition.cut_frame}`));
    const remove = el("button");
    remove.type = "button";
    remove.title = "Remove transition";
    remove.append(icon("trash"));
    remove.addEventListener("click", async () => {
      try {
        await api(`/api/studio/projects/${state.project.id}/transitions/${transition.transition_id}`, { method: "DELETE" });
        await afterEdit();
        toast("Transition removed.");
      } catch (error) { toast(`Could not remove transition: ${error.message}`, true); }
    });
    row.append(copy, remove);
    list.append(row);
  }
}

function renderTrackList() {
  const list = $("trackList");
  if (!list || !state.timeline) return;
  list.innerHTML = "";
  for (const track of state.timeline.tracks) {
    const clips = state.timeline.clips.filter((clip) => clip.track_id === track.track_id).length;
    const row = el("div", "track-row-item");
    row.append(el("strong", null, track.name));
    row.append(el("span", "mono", `${track.track_type.toUpperCase()} · ${clips} clip${clips === 1 ? "" : "s"}`));
    list.append(row);
  }
}

function renderIntegrity() {
  const problems = (state.timeline && state.timeline.problems) || [];
  const box = $("integrity");
  box.className = "integrity " + (problems.length ? "warn" : "ok");
  box.innerHTML = "";
  box.append(icon(problems.length ? "warn" : "check"), el("span", null, problems.length ? `${problems.length} timeline issue${problems.length === 1 ? "" : "s"}` : "Timeline valid"));
  const list = $("integrityList");
  list.innerHTML = "";
  if (!problems.length) {
    list.append(el("div", "list-empty", "No overlaps or broken transitions detected."));
  } else {
    for (const problem of problems) list.append(el("div", "integrity-item", problem));
  }
}

/* ------------------------------------------------------------------ sequence */

function updateSequencePane() {
  if (!state.timeline) return;
  const project = state.project;
  if (document.activeElement !== $("seqTitle")) $("seqTitle").value = project.title;
  if (document.activeElement !== $("seqWidth")) $("seqWidth").value = project.width;
  if (document.activeElement !== $("seqHeight")) $("seqHeight").value = project.height;
  if (document.activeElement !== $("seqFps")) $("seqFps").value = project.fps;
  $("seqDuration").value = `${(state.timeline.duration_frames / state.timeline.fps).toFixed(2)} s`;
  $("seqRenderDuration").value = `${(state.timeline.render_duration_frames / state.timeline.fps).toFixed(2)} s`;
}

async function applySequence() {
  try {
    const payload = {
      title: $("seqTitle").value.trim() || "Untitled sequence",
      width: Number($("seqWidth").value),
      height: Number($("seqHeight").value),
      fps: Number($("seqFps").value),
    };
    await api(`/api/studio/projects/${state.project.id}`, { method: "PATCH", body: JSON.stringify(payload) });
    state.project = (await api(`/api/studio/projects/${state.project.id}`)).project;
    await loadTimeline(true);
    await afterEdit(false);
    toast("Sequence settings applied.");
  } catch (error) {
    toast(`Sequence update rejected: ${error.message}`, true);
  }
}

/* ---------------------------------------------------------------- edits / render */

async function afterEdit(reloadRender = true) {
  const projectId = state.project.id;
  await loadTimeline();
  if (state.project.id !== projectId) return;
  const { project } = await api(`/api/studio/projects/${projectId}`);
  if (state.project.id !== projectId) return;
  state.project = project;
  updateProjectChrome();
  await loadRevisions();
  if (state.project.id !== projectId) return;
  if (reloadRender) await loadLatestRender();
  if (state.project.id !== projectId) return;
  updateSequencePane();
}

function updateHistoryControls() {
  const history = state.timeline?.history;
  $("btnUndo").disabled = state.historyBusy || !history?.undo;
  $("btnRedo").disabled = state.historyBusy || !history?.redo;
}

async function restoreTimeline(direction) {
  if (!state.project || state.historyBusy || !state.timeline?.history?.[direction]) return;
  const projectId = state.project.id;
  state.historyBusy = true;
  updateHistoryControls();
  try {
    await api(`/api/studio/projects/${projectId}/timeline/history`, {
      method: "POST",
      body: JSON.stringify({ direction, revision: state.timeline.revision }),
    });
    if (state.project.id !== projectId) return;
    await afterEdit();
    if (state.project.id === projectId) selectClip(state.selectedClipId, false);
  } catch (error) {
    if (state.project.id === projectId) toast(`Timeline history · ${error.message}`, true);
  } finally {
    state.historyBusy = false;
    updateHistoryControls();
  }
}

async function applyClipChanges() {
  const clip = clipById(state.selectedClipId);
  if (!clip) return;
  try {
    await api(`/api/studio/projects/${state.project.id}/clips/${clip.clip_id}`, {
      method: "PATCH",
      body: JSON.stringify({
        start_frame: Number($("clipStart").value),
        source_in_frame: Number($("clipSourceIn").value),
        duration_frames: Number($("clipDuration").value),
        gain_db: Number($("clipGain").value),
      }),
    });
    await afterEdit();
    selectClip(clip.clip_id);
    toast("Clip updated.");
  } catch (error) {
    toast(`Clip rejected: ${error.message}`, true);
  }
}

async function splitSelected() {
  const clip = clipById(state.selectedClipId);
  if (!clip) { toast("Select a clip first.", true); return; }
  const at = state.playhead > clip.start_frame && state.playhead < clip.start_frame + clip.duration_frames
    ? Math.round(state.playhead)
    : clip.start_frame + Math.floor(clip.duration_frames / 2);
  try {
    await api(`/api/studio/projects/${state.project.id}/clips/${clip.clip_id}/split`, {
      method: "POST",
      body: JSON.stringify({ at_frame: at }),
    });
    await afterEdit();
    selectClip(clip.clip_id);
    toast(`Split at frame ${at}.`);
  } catch (error) {
    toast(`Split rejected: ${error.message}`, true);
  }
}

async function deleteSelected() {
  const clip = clipById(state.selectedClipId);
  if (!clip) { toast("Select a clip first.", true); return; }
  if (!confirm("Delete the selected clip from the timeline?")) return;
  try {
    await api(`/api/studio/projects/${state.project.id}/clips/${clip.clip_id}`, { method: "DELETE" });
    state.selectedClipId = null;
    clearInspector();
    await afterEdit();
    toast("Clip deleted.");
  } catch (error) {
    toast(`Delete rejected: ${error.message}`, true);
  }
}

function openDissolve() {
  const clip = clipById(state.selectedClipId);
  if (!clip) { toast("Select the outgoing clip first.", true); return; }
  const next = state.timeline.clips
    .filter((item) => item.track_id === clip.track_id && item.start_frame === clip.start_frame + clip.duration_frames)
    .sort((a, b) => a.start_frame - b.start_frame)[0];
  if (!next) {
    toast("No abutting clip follows this one. Place the next clip directly after it.", true);
    return;
  }
  if (!clip.asset || clip.asset.kind === "audio") {
    toast("Dissolves are visual; select a video or image clip.", true);
    return;
  }
  state.pendingDissolve = { from: clip.clip_id, to: next.clip_id };
  $("dissolveFrames").max = String(Math.min(clip.duration_frames, next.duration_frames));
  $("dissolveFrames").value = String(Math.min(12, Math.min(clip.duration_frames, next.duration_frames)));
  $("dissolveDialog").showModal();
}

async function applyDissolve() {
  if (!state.pendingDissolve) return;
  const frames = Number($("dissolveFrames").value);
  try {
    await api(`/api/studio/projects/${state.project.id}/transitions`, {
      method: "POST",
      body: JSON.stringify({
        from_clip: state.pendingDissolve.from,
        to_clip: state.pendingDissolve.to,
        transition_type: "dissolve",
        duration_frames: frames,
      }),
    });
    state.pendingDissolve = null;
    await afterEdit();
    selectClip(state.selectedClipId);
    toast(`Dissolve rendered across ${frames} frames on the next export.`);
  } catch (error) {
    toast(`Dissolve rejected: ${error.message}`, true);
  }
}

async function renderSequence() {
  if (!state.timeline || !state.timeline.clips.length) {
    toast("Add at least one media clip before rendering.", true);
    return;
  }
  if (state.rendering) return;
  const projectId = state.project.id;
  state.rendering = true;
  workspaces.update();
  const button = $("btnRender");
  button.disabled = true;
  $("renderLabel").textContent = "Rendering";
  $("renderBadge").textContent = "QUEUED";
  $("renderBadge").className = "badge busy";
  try {
    const { render } = await api(`/api/studio/projects/${projectId}/render`, { method: "POST" });
    let current = render;
    for (let attempt = 0; attempt < 1200; attempt += 1) {
      current = (await api(`/api/studio/renders/${render.id}`)).render;
      if (state.project.id === projectId) $("renderBadge").textContent = current.status.toUpperCase();
      if (current.status === "done" || current.status === "failed") break;
      await new Promise((resolve) => setTimeout(resolve, 600));
    }
    if (state.project.id !== projectId) return;
    state.latestRender = current;
    if (current.status === "failed") {
      toast(`Render failed: ${current.error || "unknown error"}`, true);
    } else {
      toast(`Render complete · ${current.meta.duration_s} s · ${current.meta.transitions} dissolve · audio ${current.meta.audio ? "on" : "off"}.`);
    }
    applyRender(current);
    await Promise.all([loadRevisions(), loadLatestRender()]);
    if (current.status === "done") seekToFrame(0);
  } catch (error) {
    if (state.project.id !== projectId) return;
    toast(`Render could not start: ${error.message}`, true);
    $("renderBadge").textContent = "FAILED";
    $("renderBadge").className = "badge bad";
  } finally {
    state.rendering = false;
    button.disabled = false;
    $("renderLabel").textContent = "Render";
    workspaces.update();
  }
}

/* -------------------------------------------------------------------- menus */

let projectMenuRequest = 0;

async function renderProjectMenu() {
  const menu = $("projectMenu");
  const request = ++projectMenuRequest;
  try {
    const { projects } = await api("/api/studio/projects");
    if (request !== projectMenuRequest) return;
    const entries = document.createDocumentFragment();
    for (const project of projects) {
      const button = el("button");
      button.type = "button";
      button.className = project.id === (state.project && state.project.id) ? "active" : "";
      button.append(el("span", null, project.title));
      button.append(el("span", "mono", `${project.width}×${project.height}`));
      button.addEventListener("click", () => openProject(project.id));
      entries.append(button);
    }
    const create = el("button");
    create.type = "button";
    create.append(el("span", null, "+ New sequence"));
    create.addEventListener("click", () => openProjectDialog());
    entries.append(create);
    menu.replaceChildren(entries);
  } catch (error) {
    if (request === projectMenuRequest) toast(`Could not load sequences: ${error.message}`, true);
  }
}

function openProjectDialog() {
  $("projectMenu").hidden = true;
  $("newTitle").value = "Untitled sequence";
  $("projectDialog").showModal();
  $("newTitle").select();
}

function renderRevisions() {
  const list = $("revisionList");
  list.innerHTML = "";
  if (!state.revisions.length) {
    list.append(el("div", "list-empty", "No revisions recorded."));
    return;
  }
  state.revisions.slice(0, 12).forEach((revision, index) => {
    const item = el("div", "revision-item");
    const top = el("div", "revision-top");
    top.append(el("span", null, `r${state.revisions.length - index}`));
    top.append(el("span", null, new Date(revision.ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })));
    item.append(top, el("p", null, revision.message));
    list.append(item);
  });
}

/* --------------------------------------------------------------------- wire */

function switchTab(name) {
  document.querySelectorAll(".tab").forEach((tab) => {
    const active = tab.dataset.tab === name;
    tab.classList.toggle("active", active);
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
  });
  document.querySelectorAll(".tabpane").forEach((pane) => {
    const active = pane.id === `tab-${name}`;
    pane.classList.toggle("active", active);
    pane.hidden = !active;
  });
}

function tickClock() {
  const now = new Date();
  $("statusClock").textContent = now.toLocaleTimeString([], { hour12: false });
}

function bindUi() {
  $("projectButton").addEventListener("click", () => {
    const menu = $("projectMenu");
    if (menu.hidden) renderProjectMenu();
    menu.hidden = !menu.hidden;
  });
  document.addEventListener("click", (event) => {
    if (!event.target.closest(".sequence-switch")) $("projectMenu").hidden = true;
  });

  $("btnNew").addEventListener("click", openProjectDialog);
  $("btnUndo").addEventListener("click", () => restoreTimeline("undo"));
  $("btnRedo").addEventListener("click", () => restoreTimeline("redo"));
  $("btnRender").addEventListener("click", renderSequence);

  $("btnManifest").addEventListener("click", async () => {
    try {
      const manifest = await api(`/api/studio/projects/${state.project.id}/manifest`);
      const blob = new Blob([JSON.stringify(manifest, null, 2)], { type: "application/json" });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = `manifest_${state.project.id}.json`;
      link.click();
      URL.revokeObjectURL(link.href);
      toast("Project manifest downloaded.");
    } catch (error) { toast(`Manifest failed: ${error.message}`, true); }
  });

  $("dropZone").addEventListener("click", () => $("fileInput").click());
  $("fileInput").addEventListener("change", async (event) => {
    await uploadFiles(event.target.files);
    event.target.value = "";
  });
  for (const type of ["dragenter", "dragover"]) {
    $("dropZone").addEventListener(type, (event) => {
      event.preventDefault();
      $("dropZone").classList.add("dragging");
    });
  }
  for (const type of ["dragleave", "drop"]) {
    $("dropZone").addEventListener(type, (event) => {
      event.preventDefault();
      $("dropZone").classList.remove("dragging");
    });
  }
  $("dropZone").addEventListener("drop", (event) => uploadFiles(event.dataTransfer.files));
  $("assetSearch").addEventListener("input", renderAssets);
  $("btnAddToTimeline").addEventListener("click", () => {
    const asset = assetById(state.selectedAssetId);
    if (asset) addAssetToTimeline(asset);
  });

  $("btnPlay").addEventListener("click", togglePlay);
  $("btnStart").addEventListener("click", () => seekToFrame(0));
  $("btnEnd").addEventListener("click", () => seekToFrame(state.timeline ? state.timeline.duration_frames : 0));
  $("btnPrevFrame").addEventListener("click", () => seekToFrame(Math.round(state.playhead) - 1));
  $("btnNextFrame").addEventListener("click", () => seekToFrame(Math.round(state.playhead) + 1));
  $("btnMute").addEventListener("click", () => {
    const video = $("programVideo");
    video.muted = !video.muted;
    $("btnMute").classList.toggle("muted", video.muted);
    $("btnMute").innerHTML = "";
    $("btnMute").append(icon(video.muted ? "mute" : "volume"));
  });

  const video = $("programVideo");
  video.addEventListener("play", syncPlayIcon);
  video.addEventListener("pause", syncPlayIcon);
  video.addEventListener("ended", syncPlayIcon);
  video.addEventListener("timeupdate", () => {
    if (!state.timeline) return;
    state.playhead = Math.min(outputToTimeline(video.currentTime * state.timeline.fps), state.timeline.duration_frames);
    updatePlayhead();
  });
  video.addEventListener("loadedmetadata", () => { $("durationLabel").textContent = secondsLabel(video.duration); });

  $("btnSplit").addEventListener("click", splitSelected);
  $("btnSplitClip").addEventListener("click", splitSelected);
  $("btnDissolve").addEventListener("click", openDissolve);
  $("btnDelete").addEventListener("click", deleteSelected);
  $("btnDeleteClip").addEventListener("click", deleteSelected);
  $("btnApplyClip").addEventListener("click", applyClipChanges);
  $("clipGain").addEventListener("input", () => {
    $("gainValue").textContent = `${Number($("clipGain").value).toFixed(1)} dB`;
  });
  $("replacementAsset").addEventListener("change", (event) => {
    $("btnReplaceMedia").disabled = !event.target.value;
  });
  $("btnReplaceMedia").addEventListener("click", replaceMedia);
  $("btnImportReplacement").addEventListener("click", () => $("fileInput").click());

  $("btnAddTrack").addEventListener("click", () => {
    $("trackName").value = "V2 — Overlay";
    $("trackType").value = "video";
    $("trackDialog").showModal();
  });
  $("btnCreateTrack").addEventListener("click", async (event) => {
    event.preventDefault();
    try {
      await api(`/api/studio/projects/${state.project.id}/tracks`, {
        method: "POST",
        body: JSON.stringify({ track_type: $("trackType").value, name: $("trackName").value.trim() || "Track" }),
      });
      $("trackDialog").close();
      await afterEdit();
      toast("Track added.");
    } catch (error) { toast(`Track rejected: ${error.message}`, true); }
  });

  $("zoomIn").addEventListener("click", () => {
    state.zoom = Math.min(4, state.zoom * 1.4);
    state.pxPerFrame = state.basePxPerFrame * state.zoom;
    renderTimeline();
    updatePlayhead();
  });
  $("zoomOut").addEventListener("click", () => {
    state.zoom = Math.max(0.5, state.zoom / 1.4);
    state.pxPerFrame = state.basePxPerFrame * state.zoom;
    renderTimeline();
    updatePlayhead();
  });

  document.querySelectorAll(".tab").forEach((tab) => tab.addEventListener("click", () => switchTab(tab.dataset.tab)));
  $("btnApplySequence").addEventListener("click", applySequence);

  $("projectForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (event.submitter && event.submitter.value === "cancel") { $("projectDialog").close(); return; }
    const [width, height] = $("newCanvas").value.split("x").map(Number);
    $("projectDialog").close();
    await createProject($("newTitle").value.trim() || "Untitled sequence", width, height, Number($("newFps").value));
  });
  $("dissolveForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (event.submitter && event.submitter.value === "cancel") { $("dissolveDialog").close(); state.pendingDissolve = null; return; }
    $("dissolveDialog").close();
    await applyDissolve();
  });
  $("trackForm").addEventListener("submit", (event) => {
    if (event.submitter && event.submitter.value === "cancel") {
      event.preventDefault();
      $("trackDialog").close();
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.defaultPrevented || event.target.matches("input, select, textarea, [contenteditable]")) return;
    const key = event.key.toLowerCase();
    if ((event.ctrlKey || event.metaKey) && !event.altKey && (key === "z" || key === "y")) {
      event.preventDefault();
      const direction = key === "y" || event.shiftKey ? "redo" : "undo";
      if (!event.repeat) void restoreTimeline(direction);
      return;
    }
    if (event.code === "Space" && event.target.matches("button, a, summary")) return;
    if (event.code === "Space") { event.preventDefault(); togglePlay(); }
    if (event.key === "ArrowLeft") { event.preventDefault(); seekToFrame(Math.round(state.playhead) - 1); }
    if (event.key === "ArrowRight") { event.preventDefault(); seekToFrame(Math.round(state.playhead) + 1); }
    if (event.key === "Delete" || event.key === "Backspace") { event.preventDefault(); deleteSelected(); }
  });

  window.addEventListener("resize", () => {
    fitProgramFrame();
    if (!state.timeline) return;
    fitZoom();
    renderTimeline();
    updatePlayhead();
  });
}

document.addEventListener("DOMContentLoaded", boot);
