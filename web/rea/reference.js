const field = document.getElementById("reference-asset");
const start = document.getElementById("reference-start");
const status = document.getElementById("reference-status");
const result = document.getElementById("reference-result");
const upload = document.getElementById("reference-upload");
let videos = [];
let renders = [];
let ready = false;
let generation = 0;
let timer;

function node(tag, value = "", className = "") {
  const element = document.createElement(tag);
  element.textContent = value;
  element.className = className;
  return element;
}

async function request(path, options) {
  const response = await fetch(path, options);
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.detail || payload.error || `HTTP ${response.status}`);
  return payload;
}

function endpoint(id) { return `/api/rea/references/${encodeURIComponent(id)}`; }

function inspect(label, value) {
  const details = node("details");
  details.append(node("summary", label), node("pre", JSON.stringify(value, null, 2)));
  return details;
}

function player(url, name) {
  const figure = node("figure");
  const video = document.createElement("video");
  video.controls = true;
  video.preload = "auto";
  video.src = url;
  figure.append(node("figcaption", name), video);
  return { figure, video };
}

function render(reference) {
  result.replaceChildren();
  const base = `${endpoint(reference.asset.asset_id)}/files/`;
  const source = player(reference.asset.url, "Original");
  if (reference.shots[0]) source.video.poster = base + reference.shots[0].assets.first_frame;
  const comparison = node("div", "", "reference-comparison");
  comparison.append(source.figure);

  const model = document.createElement("select");
  model.append(new Option("Kein Vergleich", ""));
  const media = node("optgroup");
  media.label = "Mediathek";
  media.append(...videos.filter((item) => item.asset_id !== reference.asset.asset_id)
    .map((asset) => new Option(asset.name, asset.asset_id)));
  if (media.children.length) model.append(media);
  const exports = node("optgroup");
  exports.label = "Gerenderte Sequenzen";
  exports.append(...renders.map((render) => new Option(render.name, render.id)));
  if (exports.children.length) model.append(exports);
  const comparisonLabel = node("label", "Mit eigenem Video vergleichen");
  comparisonLabel.append(model);
  if (model.options.length > 1) result.append(comparisonLabel);
  function showComparison() {
    if (comparison.lastElementChild !== source.figure) comparison.lastElementChild.remove();
    const asset = videos.find((item) => item.asset_id === model.value) ?? renders.find((item) => item.id === model.value);
    if (asset) comparison.append(player(asset.url, "Vergleich").figure);
  }
  model.addEventListener("change", showComparison);
  const requestedRender = new URLSearchParams(location.search).get("render");
  if (renders.some((item) => item.id === requestedRender)) {
    model.value = requestedRender;
    showComparison();
  }
  result.append(comparison);
  const timebar = node("div", "", "timeline");
  const keyframes = node("div", "", "shots");
  const inspector = node("div", "", "panel");
  function show(shot, seek) {
    for (const card of keyframes.children) card.setAttribute("aria-pressed", String(card.dataset.shot === shot.id));
    inspector.replaceChildren(
      node("h3", `Einstellung ${shot.index} · ${shot.start}–${shot.end} s`),
      node("p", `Heuristische Einordnung · ${shot.base.label_zh || shot.base.label} · ${Math.round(shot.base.confidence * 100)} %`),
      inspect("Kamera, Licht, Farbe und Schnitt", shot.aspects),
      inspect("Bewegung", shot.motion),
    );
    if (seek) source.video.currentTime = shot.start;
  }
  for (const shot of reference.shots) {
    const caption = `Einstellung ${shot.index} bei ${shot.start} Sekunden`;
    const marker = node("button", String(shot.index), "shot");
    marker.style.flex = String(Math.max(shot.duration, 0.1));
    marker.setAttribute("aria-label", caption);
    marker.addEventListener("click", () => show(shot, true));
    timebar.append(marker);
    const card = node("button", "", "shot-card");
    card.dataset.shot = shot.id;
    const image = document.createElement("img");
    image.alt = "";
    image.loading = "lazy";
    image.src = base + shot.assets.first_frame;
    card.append(image, node("div", `#${shot.index} · ${shot.start} s`));
    card.setAttribute("aria-label", `Keyframe · ${caption}`);
    card.addEventListener("click", () => show(shot, true));
    keyframes.append(card);
  }
  if (reference.shots.length) show(reference.shots[0], false);
  result.append(timebar, keyframes, inspector);

  const tools = node("div", "", "reference-workflow");
  for (const [filename, label] of [
    ["report.html", "REA-Bericht öffnen"], ["VIDEO.md", "Geprüfte VIDEO.md"], ["reference.zip", "VIDEO.md-Paket laden"],
  ]) {
    const link = node("a", label);
    link.href = base + filename;
    link.target = "_blank";
    link.rel = "noopener";
    tools.append(link);
  }
  const sheet = document.createElement("img");
  sheet.src = base + "storyboard.jpg";
  sheet.alt = "Kontaktbogen der Referenz";
  sheet.className = "reference-sheet";
  sheet.loading = "lazy";
  result.append(tools, sheet, inspect("Schnittprofil und Einordnung", reference.summary),
    inspect("Audioanalyse", reference.audio), inspect("Rekonstruktionsplan", reference.production_plan));
  const adaptation = node("div", "", "panel");
  adaptation.append(node("h3", "Eigenen Entwurf vorbereiten"));
  const label = node("label", "Was soll sich ändern?");
  const changes = document.createElement("textarea");
  changes.maxLength = 1800;
  changes.rows = 3;
  changes.placeholder = "Eigenes Produkt, andere Figuren, neue Musik oder ein anderes Thema";
  label.append(changes);
  const draft = node("button", "Im Studio weiterarbeiten");
  draft.disabled = true;
  changes.addEventListener("input", () => { draft.disabled = !changes.value.trim(); });
  draft.addEventListener("click", () => {
    const rhythm = reference.shots.slice(0, 20).map((shot) => `${shot.duration} s`).join(", ");
    const brief = [
      changes.value.trim(),
      `Referenzprofil: ${reference.shots.length} Einstellungen, ${reference.summary.duration} Sekunden. Schnittfolge: ${rhythm}.`,
      "Entwickle ein eigenständiges Video. Nutze das Schnittprofil als Orientierung und schlage eigene Bilder, Szenen und Ton vor.",
    ].join("\n\n");
    sessionStorage.setItem("faceless.rea.brief", brief);
    location.href = "/studio/?from=rea";
  });
  adaptation.append(label, draft);
  result.append(adaptation);
}

