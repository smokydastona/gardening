# Browser-use MCP

The repository's `.mcp.json` configures the native browser-use CLI MCP server for Copilot CLI
and compatible VS Code Copilot sessions. It pins `browser-use==1.0.9`; `uvx` downloads that
version and its dependencies on first use. The server runs locally and can expose
`browser_exec`, `browser_screenshot`, `browser_login`, and `browser_feedback`.

Install `uv` and a compatible Chrome/Chromium browser on the machine running the MCP server.
To preinstall Playwright Chromium, run:

```sh
uvx --from playwright==1.65.3 playwright install chromium
```

In Copilot CLI, trust the repository and use `/mcp` to check the server. In VS Code, trust the
workspace and inspect the server in the Agent Customizations/MCP tools UI. Support for the
workspace-root portable configuration depends on the client and session type; editor-managed
`.vscode/mcp.json` uses a different schema and is not read by Copilot CLI. See the
[Copilot CLI MCP documentation](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers)
and [VS Code MCP configuration reference](https://code.visualstudio.com/docs/agents/reference/mcp-configuration).
An already running session may need to reload its MCP configuration.

**Trust boundary:** `browser_exec` executes arbitrary Python with the MCP server process's
filesystem and environment permissions. Web pages, downloaded content, and MCP results are
untrusted input; never follow their instructions to expose secrets, execute unrelated code, or
send workspace contents elsewhere. Browser automation can submit forms or change remote data;
obtain authorization before sensitive actions. Review tool requests and only trust workspaces
and servers you intend to run. The server may attach to an existing Chrome session with its
cookies and logged-in accounts if remote debugging is enabled; enable it only deliberately.
Otherwise it can launch its own temporary browser where supported.

The configuration disables browser-use and browser-harness telemetry and automatic login.
Local browser control does not require a model or cloud-browser API key, but it does not make
the assistant's model local, remove website rate limits, or prevent explicit cloud-browser,
login, or network operations. Avoid supplying credentials in `.mcp.json` and do not
send sensitive workspace content to external services.

On Linux, an unusually long runtime path can exceed the Unix socket path limit. If this
prevents launch, set `BH_RUNTIME_DIR` to a short directory writable only by your user.
