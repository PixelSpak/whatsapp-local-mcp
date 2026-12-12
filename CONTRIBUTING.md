# Contributing

Thanks for helping! Bug reports, schema fixes after WhatsApp updates, and new read-only tools are all welcome.

## Ground rules
1. **Read-only, always.** No tool may send, edit, delete, or mark messages, and nothing may write to WhatsApp's folder. PRs that add write or send paths will be closed.
2. **No network calls.** The server must work fully offline.
3. **No real data.** Never commit phone numbers, names, chat content, screenshots of chats, or database files, including in tests, examples and issues.
4. **Small dependencies.** Avoid adding packages unless there is no reasonable alternative.

## Development
```bash
git clone <your-fork-url>
cd whatsapp-local-mcp
uv sync
uv run --group dev pytest
```
Tests build a small fake database (see `tests/test_server.py`). Add a test for every change in behavior.

## Pull requests
- One focused change per PR, with a short description of what and why.
- If WhatsApp changed its schema, say which WhatsApp Desktop and macOS versions you tested on.
- All checks must pass before merge.
