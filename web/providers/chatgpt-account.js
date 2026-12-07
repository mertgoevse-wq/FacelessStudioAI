const $ = (id) => document.getElementById(id);
const login = $("chatgpt-login");
const accountChoice = $("chatgpt-account-choice");
const cancel = $("chatgpt-cancel");
const models = $("chatgpt-models");
const logout = $("chatgpt-logout");
const modelList = $("chatgpt-model-list");
const planTest = $("chatgpt-plan-test");
const planModel = $("chatgpt-plan-model");
const planRun = $("chatgpt-plan-run");
let actionPending = false;
let awaiting = false;
let activeId = null;
let statusTimer;

async function request(action, body) {
  const options = body === undefined ? { cache: "no-store" } : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch(`/api/chatgpt/${action}`, options);
  const result = await response.json();
  if (!response.ok) {
    throw new Error(typeof result.detail === "string" ? result.detail : `HTTP ${response.status}`);
  }
  return result;
}

function showNotice(message) {
  const notice = $("chatgpt-notice");
  notice.textContent = message;
  notice.hidden = !message;
}

function clearModels() {
  modelList.replaceChildren();
  modelList.hidden = true;
  planTest.hidden = true;
  planModel.replaceChildren();
}

function setControls() {
  login.disabled = actionPending || awaiting;
  cancel.hidden = !awaiting;
  cancel.disabled = actionPending;
  accountChoice.disabled = actionPending || awaiting;
}

async function loadStatus() {
  clearTimeout(statusTimer);
  const status = $("chatgpt-status");
  try {
    const result = await request("account");
    const active = result.active;
    awaiting = result.login_status === "awaiting";
    if (activeId !== (active?.id ?? null)) {
      activeId = active?.id ?? null;
      clearModels();
      showNotice("");
    }

    const nextOptions = [
      new Option("Neues Konto verbinden", ""),
      ...result.accounts.map((account) => new Option(account.label, account.id)),
    ];
    const selected = accountChoice.value || activeId;
    accountChoice.replaceChildren(...nextOptions);
    accountChoice.value = nextOptions.some((option) => option.value === selected) ? selected : "";
    $("chatgpt-registrations").hidden = !result.accounts.length;
    $("chatgpt-account-actions").hidden = !active;
    models.hidden = !active?.plan_permission;
    const connected = active
      ? `${active.label} · ${active.plan_permission ? "ChatGPT-Plan-Nutzung freigegeben" : "Identität bestätigt"}`
      : "Kein ChatGPT-Konto verbunden.";
    const messages = {
      awaiting: "Die Anmeldung wartet auf deine Freigabe im Systembrowser.",
      denied: "Die Anmeldung wurde bei OpenAI nicht freigegeben.",
      failed: "Die Anmeldung konnte nicht bestätigt werden. Starte sie erneut.",
      expired: "Der Anmeldeversuch ist abgelaufen. Starte ihn erneut.",
      cancelled: "Anmeldung abgebrochen.",
    };
    status.textContent = messages[result.login_status]
      ? `${messages[result.login_status]} ${connected}`
      : connected;
  } catch (error) {
    status.textContent = `Kontostatus nicht verfügbar · ${error.message}`;
  } finally {
    setControls();
    if (awaiting) statusTimer = setTimeout(loadStatus, 1500);
  }
}

login.addEventListener("click", async () => {
  actionPending = true;
  setControls();
  try {
    await request("login", { account_id: accountChoice.value || null });
    await loadStatus();
  } catch (error) {
    $("chatgpt-status").textContent = error.message;
  } finally {
    actionPending = false;
    setControls();
  }
});

cancel.addEventListener("click", async () => {
  actionPending = true;
  setControls();
  try {
    await request("cancel", {});
    await loadStatus();
  } catch (error) {
    $("chatgpt-status").textContent = error.message;
  } finally {
    actionPending = false;
    setControls();
  }
});

models.addEventListener("click", async () => {
  const requestedFor = activeId;
  models.disabled = true;
  clearModels();
  showNotice("Modellliste wird geladen …");
  try {
    const result = await request("models", {});
    if (activeId !== requestedFor) return;
    for (const model of result.models) {
      const item = document.createElement("li");
      item.textContent = model.display_name;
      modelList.append(item);
    }
    modelList.hidden = !result.models.length;
    planModel.replaceChildren(...result.models.map((model) => new Option(model.display_name, model.slug)));
    planTest.hidden = !result.models.length;
    showNotice(result.models.length ? "" : "Dieses Konto meldet keine sichtbaren Modelle.");
  } catch (error) {
    if (activeId === requestedFor) showNotice(error.message);
  } finally {
    models.disabled = false;
  }
});

planRun.addEventListener("click", async () => {
  const requestedFor = activeId;
  if (!requestedFor || !planModel.value) return;
  planRun.disabled = true;
  showNotice("Eine Anfrage über dein ChatGPT-Plan-Kontingent läuft …");
  try {
    const result = await request("prompt", { model: planModel.value, prompt: "Reply with only the word PONG." });
    if (activeId !== requestedFor) return;
    showNotice(`${result.model} · ${result.latency_ms} ms · Antwort: ${result.text}`);
  } catch (error) {
    if (activeId === requestedFor) showNotice(error.message);
  } finally {
    planRun.disabled = false;
  }
});

logout.addEventListener("click", async () => {
  logout.disabled = true;
  try {
    const result = await request("logout", {});
    await loadStatus();
    if (!result.revoked) {
      $("chatgpt-status").textContent = "Lokal abgemeldet. Prüfe den App-Zugriff in den ChatGPT-Einstellungen.";
    }
  } catch (error) {
    showNotice(error.message);
  } finally {
    logout.disabled = false;
  }
});

void loadStatus();
