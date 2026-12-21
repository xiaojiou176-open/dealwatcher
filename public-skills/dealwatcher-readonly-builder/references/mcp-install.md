# Install The Published Dealwatcher MCP

Use the published PyPI package, not a repo-local `PYTHONPATH=src` shortcut.

## Published package

- package: `dealwatcher==1.0.1`
- executable: `dealwatcher-mcp`
- transport: `stdio`

## OpenHands example

Add the server to `~/.openhands/config.toml`:

```toml
[mcp]
stdio_servers = [
  { name = "dealwatcher", command = "uvx", args = ["--from", "dealwatcher==1.0.1", "dealwatcher-mcp", "serve"] }
]
```

## OpenClaw example

Add the server to your saved MCP server config:

```json
{
  "mcp": {
    "servers": {
      "dealwatcher": {
        "command": "uvx",
        "args": ["--from", "dealwatcher==1.0.1", "dealwatcher-mcp", "serve"]
      }
    }
  }
}
```

## Smoke check

```bash
uvx --from dealwatcher==1.0.1 dealwatcher-mcp list-tools --json
```

If that command returns the tool inventory, the published MCP package is wired
correctly.
