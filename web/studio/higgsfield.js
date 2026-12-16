/* Open-Higgsfield bridge: one prompt bar between the Studio brief and Flow. */

const POLL_MS = 2000;
const POLL_LIMIT_MS = 10 * 60 * 1000;

function button(label, kind) {
  const node = document.createElement("button");
  node.type = "button";
  node.className = `btn small${kind ? ` ${kind}` : ""}`;
  node.textContent = label;
  return node;
}

export function setupHiggsfield({ $, api, getBrief, onImported }) {
  const model = $("higgsfieldModel");
  const recipe = $("higgsfieldRecipe");
  const seconds = $("higgsfieldSeconds");
  const prompt = $("higgsfieldPrompt");
  const planButton = $("higgsfieldPlan");
  const flowButton = $("higgsfieldFlow");
  const stillButton = $("higgsfieldStill");
  const status = $("higgsfieldStatus");
  const badge = $("higgsfieldBadge");
  const approvals = $("higgsfieldApprovals");
  let catalog = null;
  let planned = null;
  let busy = false;
  let pollTimer = null;
  let pollStarted = 0;

  function setStatus(text) {
    status.textContent = text;
  }

  function setBadge(kind, text) {
    badge.className = `badge ${kind}`;
    badge.textContent = text;
  }

  function selected() {
    return catalog?.models?.find((item) => item.id === model.value) || null;
  }

  function controls() {
    const brief = getBrief().trim();
    const entry = selected();
    planButton.disabled = busy || !brief;
    flowButton.disabled = busy || !planned || planned.model?.route !== "flow";
    stillButton.disabled = busy || !planned || planned.model?.kind !== "image";
    model.disabled = busy;
    recipe.disabled = busy;
    seconds.disabled = busy;
    if (entry) {
      const state = entry.available ? "ready" : "blocked";
      setBadge(entry.available ? "ok" : "warn", entry.available ? "READY" : "BLOCKED");
      if (!planned) {
        setStatus(`${entry.label} · ${state}. ${entry.note}`);
      }
    }
  }

  function fillModels() {
    const groups = [
      ["Video · Flow and OmniRoute", catalog.models.filter((item) => item.kind === "video")],
      ["Still · Pollinations and OmniRoute", catalog.models.filter((item) => item.kind === "image")],
    ];
    model.replaceChildren();
    for (const [label, entries] of groups) {
      if (!entries.length) continue;
      const group = document.createElement("optgroup");
      group.label = label;
      for (const entry of entries) {
        const option = new Option(
          `${entry.label}${entry.available ? "" : " · blocked"}`,
          entry.id,
        );
        option.disabled = entry.provider === "omniroute" && !entry.available;
        group.append(option);
      }
      model.append(group);
    }
    if (!model.value) {
      const first = catalog.models.find((item) => item.available);
      if (first) model.value = first.id;
    }
  }

  async function loadCatalog() {
    try {
      catalog = await api("/api/studio/higgsfield/catalog");
      fillModels();
      const usable = catalog.models.filter((item) => item.available).length;
      setBadge(usable ? "ok" : "warn", usable ? "READY" : "SETUP");
      setStatus(
        `${usable} usable models. One prompt compiles to Flow, Pollinations or an OmniRoute media model.`,
      );
    } catch (error) {
      setBadge("warn", "OFFLINE");
      setStatus(`Open-Higgsfield catalog unavailable · ${error.message}`);
    }
    controls();
  }

  function payload() {
    return {
      prompt: getBrief().trim(),
      model: model.value,
      recipe: recipe.value,
      width: 1080,
      height: 1920,
      seconds: Number(seconds.value) || 8,
      look: "noir-stage",
    };
  }

  async function planShot() {
    const body = payload();
    if (body.prompt.length < 5) {
      setStatus("Enter a production brief first.");
      return;
    }
    busy = true;
    planned = null;
    controls();
    setStatus("Compiling the Open-Higgsfield shot…");
    try {
      const response = await api("/api/studio/higgsfield/plan", {
        method: "POST",
        body: JSON.stringify(body),
      });
      planned = response.plan;
      prompt.value = planned.prompt;
      setStatus(
        `${planned.model.label} · ${planned.route.provider} · ${planned.recipe_label} · ` +
        `${planned.settings.aspect} · ${planned.settings.seconds} s. ${planned.route.note}`,
      );
    } catch (error) {
      setStatus(`Plan failed · ${error.message}`);
    } finally {
      busy = false;
      controls();
    }
  }

  async function sendToFlow() {
    if (!planned) return;
    busy = true;
    controls();
    setStatus("Starting the signed-in Flow browser and typing the prompt…");
    try {
      const response = await api("/api/studio/higgsfield/flow", {
        method: "POST",
        body: JSON.stringify({ ...payload(), headless: true }),
      });
      planned = response.plan;
      prompt.value = planned.prompt;
      setStatus(
        "Flow is open. The agent waits for the credit approval below, then presses Enter.",
      );
      startPolling();
    } catch (error) {
      setStatus(`Flow route failed · ${error.message}`);
    } finally {
      busy = false;
      controls();
    }
  }

  async function generateStill() {
    if (!planned) return;
    busy = true;
    controls();
    setStatus("Generating the still through the selected free route…");
    try {
      const response = await api("/api/studio/higgsfield/generate", {
        method: "POST",
        body: JSON.stringify(payload()),
      });
      await onImported?.();
      setStatus(
        `Imported ${response.asset.name} · ${response.asset.duration_s} s · ` +
        `${response.media.width}×${response.media.height}. ${response.note}`,
      );
    } catch (error) {
      setStatus(`Still failed · ${error.message}`);
    } finally {
      busy = false;
      controls();
    }
  }

  function renderApprovals(session) {
    approvals.replaceChildren();
    const pending = session?.pending || [];
    if (!pending.length) {
      approvals.hidden = true;
      return;
    }
    approvals.hidden = false;
    for (const item of pending) {
      const row = document.createElement("div");
      row.className = "higgsfield-approval";
      const text = document.createElement("p");
      text.className = "crew-note";
      text.textContent = item.caption;
      const approve = button("Approve Flow credits", "accent");
      const deny = button("Deny");
      approve.addEventListener("click", () => void resolve(item.id, true));
      deny.addEventListener("click", () => void resolve(item.id, false));
      row.append(text, approve, deny);
      approvals.append(row);
    }
  }

  async function resolve(id, approve) {
    try {
      const response = await api("/api/studio/agent/session/approval", {
        method: "POST",
        body: JSON.stringify({ id, approve }),
      });
      renderApprovals(response.session);
      setStatus(
        approve
          ? "Approved. The agent is starting the Flow generation."
          : "Denied. Flow did not start a generation.",
      );
    } catch (error) {
      setStatus(`Approval failed · ${error.message}`);
    }
  }

  async function pollSession() {
    if (Date.now() - pollStarted > POLL_LIMIT_MS) {
      clearInterval(pollTimer);
      pollTimer = null;
      return;
    }
    try {
      const { session } = await api("/api/studio/agent/session");
      renderApprovals(session);
      const events = session.events || [];
      const last = events[events.length - 1];
      if (last?.caption) setStatus(last.caption);
      if (session.pending?.length) {
        setStatus(`${session.pending.length} Flow approval waiting. Check the card below.`);
      }
      if (!session.running && !session.pending?.length) {
        clearInterval(pollTimer);
        pollTimer = null;
      }
    } catch {
      // A stopped browser is not an error for the panel.
    }
  }

  function startPolling() {
    clearInterval(pollTimer);
    pollStarted = Date.now();
    pollTimer = setInterval(() => void pollSession(), POLL_MS);
    void pollSession();
  }

  planButton.addEventListener("click", () => void planShot());
  flowButton.addEventListener("click", () => void sendToFlow());
  stillButton.addEventListener("click", () => void generateStill());
  model.addEventListener("change", () => {
    planned = null;
    prompt.value = "";
    controls();
  });
  recipe.addEventListener("change", () => {
    planned = null;
    prompt.value = "";
    controls();
  });
  seconds.addEventListener("change", () => {
    planned = null;
    prompt.value = "";
    controls();
  });
  $("productionBrief").addEventListener("input", controls);

  void loadCatalog();
}
