# Security policy

This server reads private WhatsApp conversations, so security reports matter.

## Reporting a vulnerability
Please **do not** open a public issue. Use GitHub's private reporting instead:
**Security** tab → **Report a vulnerability**.

Include what you found, how to reproduce it, and what an attacker could do with it. You will get a reply as soon as possible.

## What counts
- Any way to write to, modify or delete the WhatsApp database or files in its folder.
- Any way message content can leave the machine other than through the MCP client that called the tool.
- Bypassing the privacy file (`hidden_chats` / `only_chats`).
- Dependencies or code that send data over the network.

## Design guarantees
- The database is opened read-only (`mode=ro`, `PRAGMA query_only = ON`).
- There are no tools that send, edit or delete messages.
- The server makes no network requests.
