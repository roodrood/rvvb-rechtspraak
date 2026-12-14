"""Read-only, dependency-free MCP server for the local RvVb FTS5 index."""
import json
import os
import sqlite3
import sys
from pathlib import Path

PROTOCOL = "2024-11-05"
DB_PATH = Path(os.environ.get(
    "RVVB_INDEX",
    str(Path(__file__).resolve().parent / "data" / "kennisbank.sqlite")
)).resolve()

TOOLS = [
    {
        "name": "search_rvvb",
        "description": "Zoek in de volledige tekst van lokaal geïndexeerde RvVb-arresten. Geeft passages, arrestmetadata en links naar de originele pdf. FTS5-syntaxis ondersteunt AND, OR, NOT en aanhalingstekens.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Zoekterm of FTS5-zoekopdracht"},
                "procedure": {"type": "string", "enum": ["A", "S", "UDN"], "description": "Optioneel proceduretype"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 20}
            },
            "required": ["query"]
        }
    },
    {
        "name": "get_rvvb_case",
        "description": "Haal het arrest op via arrestnummer of rolnummer uit de lokale index, met relevante tekst en de originele pdf-link.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "number": {"type": "string", "description": "Arrestnummer of rolnummer, bijvoorbeeld RvVb-UDN-2526-0627"}
            },
            "required": ["number"]
        }
    },
    {
        "name": "rvvb_index_status",
        "description": "Toon hoeveel arrestteksten in de lokale index zitten en hoeveel bronlinks er zijn.",
        "inputSchema": {"type": "object", "properties": {}}
    }
]


def connect():
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Lokale index niet gevonden: {DB_PATH}")
    db = sqlite3.connect(DB_PATH.as_uri() + "?mode=ro", uri=True, timeout=30)
    db.row_factory = sqlite3.Row
    return db


def text_result(value, error=False):
    return {"content": [{"type": "text", "text": value}], "isError": error}


def run_tool(name, args):
    with connect() as db:
        if name == "rvvb_index_status":
            total, ready = db.execute(
                "SELECT count(DISTINCT url), count(DISTINCT url) FROM zoek"
            ).fetchone()
            return text_result(json.dumps({
                "doorzoekbare_documenten": ready,
                "indexbestand": str(DB_PATH)
            }, ensure_ascii=False))
        if name == "search_rvvb":
            query = str(args.get("query", "")).strip()
            if not query or len(query) > 500:
                return text_result("Geef een zoekopdracht van 1 tot 500 tekens.", True)
            limit = max(1, min(int(args.get("limit", 10)), 20))
            procedure = args.get("procedure")
            sql = """SELECT nummer, datum, rolnummer AS rol, url,
                     snippet(zoek,2,'[',']',' … ',36) AS passage
                     FROM zoek WHERE zoek MATCH ?"""
            params = [query]
            if procedure:
                if procedure not in ("A", "S", "UDN"):
                    return text_result("Ongeldig proceduretype.", True)
                sql += " AND procedure = ?"
                params.append(procedure)
            sql += " ORDER BY rank LIMIT ?"
            params.append(limit)
            rows = db.execute(sql, params).fetchall()
            return text_result(json.dumps([dict(r) for r in rows], ensure_ascii=False))
        if name == "get_rvvb_case":
            number = str(args.get("number", "")).strip()
            if not number or len(number) > 120:
                return text_result("Geef een arrestnummer of rolnummer.", True)
            rows = db.execute("""SELECT nummer, datum, rolnummer AS rol, url,
                       snippet(zoek,2,'[',']',' … ',90) AS passage
                       FROM zoek
                       WHERE nummer = ? COLLATE NOCASE OR rolnummer = ? COLLATE NOCASE
                       LIMIT 10""", (number, number)).fetchall()
            return text_result(json.dumps([dict(r) for r in rows], ensure_ascii=False))
    return text_result("Onbekend hulpmiddel.", True)


def respond(message):
    method = message.get("method")
    ident = message.get("id")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": ident, "result": {
            "protocolVersion": PROTOCOL,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "rvvb-rechtspraak", "version": "1.0.0"}
        }}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": ident, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": ident, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = message.get("params", {})
        try:
            result = run_tool(params.get("name", ""), params.get("arguments", {}))
        except (sqlite3.Error, OSError, ValueError, TypeError) as exc:
            result = text_result(str(exc), True)
        return {"jsonrpc": "2.0", "id": ident, "result": result}
    if ident is not None:
        return {"jsonrpc": "2.0", "id": ident, "error": {
            "code": -32601, "message": f"Unknown method: {method}"
        }}
    return None


def main():
    for line in sys.stdin:
        try:
            message = json.loads(line)
            reply = respond(message)
            if reply is not None:
                sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            ident = locals().get("message", {}).get("id")
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": ident,
                "error": {"code": -32603, "message": str(exc)}}, ensure_ascii=False)+"\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
