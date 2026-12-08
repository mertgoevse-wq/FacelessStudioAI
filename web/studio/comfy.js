const POLL_MS = 1500;

export function setupComfy({ $, api, onImported, getProject }) {
  const select = $("comfyCheckpoint");
  const refresh = $("comfyRefresh");
  const launch = $("comfyLaunch");
  const generate = $("comfyGenerate");
  const steps = $("comfySteps");
  const status = $("comfyStatus");
  const badge = $("comfyBadge");
  const brief = $("productionBrief");
  let busy = false;
  let launching = false;
  let reachable = false;
  let stepsTouched = false;

  function controls() {
    select.disabled = busy || launching;
    steps.disabled = busy || launching;
    refresh.disabled = busy || launching;
    launch.disabled = busy || launching;
    launch.hidden = reachable || launch.dataset.available !== "true";
    generate.disabled = busy || launching || !reachable || !select.value
      || brief.value.trim().length < 5;
  }

  function setBadge(state, label) {
    badge.className = `badge ${state}`;
    badge.textContent = label;
  }

  function show(report) {
    reachable = Boolean(report?.reachable);
    setBadge(reachable ? "ok" : "warn", reachable ? "ONLINE" : "OFFLINE");
    launch.dataset.available = report?.desktop_launch ? "true" : "false";
    const checkpoints = report?.checkpoints ?? [];
    const current = select.value;
    select.replaceChildren(
      new Option(checkpoints.length ? "Select a checkpoint" : "No checkpoint installed", ""),
      ...checkpoints.map((name) => new Option(name, name)),
    );
    if (checkpoints.includes(current)) select.value = current;
    if (!select.value && checkpoints.length === 1) select.value = checkpoints[0];
    if (!stepsTouched && String(report?.device || "").toLowerCase().includes("cpu") && Number(steps.value) > 8) {
      steps.value = "8";
    }
    const details = [];
    if (report?.reachable) {
      if (report.version) details.push(`ComfyUI ${report.version}`);
      if (report.device) details.push(report.device);
      const { running, pending } = report.queue ?? {};
      if (running || pending) details.push(`queue ${running ?? 0}/${pending ?? 0}`);
    }
    let message = report?.hint || "ComfyUI was not checked.";
    if (report?.reachable && checkpoints.length === 0 && report.models_dir) {
      message = `${message} Models folder: ${report.models_dir}`;
    }
    if (details.length) message = `${details.join(" · ")}. ${message}`;
    status.textContent = message;
    controls();
    document.dispatchEvent(new CustomEvent("comfy-status", { detail: report }));
  }

  async function refreshStatus(silent = false) {
    if (busy || launching) return;
    if (!silent) {
      refresh.disabled = true;
      status.textContent = "Checking local ComfyUI…";
    }
    try {
      const { comfy } = await api("/api/studio/comfy/status");
      show(comfy);
    } catch (error) {
      reachable = false;
      launch.dataset.available = "false";
      select.replaceChildren(new Option("ComfyUI unavailable", ""));
      setBadge("warn", "OFFLINE");
      status.textContent = `ComfyUI status unavailable · ${error.message}`;
      document.dispatchEvent(new CustomEvent("comfy-status", { detail: { reachable: false } }));
    } finally {
      controls();
    }
  }

  async function pollJob(job) {
    const started = Date.now();
    let current = job;
    while (current.phase !== "done" && current.phase !== "failed") {
      await new Promise((resolve) => setTimeout(resolve, POLL_MS));
      const response = await api(`/api/studio/comfy/jobs/${encodeURIComponent(current.id)}`);
      current = response.job;
      const seconds = Math.round((Date.now() - started) / 1000);
      if (current.phase === "failed") break;
      status.textContent = current.phase === "queued" || current.stage === "queued"
        ? `Queued in ComfyUI · ${seconds} s`
        : `ComfyUI is rendering ${current.width}×${current.height} at ${current.steps} steps · ${seconds} s`;
    }
    return current;
  }

  async function generateImage() {
    if (generate.disabled || busy) return;
    const prompt = brief.value.trim();
    if (prompt.length < 5) {
      status.textContent = "Enter a production brief before generating an image.";
      return;
    }
    if (prompt.length > 2000) {
      status.textContent = "ComfyUI image prompts are limited to 2,000 characters.";
      return;
    }
    busy = true;
    controls();
    status.textContent = "Sending the prompt to local ComfyUI…";
    const project = getProject?.();
    try {
      const { job } = await api("/api/studio/comfy/jobs", {
        method: "POST",
        body: JSON.stringify({
          prompt,
          checkpoint: select.value,
          steps: Number(steps.value) || 20,
          width: project?.width || 512,
          height: project?.height || 512,
        }),
      });
      const finished = await pollJob(job);
      if (finished.phase === "failed") throw new Error(finished.error || "ComfyUI generation failed.");
      await onImported();
      status.textContent = `Image imported: ${finished.asset.name} · ${finished.elapsed_s} s.`;
    } catch (error) {
      status.textContent = `ComfyUI image unavailable · ${error.message}`;
    } finally {
      busy = false;
      controls();
    }
  }

  refresh.addEventListener("click", () => void refreshStatus());
  select.addEventListener("change", controls);
  steps.addEventListener("input", () => {
    stepsTouched = true;
    controls();
  });
  brief.addEventListener("input", controls);
  generate.addEventListener("click", () => void generateImage());
  launch.addEventListener("click", async () => {
    if (launching) return;
    launching = true;
    controls();
    status.textContent = "Starting ComfyUI Desktop…";
    try {
      const { comfy } = await api("/api/studio/comfy/launch", {
        method: "POST", body: "{}",
      });
      show(comfy);
    } catch (error) {
      status.textContent = `ComfyUI could not be started · ${error.message}`;
    } finally {
      launching = false;
      controls();
    }
  });

  void refreshStatus(true);
}
