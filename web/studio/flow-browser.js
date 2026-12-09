const STATUS_MS = 2500;
const SCREEN_MS = 2500;
const VIEW = { width: 1280, height: 800 };
const FLOW_URL = "https://labs.google/fx/tools/flow";

export function setupFlowBrowser({ $, api, onImported }) {
  const badge = $("flowBrowserBadge");
  const screen = $("flowBrowserScreen");
  const empty = $("flowBrowserEmpty");
  const url = $("flowBrowserUrl");
  const go = $("flowBrowserGo");
  const start = $("flowBrowserStart");
  const visible = $("flowBrowserVisible");
  const stop = $("flowBrowserStop");
  const importButton = $("flowBrowserImport");
  const text = $("flowBrowserText");
  const send = $("flowBrowserSend");
  const enter = $("flowBrowserEnter");
  const status = $("flowBrowserStatus");
  const downloads = $("flowBrowserDownloads");
  let running = false;
  let busy = false;
  let screenTimer = null;
  let statusTimer = null;
  let lastState = null;
  let clickPending = false;
  let screenLoading = false;

  function setBadge(state, label) {
    badge.className = `badge ${state}`;
    badge.textContent = label;
  }

  function controls() {
    const blocked = busy;
    start.disabled = blocked || running;
    stop.disabled = blocked || !running;
    go.disabled = blocked;
    send.disabled = blocked || !running;
    enter.disabled = blocked || !running;
    importButton.disabled = blocked;
    text.disabled = !running;
    visible.disabled = running;
  }

  function describe(state) {
    if (!state) return "Flow browser status is unknown.";
    if (state.error) return state.error;
    if (!state.running) return state.note || "Start the browser, sign in to Google, then generate in Flow.";
    const parts = [`${state.headless ? "Headless" : "Visible"} Chromium`];
    if (state.title) parts.push(state.title);
    if (state.url) parts.push(state.url);
    if (state.downloads?.length) parts.push(`${state.downloads.length} download(s)`);
    return parts.join(" · ");
  }

  function renderDownloads(state) {
    downloads.replaceChildren();
    for (const item of state?.downloads || []) {
      const row = document.createElement("li");
      const size = item.bytes ? ` · ${(item.bytes / 1024 / 1024).toFixed(1)} MB` : "";
      row.textContent = `${item.name}${size}`;
      downloads.append(row);
    }
  }

  function show(state) {
    lastState = state;
    running = Boolean(state?.running);
    if (running && state.url && document.activeElement !== url) url.value = state.url;
    setBadge(running ? "ok" : "warn", running ? "LIVE" : "OFFLINE");
    screen.hidden = !running;
    empty.hidden = running;
    status.textContent = describe(state);
    renderDownloads(state);
    controls();
  }

  async function refreshStatus() {
    try {
      const { browser } = await api("/api/studio/google-flow/browser/status");
      show(browser);
    } catch (error) {
      setBadge("warn", "OFFLINE");
      status.textContent = `Flow browser status unavailable · ${error.message}`;
    }
  }

  function refreshScreen() {
    if (!running || screenLoading) return;
    screenLoading = true;
    // Load off-DOM first. Replacing src while a slow screenshot is still
    // being written cancels the request and leaves a black frame.
    const next = new Image();
    next.onload = () => {
      screenLoading = false;
      if (running) screen.src = next.src;
    };
    next.onerror = () => {
      screenLoading = false;
    };
    next.src = `/api/studio/google-flow/browser/screenshot?t=${Date.now()}`;
  }

  function loop() {
    clearInterval(screenTimer);
    clearInterval(statusTimer);
    statusTimer = setInterval(() => void refreshStatus(), STATUS_MS);
    screenTimer = setInterval(() => void refreshScreen(), SCREEN_MS);
    if (running) void refreshScreen();
  }

  async function action(path, body = {}) {
    busy = true;
    controls();
    try {
      const { browser } = await api(path, { method: "POST", body: JSON.stringify(body) });
      show(browser);
    } finally {
      busy = false;
      controls();
    }
  }

  async function begin() {
    const target = url.value.trim() || FLOW_URL;
    status.textContent = "Starting Chromium…";
    try {
      await action("/api/studio/google-flow/browser/start", {
        headless: !visible.checked,
        url: target,
      });
      refreshScreen();
    } catch (error) {
      status.textContent = `Flow browser could not start · ${error.message}`;
      setBadge("warn", "OFFLINE");
    }
  }

  async function stopBrowser() {
    try {
      await action("/api/studio/google-flow/browser/close");
      screenLoading = false;
      screen.removeAttribute("src");
    } catch (error) {
      status.textContent = `Flow browser could not stop · ${error.message}`;
    }
  }

  async function navigate() {
    const target = url.value.trim();
    if (!target) return;
    try {
      await action("/api/studio/google-flow/browser/goto", { url: target });
      refreshScreen();
    } catch (error) {
      status.textContent = `Navigation rejected · ${error.message}`;
    }
  }

  async function click(event) {
    if (!running || clickPending) return;
    const rect = screen.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const x = Math.round(((event.clientX - rect.left) / rect.width) * VIEW.width);
    const y = Math.round(((event.clientY - rect.top) / rect.height) * VIEW.height);
    if (x < 0 || y < 0 || x > VIEW.width || y > VIEW.height) return;
    clickPending = true;
    try {
      await api("/api/studio/google-flow/browser/click", {
        method: "POST",
        body: JSON.stringify({ x, y }),
      });
      await new Promise((resolve) => setTimeout(resolve, 180));
      refreshScreen();
    } catch (error) {
      status.textContent = `Click failed · ${error.message}`;
    } finally {
      clickPending = false;
    }
  }

  async function typeIntoPage(value) {
    if (!running || !value) return;
    try {
      await api("/api/studio/google-flow/browser/type", {
        method: "POST",
        body: JSON.stringify({ text: value }),
      });
      refreshScreen();
    } catch (error) {
      status.textContent = `Typing failed · ${error.message}`;
    }
  }

  async function press(key) {
    if (!running) return;
    try {
      await api("/api/studio/google-flow/browser/key", {
        method: "POST",
        body: JSON.stringify({ key }),
      });
      refreshScreen();
    } catch (error) {
      status.textContent = `Key failed · ${error.message}`;
    }
  }

  async function importLatest() {
    busy = true;
    controls();
    status.textContent = "Importing the newest Flow download…";
    try {
      const result = await api("/api/studio/google-flow/browser/import", {
        method: "POST",
        body: "{}",
      });
      await onImported?.();
      status.textContent = `Imported ${result.asset.name} · ${result.asset.duration_s} s.`;
    } catch (error) {
      status.textContent = `Import failed · ${error.message}`;
    } finally {
      busy = false;
      controls();
    }
  }

  start.addEventListener("click", () => void begin());
  stop.addEventListener("click", () => void stopBrowser());
  go.addEventListener("click", () => void navigate());
  url.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      void navigate();
    }
  });
  screen.addEventListener("click", (event) => void click(event));
  screen.addEventListener("wheel", (event) => {
    if (!running) return;
    event.preventDefault();
    const dy = Math.round(event.deltaY);
    if (dy) {
      void api("/api/studio/google-flow/browser/scroll", {
        method: "POST",
        body: JSON.stringify({ dy }),
      }).catch(() => {});
    }
  }, { passive: false });
  send.addEventListener("click", async () => {
    const value = text.value;
    if (!value) return;
    await typeIntoPage(value);
    text.value = "";
  });
  text.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      const value = text.value;
      if (!value) return;
      text.value = "";
      void typeIntoPage(value);
    }
  });
  enter.addEventListener("click", () => void press("Enter"));
  importButton.addEventListener("click", () => void importLatest());
  document.addEventListener("flow-status", (event) => show(event.detail));

  void refreshStatus();
  loop();
}
