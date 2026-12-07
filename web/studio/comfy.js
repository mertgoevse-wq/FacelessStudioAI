export function setupComfy({ $, api, onImported }) {
  const select = $("comfyCheckpoint"), refresh = $("comfyRefresh"), generate = $("comfyGenerate");
  const status = $("comfyStatus"), brief = $("productionBrief");
  let busy = false;
  function controls() { refresh.disabled = busy; generate.disabled = busy || !select.value || brief.value.trim().length < 5; }
  select.addEventListener("change", controls);
  brief.addEventListener("input", controls);
  refresh.addEventListener("click", async () => {
    busy = true; controls(); status.textContent = "Checking local ComfyUI…";
    try {
      const { checkpoints } = await api("/api/studio/comfy/checkpoints");
      select.replaceChildren(new Option("Select a checkpoint", ""), ...checkpoints.map(name => new Option(name, name)));
      status.textContent = checkpoints.length ? `${checkpoints.length} local checkpoint(s) found.` : "No local checkpoints found in ComfyUI.";
    } catch (error) { select.replaceChildren(new Option("ComfyUI unavailable", "")); status.textContent = error.message; }
    finally { busy = false; controls(); }
  });
  generate.addEventListener("click", async () => {
    if (brief.value.trim().length > 2000) {
      status.textContent = "ComfyUI image prompts are limited to 2,000 characters.";
      return;
    }
    busy = true; controls(); status.textContent = "Generating locally; this can take several minutes…";
    try {
      const result = await api("/api/studio/comfy/image", {method: "POST", body: JSON.stringify({prompt: brief.value.trim(), checkpoint: select.value})});
      await onImported(); status.textContent = `Image imported: ${result.asset.name}`;
    } catch (error) { status.textContent = error.message; }
    finally { busy = false; controls(); }
  });
}
