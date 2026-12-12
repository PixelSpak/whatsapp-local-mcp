"""Tests against a small fake WhatsApp database. No real data is used."""

import importlib
import json
import sqlite3

import pytest

APPLE_EPOCH = 978307200


def _ts(iso: str) -> float:
    from datetime import datetime, timezone

    return datetime.fromisoformat(iso).replace(tzinfo=timezone.utc).timestamp() - APPLE_EPOCH


@pytest.fixture()
def server(tmp_path, monkeypatch):
    db = tmp_path / "ChatStorage.sqlite"
    conn = sqlite3.connect(db)
    conn.executescript(
        """
        CREATE TABLE ZWACHATSESSION (Z_PK INTEGER PRIMARY KEY, ZCONTACTJID TEXT,
            ZPARTNERNAME TEXT, ZLASTMESSAGEDATE REAL, ZUNREADCOUNT INTEGER, ZARCHIVED INTEGER);
        CREATE TABLE ZWAMESSAGE (Z_PK INTEGER PRIMARY KEY, ZCHATSESSION INTEGER,
            ZMESSAGEDATE REAL, ZMESSAGETYPE INTEGER, ZTEXT TEXT, ZSTARRED INTEGER,
            ZISFROMME INTEGER, ZFROMJID TEXT, ZGROUPMEMBER INTEGER, ZMEDIAITEM INTEGER);
        CREATE TABLE ZWAGROUPMEMBER (Z_PK INTEGER PRIMARY KEY, ZCONTACTNAME TEXT,
            ZFIRSTNAME TEXT, ZMEMBERJID TEXT);
        CREATE TABLE ZWAMEDIAITEM (Z_PK INTEGER PRIMARY KEY, ZTITLE TEXT, ZMEDIALOCALPATH TEXT);
        CREATE TABLE ZWAPROFILEPUSHNAME (Z_PK INTEGER PRIMARY KEY, ZJID TEXT, ZPUSHNAME TEXT);
        """
    )
    conn.executemany(
        "INSERT INTO ZWACHATSESSION VALUES (?,?,?,?,?,?)",
        [
            (1, "111@s.whatsapp.net", "Alice", _ts("2026-01-03T10:00:00"), 2, 0),
            (2, "222@g.us", "Book Club", _ts("2026-01-04T10:00:00"), 0, 0),
            (3, "333@s.whatsapp.net", "Old Archive", _ts("2026-01-01T10:00:00"), 0, 1),
        ],
    )
    conn.execute("INSERT INTO ZWAGROUPMEMBER VALUES (1, 'Bob', NULL, '444@s.whatsapp.net')")
    conn.execute("INSERT INTO ZWAMEDIAITEM VALUES (1, 'menu photo', 'Media/x.jpg')")
    conn.executemany(
        "INSERT INTO ZWAMESSAGE VALUES (?,?,?,?,?,?,?,?,?,?)",
        [
            (1, 1, _ts("2026-01-02T09:00:00"), 0, "Hi, the price is 100", 0, 0, "111@s.whatsapp.net", None, None),
            (2, 1, _ts("2026-01-03T10:00:00"), 0, "Deal, thanks", 0, 1, None, None, None),
            (3, 2, _ts("2026-01-04T09:00:00"), 0, "Next book: Dune", 0, 0, "222@g.us", 1, None),
            (4, 2, _ts("2026-01-04T09:30:00"), 1, None, 0, 0, "222@g.us", 1, 1),
            (5, 2, _ts("2026-01-04T09:40:00"), 6, None, 0, 0, None, None, None),
            (6, 3, _ts("2026-01-01T10:00:00"), 0, "archived price talk", 0, 0, "333@s.whatsapp.net", None, None),
        ],
    )
    conn.commit()
    conn.close()
    monkeypatch.setenv("WHATSAPP_DB_PATH", str(db))
    monkeypatch.setenv("WHATSAPP_MCP_CONFIG", str(tmp_path / "config.json"))
    import whatsapp_local_mcp.server as srv

    srv = importlib.reload(srv)
    srv.tmp = tmp_path
    return srv


def test_list_chats_hides_archived(server):
    names = [c["name"] for c in server.list_chats()["chats"]]
    assert names == ["Book Club", "Alice"]
    names = [c["name"] for c in server.list_chats(include_archived=True)["chats"]]
    assert "Old Archive" in names


def test_get_messages_and_senders(server):
    out = server.get_messages("Book")
    assert out["chat"] == "Book Club"
    assert [m["sender"] for m in out["messages"]] == ["Bob", "Bob"]  # system msg hidden
    assert out["messages"][1]["type"] == "image"
    mine = server.get_messages("Alice", sender="me")["messages"]
    assert [m["text"] for m in mine] == ["Deal, thanks"]


def test_search_and_context(server):
    hits = server.search_messages("price")
    assert [m["id"] for m in hits["messages"]] == [1]
    assert hits["matches_in_archived_chats_not_shown"] == 1
    ctx = server.get_message_context(1)
    assert ctx["messages"][0]["is_target"] is True
    assert len(ctx["messages"]) == 2


def test_date_filter(server):
    out = server.get_messages("Alice", since="2026-01-03")
    assert [m["id"] for m in out["messages"]] == [2]


def test_privacy_file_hides_chats(server):
    (server.tmp / "config.json").write_text(json.dumps({"hidden_chats": ["Alice"]}))
    names = [c["name"] for c in server.list_chats()["chats"]]
    assert names == ["Book Club"]
    assert server.search_messages("price")["messages"] == []
    with pytest.raises(ValueError):
        server.get_message_context(1)
    assert server.database_status()["chats_hidden_by_privacy_file"] == 1


def test_broken_privacy_file_fails_closed(server):
    (server.tmp / "config.json").write_text("{not json")
    with pytest.raises(RuntimeError):
        server.list_chats()


def test_no_write_tools(server):
    import asyncio

    tools = {t.name for t in asyncio.run(server.mcp.list_tools())}
    assert tools == {
        "list_chats",
        "get_messages",
        "search_messages",
        "get_message_context",
        "database_status",
    }
