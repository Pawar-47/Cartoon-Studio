(function () {
  "use strict";
  const path = window.location.pathname;
  const title = document.getElementById("page-title");
  const projectSelect = document.getElementById("project-select");
  const status = document.getElementById("resource-status");
  const list = document.getElementById("resource-list");

  const titles = {
    "/ai-resource-manager": "AI Resource Manager",
    "/assets": "Asset Library",
    "/animation": "Animation Library",
    "/voice": "Voice Studio",
    "/settings": "Settings"
  };
  title.textContent = titles[path] || "Studio Resources";

  function card(titleText, details) {
    const cardNode = document.createElement("div");
    cardNode.className = "production-scene";
    const heading = document.createElement("strong");
    heading.textContent = titleText;
    const detail = document.createElement("span");
    detail.textContent = details;
    cardNode.append(heading, detail);
    list.append(cardNode);
  }

  async function loadProjects() {
    const response = await fetch("/api/projects");
    if (!response.ok) throw new Error("Could not load projects.");
    const projects = await response.json();
    projectSelect.replaceChildren(
      new Option("Choose a project…", ""),
      ...projects.map((project) => new Option(project.name, project.id))
    );
  }

  async function loadResource() {
    list.replaceChildren();
    status.textContent = "";
    try {
      if (path === "/ai-resource-manager") {
        const response = await fetch("/api/ai/providers");
        if (!response.ok) throw new Error("Could not load provider status.");
        const data = await response.json();
        status.textContent = data.policy;
        data.providers.forEach((provider) =>
          card(
            provider.name,
            `${provider.status} · ${provider.official_api ? "official API documented" : "manual handoff"} · ${provider.automation}`
          )
        );
      } else if (path === "/animation") {
        const response = await fetch("/api/story-catalog");
        if (!response.ok) throw new Error("Could not load animation catalog.");
        const data = await response.json();
        (data.actions || []).forEach((action) =>
          card(action.id, `${action.label} · ${action.clip_name || "licensed clip optional"}`)
        );
      } else if (path === "/voice") {
        const response = await fetch("/api/diagnostics");
        if (!response.ok) throw new Error("Could not load voice status.");
        const data = await response.json();
        card(
          data.voice?.available ? "Piper Urdu voice ready" : "Piper Urdu voice unavailable",
          (data.voice?.voices || []).join(", ") || "No pinned voice catalog loaded"
        );
        if (data.voice?.error) status.textContent = data.voice.error;
      } else if (path === "/assets") {
        const projectId = projectSelect.value;
        if (!projectId) {
          status.textContent = "Choose a project to list its character and world assets.";
          return;
        }
        const [characters, worlds] = await Promise.all([
          fetch(`/api/projects/${encodeURIComponent(projectId)}/character-assets`),
          fetch(`/api/projects/${encodeURIComponent(projectId)}/worlds`)
        ]);
        if (!characters.ok || !worlds.ok) throw new Error("Could not load project assets.");
        const characterData = await characters.json();
        const worldData = await worlds.json();
        characterData.forEach((asset) =>
          card(asset.original_filename, `Character asset · ${asset.rig_ready ? "rig-ready" : "not rig-ready"}`)
        );
        worldData.forEach((world) =>
          card(world.name, `World · ${world.theme} · ${world.objects?.length || 0} objects`)
        );
      } else if (path === "/settings") {
        const response = await fetch("/api/quality-presets");
        if (!response.ok) throw new Error("Could not load settings.");
        const presets = await response.json();
        presets.forEach((preset) =>
          card(preset.label, `${preset.width}×${preset.height} · ${preset.fps} fps${preset.default ? " · default" : ""}`)
        );
      }
    } catch (error) {
      status.textContent = error.message;
    }
  }

  projectSelect.addEventListener("change", loadResource);
  loadProjects()
    .then(loadResource)
    .catch((error) => {
      status.textContent = error.message;
    });
})();
