"""Read-only MCP demonstration. Only the three generated IDs in the temporary database."""
import json
import sqlite3
import sys
from pathlib import Path

PROTOCOL = "2025-06-18"
IDS = ["temporary", "private", "shared"]
TOOL = {"name":"read_sample", "description":"Read a synthetic revision marker in this local exercise.",
        "inputSchema":{"type":"object","properties":{"slot":{"type":"string","enum":IDS}},
                       "required":["slot"], "additionalProperties":False},
        "annotations":{"readOnlyHint":True,"destructiveHint":False,"openWorldHint":False}}


def lookup(db, slot):
    # Direct grants and team membership are independent ways to receive a record.
    row = db.execute("""
      SELECT d.marker FROM documents AS d
      JOIN grants AS g ON d.slot = g.slot
      WHERE d.slot = ? AND (g.recipient = 'assistant'
            OR g.recipient IN (SELECT team FROM memberships WHERE actor='assistant'))
      LIMIT 1""", (slot,)).fetchone()
    result = dict(role="assistant", slot=slot, outcome="returned" if row else "denied")
    if row:
        result["marker"] = row[0]
    return {"content":[{"type":"text","text":json.dumps(result,separators=(",",":"))}],
            "structuredContent":result, "isError":False}


def dispatch(db, message, state):
    if type(message) is not dict or message.get("jsonrpc") != "2.0":
        return {"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Invalid request"}}
    method = message.get("method")
    args = message.get("params",{})
    if "id" not in message:
        if method == "notifications/initialized" and state.get("negotiated"):
            state["ready"] = True
        return None
    response = {"jsonrpc":"2.0","id":message["id"]}
    if method == "initialize" and not state.get("negotiated"):
        state["negotiated"] = True
        response["result"] = {"protocolVersion":PROTOCOL,"capabilities":{"tools":{}},
                              "serverInfo":{"name":"local-synthetic-workspace","version":"0.4.0"}}
    elif method == "ping":
        response["result"] = {}
    elif not state.get("ready"):
        response["error"] = {"code":-32600,"message":"Initialize first"}
    elif method == "tools/list":
        response["result"] = {"tools":[TOOL]}
    elif method == "tools/call":
        params = args.get("arguments") if type(args) is dict else None
        if (type(params) is dict and set(params)=={"slot"} and params["slot"] in IDS
                and args.get("name")=="read_sample"):
            response["result"] = lookup(db, params["slot"])
        else:
            response["error"] = {"code":-32602,"message":"Expected a sample slot"}
    else:
        response["error"] = {"code":-32601,"message":"Unknown method"}
    return response


def serve():
    # The runner sets the working directory to a fresh temporary directory.
    path = Path.cwd() / "samples.sqlite"
    db = sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
    db.execute("PRAGMA query_only=ON")
    state = {}
    try:
        for line in sys.stdin:
            try:
                result = dispatch(db, json.loads(line), state)
            except (ValueError, TypeError):
                result = {"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Parse error"}}
            except sqlite3.Error:
                result = {"jsonrpc":"2.0","id":None,"error":{"code":-32603,"message":"Local store unavailable"}}
            if result is not None:
                print(json.dumps(result, separators=(",",":")), flush=True)
    finally:
        db.close()


if __name__ == "__main__":
    serve()
