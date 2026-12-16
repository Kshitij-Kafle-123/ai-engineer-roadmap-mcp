"""Small same-origin browser client for exercising the MCP endpoint."""

HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>ArchitectMind MCP Tester</title>
  <style>
    :root { font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; color-scheme: light dark; }
    body { margin: 0; background: #0b1020; color: #e8ecf4; }
    main { width: min(1080px, calc(100% - 32px)); margin: 36px auto 64px; }
    h1, h2 { letter-spacing: -.025em; }
    h1 { margin-bottom: 8px; font-size: clamp(1.8rem, 4vw, 2.6rem); }
    h2 { margin-top: 0; font-size: 1.15rem; }
    p { color: #aab5ca; line-height: 1.55; }
    code { color: #b7d5ff; }
    .topline, .row { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
    .card { background: #131b2e; border: 1px solid #28344d; border-radius: 14px; padding: 20px; margin-top: 18px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr)); gap: 18px; }
    label { display: block; margin: 14px 0 6px; color: #c8d2e4; font-size: .92rem; }
    input, select, textarea { box-sizing: border-box; width: 100%; border: 1px solid #3a4966; border-radius: 8px; padding: 10px 12px; background: #0d1526; color: #f2f5fb; font: inherit; }
    textarea { min-height: 130px; resize: vertical; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: .86rem; }
    button { border: 0; border-radius: 8px; padding: 10px 16px; background: #78a9ff; color: #071225; font: inherit; font-weight: 700; cursor: pointer; }
    button:disabled { opacity: .5; cursor: wait; }
    .status { border: 1px solid #3a4966; border-radius: 999px; padding: 6px 10px; color: #c8d2e4; font-size: .85rem; white-space: nowrap; }
    .status[data-state="connected"] { color: #8ce0b1; border-color: #347c5b; }
    .status[data-state="error"] { color: #ffb2b2; border-color: #9b4d55; }
    .hint { font-size: .86rem; }
    pre { overflow: auto; max-height: 440px; padding: 14px; background: #080d18; border: 1px solid #28344d; border-radius: 8px; white-space: pre-wrap; overflow-wrap: anywhere; color: #d9e3f4; }
    details { margin-top: 10px; }
    summary { cursor: pointer; color: #aab5ca; }
    .hidden { display: none; }
    @media (max-width: 560px) { main { width: min(100% - 20px, 1080px); margin-top: 20px; } .card { padding: 15px; } }
  </style>
</head>
<body>
  <main>
    <header class="topline">
      <div>
        <h1>ArchitectMind MCP Tester</h1>
        <p>Connect to this server, inspect its tools and resources, and try prompts.</p>
      </div>
      <span id="status" class="status" data-state="disconnected" role="status">Disconnected</span>
    </header>

    <section class="card" aria-labelledby="connection-title">
      <h2 id="connection-title">Connection</h2>
      <form id="connect-form">
        <label for="token">Bearer token</label>
        <input id="token" type="password" autocomplete="off" spellcheck="false" placeholder="Paste the token from your hosting environment" required>
        <p class="hint">The token stays in this page’s memory and is sent only to this server’s <code>/mcp</code> endpoint. It is not saved to browser storage.</p>
        <button id="connect-button" type="submit">Connect</button>
      </form>
    </section>

    <div id="workspace" class="hidden">
      <div class="grid">
        <section class="card" aria-labelledby="tools-title">
          <h2 id="tools-title">Tools</h2>
          <label for="tool-select">Tool</label>
          <select id="tool-select"></select>
          <details><summary>Input schema</summary><pre id="tool-schema"></pre></details>
          <label for="tool-arguments">Arguments (JSON)</label>
          <textarea id="tool-arguments" spellcheck="false">{}</textarea>
          <button id="call-tool" type="button">Call tool</button>
          <pre id="tool-result" aria-live="polite">Tool results will appear here.</pre>
        </section>

        <section class="card" aria-labelledby="resources-title">
          <h2 id="resources-title">Resources</h2>
          <label for="resource-select">Resource</label>
          <select id="resource-select"></select>
          <button id="read-resource" type="button">Read resource</button>
          <pre id="resource-result" aria-live="polite">Resource contents will appear here.</pre>
        </section>

        <section class="card" aria-labelledby="prompts-title">
          <h2 id="prompts-title">Prompts</h2>
          <label for="prompt-select">Prompt</label>
          <select id="prompt-select"></select>
          <details><summary>Prompt arguments</summary><pre id="prompt-schema"></pre></details>
          <label for="prompt-arguments">Arguments (JSON)</label>
          <textarea id="prompt-arguments" spellcheck="false">{}</textarea>
          <button id="get-prompt" type="button">Get prompt</button>
          <pre id="prompt-result" aria-live="polite">Prompt output will appear here.</pre>
        </section>
      </div>
    </div>
  </main>
  <script src="/tester.js" defer></script>
</body>
</html>
"""

JAVASCRIPT = r"""(() => {
  const $ = (id) => document.getElementById(id);
  const status = $("status");
  const connectButton = $("connect-button");
  const workspace = $("workspace");
  let bearerToken = "";
  let sessionId = "";
  let protocolVersion = "";
  let nextId = 0;
  let tools = [];
  let resources = [];
  let prompts = [];

  function setStatus(message, state = "disconnected") {
    status.textContent = message;
    status.dataset.state = state;
  }

  function show(id, value) {
    $(id).textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  }

  function parseEventStream(body, id) {
    const events = body.split(/\r?\n\r?\n/);
    for (const event of events) {
      const data = event.split(/\r?\n/)
        .filter((line) => line.startsWith("data:"))
        .map((line) => line.slice(5).trim())
        .join("\n");
      if (!data) continue;
      try {
        const message = JSON.parse(data);
        if (message.id === id) return message;
      } catch { /* Ignore non-JSON SSE events. */ }
    }
    throw new Error("The server response did not contain the expected MCP message.");
  }

  async function send(method, params = {}, notification = false) {
    const id = notification ? undefined : ++nextId;
    const headers = {
      "Accept": "application/json, text/event-stream",
      "Content-Type": "application/json",
      "Authorization": `Bearer ${bearerToken}`,
    };
    if (sessionId) headers["Mcp-Session-Id"] = sessionId;
    if (protocolVersion) headers["Mcp-Protocol-Version"] = protocolVersion;
    const message = { jsonrpc: "2.0", method };
    if (!notification) message.id = id;
    if (params && Object.keys(params).length) message.params = params;

    const response = await fetch("/mcp", {
      method: "POST",
      headers,
      body: JSON.stringify(message),
      cache: "no-store",
    });
    const issuedSession = response.headers.get("mcp-session-id");
    if (issuedSession) sessionId = issuedSession;
    if (!response.ok && response.status !== 202) {
      const detail = await response.text();
      throw new Error(`HTTP ${response.status}: ${detail || response.statusText}`);
    }
    if (notification || response.status === 202) return null;

    const body = await response.text();
    const contentType = response.headers.get("content-type") || "";
    const result = contentType.includes("text/event-stream")
      ? parseEventStream(body, id)
      : JSON.parse(body);
    if (result.error) throw new Error(result.error.message || "MCP request failed.");
    return result.result;
  }

  function fillSelect(selectId, entries, getValue, getLabel) {
    const select = $(selectId);
    select.replaceChildren();
    for (const entry of entries) {
      const option = document.createElement("option");
      option.value = getValue(entry);
      option.textContent = getLabel(entry);
      select.append(option);
    }
    select.disabled = entries.length === 0;
  }

  async function loadCatalog() {
    const toolList = await send("tools/list");
    tools = toolList.tools || [];
    fillSelect("tool-select", tools, (item) => item.name, (item) => item.name);

    const resourceList = await send("resources/list");
    resources = resourceList.resources || [];
    fillSelect("resource-select", resources, (item) => item.uri, (item) => item.name || item.uri);

    const promptList = await send("prompts/list");
    prompts = promptList.prompts || [];
    fillSelect("prompt-select", prompts, (item) => item.name, (item) => item.name);

    $("tool-select").dispatchEvent(new Event("change"));
    $("prompt-select").dispatchEvent(new Event("change"));
  }

  $("connect-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    bearerToken = $("token").value.trim();
    $("token").value = "";
    if (!bearerToken) return;
    connectButton.disabled = true;
    setStatus("Connecting…");
    try {
      const initialized = await send("initialize", {
        protocolVersion: "2025-06-18",
        capabilities: {},
        clientInfo: { name: "ArchitectMind Browser Tester", version: "1.0.0" },
      });
      if (initialized && initialized.protocolVersion) protocolVersion = initialized.protocolVersion;
      await send("notifications/initialized", {}, true);
      await loadCatalog();
      workspace.classList.remove("hidden");
      setStatus("Connected", "connected");
    } catch (error) {
      bearerToken = "";
      sessionId = "";
      workspace.classList.add("hidden");
      setStatus("Connection failed", "error");
      show("tool-result", error.message);
    } finally {
      connectButton.disabled = false;
    }
  });

  $("tool-select").addEventListener("change", () => {
    const selected = tools.find((item) => item.name === $("tool-select").value);
    show("tool-schema", selected?.inputSchema || {});
    $("tool-arguments").value = "{}";
  });

  $("call-tool").addEventListener("click", async () => {
    try {
      const name = $("tool-select").value;
      const args = JSON.parse($("tool-arguments").value || "{}");
      show("tool-result", await send("tools/call", { name, arguments: args }));
    } catch (error) { show("tool-result", error.message); }
  });

  $("read-resource").addEventListener("click", async () => {
    try {
      const uri = $("resource-select").value;
      show("resource-result", await send("resources/read", { uri }));
    } catch (error) { show("resource-result", error.message); }
  });

  $("prompt-select").addEventListener("change", () => {
    const selected = prompts.find((item) => item.name === $("prompt-select").value);
    show("prompt-schema", selected?.arguments || []);
    $("prompt-arguments").value = "{}";
  });

  $("get-prompt").addEventListener("click", async () => {
    try {
      const name = $("prompt-select").value;
      const args = JSON.parse($("prompt-arguments").value || "{}");
      show("prompt-result", await send("prompts/get", { name, arguments: args }));
    } catch (error) { show("prompt-result", error.message); }
  });
})();
"""
