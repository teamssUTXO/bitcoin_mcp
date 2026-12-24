# Connect Bitcoin MCP Server to your AI client

Two steps: install `uv` once, then paste one snippet into your AI client. No clone, no path to edit.

- [1. Install uv](#1-install-uv)
- [2. Add the server to your client](#2-add-the-server-to-your-client)
  - [Claude Code](#claude-code) · [Claude Desktop](#claude-desktop) · [Cursor](#cursor) · [VS Code (GitHub Copilot)](#vs-code-github-copilot) · [Windsurf](#windsurf) · [Gemini CLI](#gemini-cli) · [Codex CLI](#codex-cli) · [Any other client](#any-other-client)
- [3. Check that it works](#3-check-that-it-works)
- [Remote clients (ChatGPT, claude.ai…)](#remote-clients-chatgpt-claudeai)
- [Troubleshooting](#troubleshooting)

---

## 1. Install uv

[uv](https://docs.astral.sh/uv/) downloads the server and its Python dependencies into an isolated environment. You also need [Git](https://git-scm.com/downloads).

macOS / Linux:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows (PowerShell):
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Restart your terminal (and your AI client) afterwards so they see the `uvx` command.

## 2. Add the server to your client

Every client starts the server with the same command:

```bash
uvx --from git+https://github.com/teamssUTXO/bitcoin_mcp bitcoin-mcp
```

The first start downloads the server, so it can take a few seconds. Later starts are instant.

### Claude Code

Run once in a terminal:

```bash
claude mcp add --scope user bitcoin -- uvx --from git+https://github.com/teamssUTXO/bitcoin_mcp bitcoin-mcp
```

`--scope user` makes the server available in all your projects. Check it with `claude mcp get bitcoin`.

### Claude Desktop

1. Open **Settings → Developer → Edit Config**. This opens `claude_desktop_config.json`.
2. Add the `bitcoin` entry (keep any server you already have inside `mcpServers`):

```json
{
  "mcpServers": {
    "bitcoin": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/teamssUTXO/bitcoin_mcp", "bitcoin-mcp"]
    }
  }
}
```

3. Quit Claude Desktop completely and reopen it.

If Claude Desktop reports that it cannot start `uvx`, see [`uvx` not found](#uvx-not-found).

### Cursor

Edit `~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` in a project (that project only), or open **Cursor Settings → MCP**:

```json
{
  "mcpServers": {
    "bitcoin": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/teamssUTXO/bitcoin_mcp", "bitcoin-mcp"]
    }
  }
}
```

### VS Code (GitHub Copilot)

Run **MCP: Open User Configuration** from the Command Palette (all workspaces), or create `.vscode/mcp.json` in a workspace. VS Code uses a `servers` key, not `mcpServers`:

```json
{
  "servers": {
    "bitcoin": {
      "type": "stdio",
      "command": "uvx",
      "args": ["--from", "git+https://github.com/teamssUTXO/bitcoin_mcp", "bitcoin-mcp"]
    }
  }
}
```

Then use the tools from Copilot Chat in **Agent** mode.

### Windsurf

In Cascade, open the MCP settings and click **Open MCP config file** (the file's location depends on your Windsurf version). Add:

```json
{
  "mcpServers": {
    "bitcoin": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/teamssUTXO/bitcoin_mcp", "bitcoin-mcp"]
    }
  }
}
```

### Gemini CLI

Add the entry to `~/.gemini/settings.json` (all projects) or `.gemini/settings.json` (one project):

```json
{
  "mcpServers": {
    "bitcoin": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/teamssUTXO/bitcoin_mcp", "bitcoin-mcp"]
    }
  }
}
```

Check it with `/mcp` inside Gemini CLI.

### Codex CLI

Run once in a terminal:

```bash
codex mcp add bitcoin -- uvx --from git+https://github.com/teamssUTXO/bitcoin_mcp bitcoin-mcp
```

Or add it to `~/.codex/config.toml` yourself (the key is `mcp_servers`, with an underscore):

```toml
[mcp_servers.bitcoin]
command = "uvx"
args = ["--from", "git+https://github.com/teamssUTXO/bitcoin_mcp", "bitcoin-mcp"]
```

### Any other client

Any client that supports local (stdio) MCP servers works with:

- **command:** `uvx`
- **arguments:** `--from` `git+https://github.com/teamssUTXO/bitcoin_mcp` `bitcoin-mcp`

## 3. Check that it works

Your client should list 23 Bitcoin tools (names starting with `get_`). Then ask it something like:

> What is the current Bitcoin block height, and how full is the mempool?

---

## Remote clients (ChatGPT, claude.ai…)

Web apps such as ChatGPT connectors or claude.ai custom connectors cannot start a command on your computer: they connect to a server URL over **HTTPS**. Run the server in HTTP mode:

```bash
uvx --from git+https://github.com/teamssUTXO/bitcoin_mcp bitcoin-mcp --port 3000
```

or with Docker (see [README.Docker.md](../README.Docker.md)). The MCP endpoint is `/mcp`; `/health` answers `{"status": "healthy"}`.

By default the server only listens on `127.0.0.1` and refuses requests whose `Host` or `Origin` is not localhost, so nothing outside your machine can use it. To make it reachable, opt in explicitly:

| Setting | Command-line flag | Environment variable | Example |
|---|---|---|---|
| Address to listen on | `--host` | `BITCOIN_MCP_HOST` | `0.0.0.0` (all interfaces) |
| Host names clients use | `--allowed-hosts` | `BITCOIN_MCP_ALLOWED_HOSTS` | `mcp.example.com` |
| Browser apps allowed to call it (CORS) | `--allowed-origins` | `BITCOIN_MCP_ALLOWED_ORIGINS` | `https://app.example.com` |
| Bearer token required on `/mcp` | – | `BITCOIN_MCP_AUTH_TOKEN` | output of `openssl rand -hex 32` |

Lists are comma-separated. The token is read from the environment only, so it never shows up in the process list.

Example, behind a reverse proxy or tunnel that serves `https://mcp.example.com`:

```bash
export BITCOIN_MCP_AUTH_TOKEN="$(openssl rand -hex 32)"
uvx --from git+https://github.com/teamssUTXO/bitcoin_mcp bitcoin-mcp --port 3000 --allowed-hosts mcp.example.com
```

(The proxy runs on the same machine, so the server can keep listening on `127.0.0.1`.) A client that supports custom headers then connects with the token, for example Claude Code:

```bash
claude mcp add --transport http bitcoin https://mcp.example.com/mcp --header "Authorization: Bearer <token>"
```

> **Security warning:** without `BITCOIN_MCP_AUTH_TOKEN`, anyone who can reach the URL can use the server (the server logs a warning when it listens beyond localhost without a token). If your client cannot send an `Authorization` header, keep the URL private and accept that risk. The data served is public Bitcoin data, but an open server can be abused and get your IP rate-limited by the upstream APIs.

---

## Troubleshooting

### `uvx` not found

Desktop apps (Claude Desktop, Cursor, Windsurf…) do not always see the `PATH` of your terminal, so they fail with errors like `spawn uvx ENOENT`. Put the full path of `uvx` in `"command"`:

- macOS / Linux: run `which uvx` (often `/Users/<you>/.local/bin/uvx` or `/home/<you>/.local/bin/uvx`).
- Windows: run `where uvx` (often `C:\Users\<you>\.local\bin\uvx.exe`). In JSON, write it with forward slashes: `"C:/Users/<you>/.local/bin/uvx.exe"`.

### The first start times out

Download the server once from a terminal, then restart your client:

```bash
uvx --from git+https://github.com/teamssUTXO/bitcoin_mcp bitcoin-mcp --help
```

### Update to the latest version

`uvx` keeps the version it downloaded first. To get the latest one, run this once and restart your client:

```bash
uvx --refresh --from git+https://github.com/teamssUTXO/bitcoin_mcp bitcoin-mcp --help
```

### Logs

The server writes its logs to `~/.bitcoin_mcp/logs/server.log` (on Windows `C:\Users\<you>\.bitcoin_mcp\logs\server.log`). To use another folder, set `BITCOIN_MCP_LOG_DIR` in the client's `env` block:

```json
"bitcoin": {
  "command": "uvx",
  "args": ["--from", "git+https://github.com/teamssUTXO/bitcoin_mcp", "bitcoin-mcp"],
  "env": { "BITCOIN_MCP_LOG_DIR": "/path/to/logs" }
}
```

Claude Desktop also shows its own MCP logs from **Settings → Developer**.

### Running from a local clone (developers)

After `git clone` and `uv sync`, point your client to your copy instead of GitHub:

```json
"bitcoin": {
  "command": "uv",
  "args": ["--directory", "/absolute/path/to/bitcoin_mcp", "run", "bitcoin-mcp"]
}
```

---

## Want to contribute?

If you've configured the Bitcoin MCP Server with another AI client, we'd love your contribution! Please see [CONTRIBUTING.md](../CONTRIBUTING.md) for guidelines.
