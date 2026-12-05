const MODES = new Set(["professional", "simple", "live"]);
const MODE_COOKIE = "faceless-studio-workspace";
const POLL_INTERVAL = 2000;
const eventLabels = {
  project: "Sequence", revision: "Timeline", render: "Render",
  draft_queued: "Draft", draft_done: "Draft", draft_failed: "Draft",
  draft_task_started: "Agent task", draft_task_done: "Agent task",
  draft_cancelling: "Draft", draft_cancelled: "Draft",
};
const eventTime = new Intl.DateTimeFormat([], { timeStyle: "medium" });

export function createWorkspaces({ $, el, api, state, isRenderStale, fitProgramFrame, syncSequence, toast }) {
  const picker = $("workspaceMode");
  const activityList = $("activityList");
  const syncButton = $("activitySync");
  let projectId = null;
  let newestEvent = null;
  let request = null;
  let syncing = false;

  function setStatus(message) {
    const status = $("activityStatus");
    if (status.textContent !== message) status.textContent = message;
  }

  function renderEvent(event) {
    const row = el("li", "activity-event");
    const meta = el("div", "activity-meta");
    const time = el("time", "mono", eventTime.format(new Date(event.ts)));
    time.dateTime = event.ts;
    time.title = new Date(event.ts).toLocaleString();
    meta.append(el("span", null, eventLabels[event.kind] || event.kind), time);
    row.append(meta, el("p", null, event.message));
    return row;
  }

  async function poll() {
    if (picker.value !== "live" || !projectId || request) return;
    const controller = new AbortController();
    request = controller;
    try {
      const { events } = await api(`/api/studio/projects/${encodeURIComponent(projectId)}/events?recent=true`, {
        signal: controller.signal,
      });
      if (controller.signal.aborted) return;
      const latest = events.at(-1)?.id ?? null;
      if (latest !== newestEvent) {
        activityList.replaceChildren(...events.reverse().map(renderEvent));
        newestEvent = latest;
      }
      setStatus(events.length ? "Sequence edits, renders and agent tasks" : "No recorded activity yet");
    } catch (error) {
      if (!controller.signal.aborted) setStatus(`Activity unavailable · ${error.message}`);
    } finally {
      if (request === controller) request = null;
    }
  }

  function update() {
    const { project, selectedAssetId, timeline, latestRender, rendering } = state;
    const ready = Boolean(project && timeline);
    const hasClips = ready && timeline.clips.length > 0;
    const hasOutput = latestRender?.status === "done" && latestRender.url;
    const canDownload = hasOutput && !isRenderStale(latestRender) && !rendering;
    $("guideSequence").textContent = project
      ? `${project.width} × ${project.height} · ${project.fps} fps`
      : "Choose a canvas and frame rate.";
    $("guideTimeline").textContent = hasClips
      ? `${timeline.clips.length} clips in this sequence.`
      : "Select a source and add it at the playhead.";
    $("guideAdd").disabled = !ready || !selectedAssetId;
    $("guideRender").disabled = !hasClips || rendering;
    syncButton.disabled = !ready || syncing || rendering;
    $("guideDownload").hidden = !canDownload;
    if (canDownload) $("guideDownload").href = latestRender.url;
    else $("guideDownload").removeAttribute("href");
    $("guideOutput").textContent = rendering
      ? "Rendering the sequence…"
      : canDownload
        ? "Video ready to preview and download."
        : hasOutput
          ? "The sequence has changed. Render again to export these edits."
          : "Render the sequence to preview your video.";

    if (projectId !== (project?.id ?? null)) {
      projectId = project?.id ?? null;
      request?.abort();
      request = null;
      newestEvent = null;
      activityList.replaceChildren();
      setStatus(projectId ? "Loading recent activity…" : "Waiting for a sequence");
      void poll();
    }
  }

  function setMode(mode) {
    picker.value = MODES.has(mode) ? mode : "professional";
    $("app").dataset.workspace = picker.value;
    document.querySelector(".bin").hidden = picker.value === "live";
    document.querySelector(".inspector").hidden = picker.value === "simple";
    $("activityPanel").hidden = picker.value !== "live";
    $("productionGuide").hidden = picker.value !== "simple";
    if (picker.value === "live") void poll();
    else request?.abort();
    fitProgramFrame();
  }

  function bind() {
    const stored = document.cookie.split("; ").find((cookie) => cookie.startsWith(`${MODE_COOKIE}=`));
    setMode(stored?.slice(MODE_COOKIE.length + 1));
    picker.addEventListener("change", () => {
      setMode(picker.value);
      document.cookie = `${MODE_COOKIE}=${picker.value}; Path=/studio/; Max-Age=31536000; SameSite=Strict`;
    });
    $("guideNew").addEventListener("click", () => $("btnNew").click());
    $("guideImport").addEventListener("click", () => $("fileInput").click());
    $("guideAdd").addEventListener("click", () => $("btnAddToTimeline").click());
    $("guideRender").addEventListener("click", () => $("btnRender").click());
    $("guideDraft").addEventListener("click", () => {
      picker.value = "live";
      picker.dispatchEvent(new Event("change"));
      $("tab-btn-draft").click();
      $("productionBrief").focus();
    });
    syncButton.addEventListener("click", async () => {
      syncing = true;
      update();
      try {
        await syncSequence();
      } catch (error) {
        toast(`Sequence sync failed: ${error.message}`, true);
      } finally {
        syncing = false;
        update();
      }
    });
    const fullscreenButton = $("btnFullscreen");
    const monitor = fullscreenButton.closest(".monitor");
    fullscreenButton.disabled = !document.fullscreenEnabled;
    fullscreenButton.addEventListener("click", async () => {
      try {
        if (document.fullscreenElement === monitor) await document.exitFullscreen();
        else await monitor.requestFullscreen();
      } catch (error) {
        toast(`Fullscreen unavailable: ${error.message}`, true);
      }
    });
    document.addEventListener("fullscreenchange", () => {
      const label = document.fullscreenElement === monitor ? "Exit fullscreen" : "Fullscreen monitor";
      fullscreenButton.setAttribute("aria-label", label);
      fullscreenButton.title = label;
    });
    window.setInterval(poll, POLL_INTERVAL);
  }

  return { bind, update };
}