async function refresh(submit = false) {
  clearTimeout(timer);
  const serial = ++generation;
  const id = field.value;
  start.disabled = true;
  if (!id) return;
  if (submit) status.textContent = "Starte lokale Analyse …";
  try {
    const state = await request(endpoint(id), submit ? {
      method: "POST", headers: { "Content-Type": "application/json" }, body: "{}",
    } : undefined);
    if (serial !== generation) return;
    if (state.status === "ready" && state.reference) {
      render(state.reference);
      status.textContent = `${state.reference.shots.length} Einstellungen · VIDEO.md validiert · rea-video ${state.reference.commit.slice(0, 7)}`;
    } else if (state.status === "running" || state.status === "ready") {
      status.textContent = "rea-video analysiert das Video lokal …";
      timer = setTimeout(refresh, 1200);
    } else {
      status.textContent = state.error || (ready ? "Bereit für die lokale Analyse." : "Die Offline-Engine ist nicht verfügbar.");
      start.disabled = !ready;
    }
  } catch (error) {
    if (serial !== generation) return;
    status.textContent = error.message;
    start.disabled = !ready;
  }
}

field.addEventListener("change", () => { result.replaceChildren(); void refresh(); });
upload.addEventListener("change", async () => {
  const file = upload.files[0];
  if (!file) return;
  clearTimeout(timer);
  ++generation;
  upload.disabled = true;
  start.disabled = true;
  status.textContent = "Importiere Video in die Studio-Mediathek …";
  try {
    const data = await request(`/api/studio/assets?filename=${encodeURIComponent(file.name)}`, {
      method: "POST", headers: { "Content-Type": file.type || "application/octet-stream" }, body: file,
    });
    if (data.asset.kind !== "video") throw new Error("Die Datei enthält kein unterstütztes Video.");
    videos.unshift(data.asset);
    field.append(new Option(data.asset.name, data.asset.asset_id));
    field.value = data.asset.asset_id;
    result.replaceChildren();
    await refresh();
  } catch (error) {
    status.textContent = error.message;
    start.disabled = !ready || !field.value;
  } finally {
    upload.disabled = false;
    upload.value = "";
  }
});
document.getElementById("reference-form").addEventListener("submit", (event) => {
  event.preventDefault();
  void refresh(true);
});

try {
  const [library, engine, previews] = await Promise.all([
    request("/api/studio/assets"),
    request("/api/rea/reference-engine"),
    request("/api/studio/render-previews").catch(() => ({ renders: [] })),
  ]);
  renders = previews.renders;
  videos = library.assets.filter((asset) => asset.kind === "video");
  ready = engine.available;
  field.append(...videos.map((asset) => new Option(asset.name, asset.asset_id)));
  const requested = new URLSearchParams(location.search).get("asset");
  if (videos.some((asset) => asset.asset_id === requested)) field.value = requested;
  if (videos.length) await refresh();
  else status.textContent = "Importiere zuerst ein Video in die Studio-Mediathek.";
  if (!ready) status.textContent = engine.reason;
} catch (error) {
  status.textContent = error.message;
}
