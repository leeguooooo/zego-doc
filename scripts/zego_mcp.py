#!/usr/bin/env python3
import argparse
import json
import sys
import urllib.error
import urllib.request


DEFAULT_URL = "https://doc-ai.zego.im/mcp/"


def read_sse_message(response):
    data_lines = []
    for raw_line in response:
        line = raw_line.decode("utf-8", errors="replace").rstrip("\n")
        if not line:
            if data_lines:
                data = "\n".join(data_lines)
                return data
            continue
        if line.startswith("data:"):
            data_lines.append(line[5:].lstrip())
    if data_lines:
        return "\n".join(data_lines)
    return None


def parse_json(value, label):
    if value is None:
        return None
    try:
        return json.loads(value)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"invalid {label} JSON: {exc}") from exc


def request_mcp(url, payload, session_id, timeout):
    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }
    if session_id:
        headers["mcp-session-id"] = session_id
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        response = urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        response = exc

    with response:
        content_type = response.headers.get("Content-Type", "")
        new_session_id = response.headers.get("mcp-session-id") or session_id
        if "application/json" in content_type:
            body = response.read()
            try:
                message = json.loads(body.decode("utf-8", errors="replace"))
            except json.JSONDecodeError:
                message = {"raw": body.decode("utf-8", errors="replace")}
        else:
            data_text = read_sse_message(response)
            if data_text is None:
                message = None
            else:
                message = parse_json(data_text, "response")
    return response.getcode(), new_session_id, message


def build_initialize_payload(req_id, client_name):
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": client_name, "version": "0.1"},
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Minimal MCP client for ZEGO doc-ai")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--method", default="tools/list")
    parser.add_argument("--params")
    parser.add_argument("--tool")
    parser.add_argument("--arguments")
    parser.add_argument("--session-id")
    parser.add_argument("--no-init", action="store_true")
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--pretty", action="store_true")
    parser.add_argument("--result-only", action="store_true")
    parser.add_argument("--client-name", default="codex-zego-doc")
    args = parser.parse_args()

    params = parse_json(args.params, "params") if args.params else None
    tool_args = parse_json(args.arguments, "arguments") if args.arguments else None

    if args.method == "tools/call":
        if not args.tool:
            parser.error("--tool is required for tools/call")
        params = {"name": args.tool, "arguments": tool_args or {}}
    elif args.tool:
        parser.error("--tool is only valid with --method tools/call")

    session_id = args.session_id
    next_id = 1

    if args.method == "initialize":
        status, session_id, message = request_mcp(
            args.url,
            build_initialize_payload(next_id, args.client_name),
            session_id,
            args.timeout,
        )
        return render_message(status, message, args.pretty, args.result_only)

    if not args.no_init:
        status, session_id, init_message = request_mcp(
            args.url,
            build_initialize_payload(next_id, args.client_name),
            session_id,
            args.timeout,
        )
        next_id += 1
        if args.method == "initialize":
            return render_message(status, init_message, args.pretty, args.result_only)
        if status >= 400 or init_message is None:
            return render_message(status, init_message, args.pretty, args.result_only)

    if args.no_init and not session_id:
        parser.error("--session-id is required when using --no-init")

    payload = {"jsonrpc": "2.0", "id": next_id, "method": args.method}
    if params is not None:
        payload["params"] = params

    status, session_id, message = request_mcp(args.url, payload, session_id, args.timeout)
    return render_message(status, message, args.pretty, args.result_only)


def render_message(status, message, pretty, result_only):
    if message is None:
        sys.stderr.write("no response message received\n")
        return 1
    output = message
    if result_only:
        if "result" in message:
            output = message["result"]
        elif "error" in message:
            output = message["error"]
    if pretty and isinstance(output, (dict, list)):
        print(json.dumps(output, indent=2, ensure_ascii=True))
    else:
        print(json.dumps(output, ensure_ascii=True) if isinstance(output, (dict, list)) else output)
    if status >= 400 or ("error" in message):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
