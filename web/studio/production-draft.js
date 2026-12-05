const ACTIVE = new Set(["queued", "running", "cancelling"]);
const ROLE_LABELS = {
  writer: "Script",
  researcher: "Audience & references",
  cinematographer: "Shot plan",
  sound: "Sound & music",
  qa: "Editorial review",
};

export function createProductionDraft({ $, api, el }) {
  const form = $("productionDraftForm");
  const brief = $("productionBrief");
  const start = $("draftStart");
  const cancel = $("draftCancel");
  const parallel = $("draftParallel");
  const flow = $("draftFlow");
  const results = $("draftResults");
  const status = $("draftStatus");
  let projectId = null;
  let draft = null;
  let actionInFlight = false;
  let request = null;
  let timer = null;

  function endpoint(id) {
    return `/api/studio/projects/${encodeURIComponent(id)}/production-draft`;
  }

  function controls() {
    const active = ACTIVE.has(draft?.status);
    start.disabled = !projectId || active || actionInFlight;
    brief.disabled = !projectId || active;
    cancel.hidden = !active;
    cancel.disabled = actionInFlight || draft?.status === "cancelling";
    if (flow) flow.disabled = !projectId || actionInFlight;
  }

  function render(next) {
    const previous = draft;
    draft = next;
    const messages = {
      queued: "Draft is queued.",
      running: `${ROLE_LABELS[draft?.current_role] ?? "Draft"} in progress.`,
      cancelling: "Stop requested. The current provider request may finish.",
      cancelled: "Draft stopped.",
      done: "Script, research, shot plan, sound and editorial review ready.",
      failed: draft?.error || "The studio could not complete this draft.",
    };
    const message = draft ? messages[draft.status] : "No production draft yet.";
    if (status.textContent !== message) status.textContent = message;
    if (!previous || previous.id !== draft?.id || previous.results.length !== draft?.results.length) {
      const open = new Set(Array.from(results.querySelectorAll("details[open]"), (node) => node.dataset.role));
      results.replaceChildren(...(draft?.results ?? []).map((item) => {
        const detail = el("details", "draft-result");
        detail.dataset.role = item.role;
        detail.open = previous?.id !== draft.id || open.has(item.role)
          || !previous?.results.some((existing) => existing.role === item.role);
        const model = item.resolved_model || item.model_id;
        detail.append(
          el("summary", null, ROLE_LABELS[item.role]),
          el("p", "mono dim", `${item.provider_id} · ${model}`),
          el("p", null, item.text),
        );
        return detail;
      }));
    }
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
    const text = brief.value.trim();
    if (text.length < 5) {
      status.textContent = "Enter a production brief before preparing a Flow handoff.";
      return;
    }
    actionInFlight = true;
    controls();
    const tab = window.open("about:blank", "_blank");
    try {
      const response = await api("/api/studio/google-flow/handoff", {
        method: "POST",
        body: JSON.stringify({ brief: text }),
      });
      const copied = await copyText(response.prompt);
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
    }
  }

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

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    void action("", { brief: brief.value.trim(), parallel: parallel?.checked !== false });
  });
  cancel.addEventListener("click", () => {
    if (draft) void action(`/${encodeURIComponent(draft.id)}/cancel`, {});
  });
  flow?.addEventListener("click", () => void handoffToFlow());
  $("tab-btn-draft").addEventListener("click", load);

  return {
    setProject(next) {
      if (projectId === next) return;
      projectId = next;
      request?.abort();
      request = null;
      brief.value = "";
      render(null);
      void load();
    },
  };
}
