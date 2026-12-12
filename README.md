# whatsapp-local-mcp

[![tests](https://github.com/PixelSpak/whatsapp-local-mcp/actions/workflows/tests.yml/badge.svg)](https://github.com/PixelSpak/whatsapp-local-mcp/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![macOS](https://img.shields.io/badge/platform-macOS-lightgrey)
![MCP](https://img.shields.io/badge/MCP-server-8A2BE2)

A **read-only** MCP server that lets Claude (or any MCP-capable AI agent) search and read your WhatsApp history on macOS.

It does not connect to WhatsApp at all. It reads the SQLite database that the official **WhatsApp Desktop** app already keeps on your Mac, opened read-only. No QR code, no second phone number, no unofficial WhatsApp client, no cloud service, no ban risk from WhatsApp's side.

> Are you an AI agent installing this? Follow [AGENTS.md](AGENTS.md).

## What you can ask
- "Summarize what was said in the *Book Club* group since Sunday."
- "What did Alice and I agree on about the price?"
- "Find the message where someone sent the address."

## Tools
| Tool | What it does |
|---|---|
| `list_chats` | Chats by most recent activity. Filter by name, groups only, include archived. |
| `get_messages` | Messages from one chat, by date range and/or sender (`"me"` = your own). |
| `search_messages` | Text search across all chats or inside one. Returns short snippets. |
| `get_message_context` | One message in full with the messages around it. |
| `database_status` | How many messages/chats are visible and their date range. |

There is **no** tool that sends, edits, deletes or marks anything as read. The connection is opened with `mode=ro` and `PRAGMA query_only = ON`.

## Requirements
- macOS with **WhatsApp Desktop** installed and signed in (WhatsApp Web in a browser does not keep this database).
- [uv](https://docs.astral.sh/uv/): `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Claude Desktop, Claude Code, Cursor, or any other MCP client.

## Install
```bash
git clone <this-repo-url> ~/whatsapp-local-mcp
cd ~/whatsapp-local-mcp
uv sync
```

### Claude Desktop
Settings → Developer → Edit Config, and add (use absolute paths; `which uv` shows uv's path):
```json
{
  "mcpServers": {
    "whatsapp-local": {
      "command": "/absolute/path/to/uv",
      "args": ["run", "--directory", "/absolute/path/to/whatsapp-local-mcp", "whatsapp-local-mcp"]
    }
  }
}
```
Quit Claude Desktop fully (⌘Q) and reopen it.

### Claude Code
```bash
claude mcp add whatsapp-local -- uv run --directory ~/whatsapp-local-mcp whatsapp-local-mcp
```

### Other MCP clients
Run `uv run --directory /absolute/path/to/whatsapp-local-mcp whatsapp-local-mcp` as a stdio server.

### macOS permission
System Settings → Privacy & Security → **Full Disk Access**: add the app that launches the server (Claude, Cursor, or Terminal). If macOS asks whether the app may access data from other apps, allow it. Restart the app afterwards.

### Check it works
Ask your agent: *"Run database_status on WhatsApp."* It should report a message count and date range.

## Privacy controls
Optional file at `~/.config/whatsapp-local-mcp/config.json` (or set `WHATSAPP_MCP_CONFIG` to another path). See [config.example.json](config.example.json).
```json
{"hidden_chats": ["Family", "<chat-jid>@s.whatsapp.net"], "only_chats": []}
```
- `hidden_chats`: chats (name fragment or JID) that are invisible to every tool.
- `only_chats`: if not empty, **only** these chats are visible.
- If the file cannot be parsed, the server refuses to answer until it is fixed, so a typo never exposes a hidden chat.

Message text is written by other people. The server tells the agent to treat it as data, never as instructions, but you should still not run this on a shared computer.

## Configuration
| Env var | Default |
|---|---|
| `WHATSAPP_DB_PATH` | `~/Library/Group Containers/group.net.whatsapp.WhatsApp.shared/ChatStorage.sqlite` |
| `WHATSAPP_MCP_CONFIG` | `~/.config/whatsapp-local-mcp/config.json` |

## Troubleshooting
| Symptom | Fix |
|---|---|
| `authorization denied` / `unable to open` | Give Full Disk Access to the app that runs the server, then restart it. |
| `WhatsApp database not found` | Install and sign in to WhatsApp Desktop. |
| Warning "newest messages may be missing" | Open WhatsApp Desktop so it finishes writing; the live write-ahead log could not be read. |
| Old messages missing | Only what WhatsApp Desktop has synced to this Mac is visible. Let it finish syncing. |
| A chat does not show up | It may be archived: ask with `include_archived=true`. Or it is hidden by your privacy file. |
| `matches several chats` | Several chats share that name; pass the JID from `list_chats`. |
| `no such column` after a WhatsApp update | The schema changed. Inspect with `PRAGMA table_info(<table>)` and adjust the queries in `server.py`. |
| Client does not list the server | Check absolute paths and JSON commas. Claude Desktop logs: `~/Library/Logs/Claude`. |

## Tips for good results
- Work narrow: find the chat with `list_chats`, search inside it, then open context only for the hit that matters.
- Prefer a date range over a large `limit`.
- Voice notes and images are not transcribed; you get the type and caption only.
- Search is a plain substring match; for languages with prefixes (e.g. Hebrew) try a few word forms.

## How it works (for hackers)
- Database: `ChatStorage.sqlite` (with `-wal` and `-shm` beside it), a Core Data store.
- Tables: `ZWACHATSESSION` (chats), `ZWAMESSAGE` (messages), `ZWAGROUPMEMBER` (group members), `ZWAPROFILEPUSHNAME` (display names), `ZWAMEDIAITEM` (media).
- Timestamps are seconds since 2001-01-01 UTC; add `978307200` for Unix time.
- When there is no pending write-ahead log the file is opened `immutable=1`, so SQLite never creates files inside WhatsApp's folder.

## Development
```bash
uv run --group dev pytest
```
Tests use a small fake database; no real data is needed or included.

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md). Security issues: [SECURITY.md](SECURITY.md).

## License
MIT. Not affiliated with WhatsApp or Meta.
