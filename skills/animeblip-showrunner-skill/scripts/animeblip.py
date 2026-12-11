#!/usr/bin/env python3
"""Animeblip Showrunner: one small client for the Animeblip MCP server.

Every Animeblip action is an MCP tool on POST {ANIMEBLIP_BASE_URL}/api/mcp. This script
lists the tools and calls any of them over JSON-RPC, so the skill never drifts from the
server: new tools and new fields show up in `tools` the day they ship.

Commands:
    animeblip.py tools                       list every tool (name and title)
    animeblip.py tools NAME                  one tool's full description and input schema
    animeblip.py call NAME [--args JSON | --args-file PATH | --args -] [--json]
                                             call a tool; prints its text result
    animeblip.py upload PATH [--story S] [--brand B] [--content-type T]
                                             upload a local image or video, print its assetId

NAME may drop the "animeblip_" prefix (create_story = animeblip_create_story).
--dry-run (any command) prints the request instead of sending it; no key needed.
--json prints the whole tool result, including structuredContent when the tool has it.

Exit codes: 0 ok, 1 the tool reported an error (isError), 2 request or protocol error.

Env:
    ANIMEBLIP_API_KEY   required, an ab_... key from the studio's MCP page (API Keys).
    ANIMEBLIP_BASE_URL  optional, default https://studio.animeblip.com

Standard library only. The key is sent only to ANIMEBLIP_BASE_URL (redirects are refused)
and is never printed.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = os.environ.get("ANIMEBLIP_BASE_URL", "https://studio.animeblip.com").rstrip("/")
MCP_URL = f"{BASE_URL}/api/mcp"
TOOL_PREFIX = "animeblip_"
USER_AGENT = "animeblip-showrunner-skill"
TIMEOUT_SEC = 120          # one MCP request
UPLOAD_TIMEOUT_SEC = 900   # the file PUT to the signed link (videos up to 30MB on slow connections)
UPLOAD_NOT_ADDED = "Nothing was added to Animeblip; it is safe to retry."
API_KEY_PATTERN = re.compile(r"ab_[A-Za-z0-9_-]+")  # ab_ + base64url, as the server mints them


class _RefuseRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would re-send the request (and its Authorization header) elsewhere; refuse it instead."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_RefuseRedirect)  # every request goes through it: MCP calls and the upload PUT


def redirect_host(error: urllib.error.HTTPError) -> str:
    return urllib.parse.urlsplit(error.headers.get("Location") or "").netloc or "an unknown host"


def fail(message: str, code: int = 2) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(code)


def tool_name(name: str) -> str:
    return name if name.startswith(TOOL_PREFIX) else f"{TOOL_PREFIX}{name}"


def api_key() -> str:
    key = os.environ.get("ANIMEBLIP_API_KEY", "").strip()
    if not key:
        fail("ANIMEBLIP_API_KEY is not set. Create a key on the Animeblip studio's MCP page (API Keys).")
    if not API_KEY_PATTERN.fullmatch(key):
        fail("ANIMEBLIP_API_KEY is not a valid Animeblip key (expected ab_ followed by letters, digits, - or _).")
    return key


def timeout_message(method: str, params: dict) -> str:
    if method != "tools/call":
        return f"no reply from {MCP_URL} within {TIMEOUT_SEC}s."
    return (
        f"no reply to {params.get('name')} within {TIMEOUT_SEC}s. The call may have started on the server. "
        "Check with query_session / get_project_state (or list_assets) before retrying: "
        "a repeated send_message or generate_audio can spend credits twice."
    )


def rpc(method: str, params: dict, dry_run: bool) -> dict:
    """One JSON-RPC request to the MCP endpoint; returns its `result` object."""
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    if dry_run:
        print(f"DRY RUN: POST {MCP_URL}")
        print(json.dumps(payload, indent=2))
        sys.exit(0)

    request = urllib.request.Request(
        MCP_URL,
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {api_key()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    try:
        with _OPENER.open(request, timeout=TIMEOUT_SEC) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        if 300 <= error.code < 400:
            fail(f"ANIMEBLIP_BASE_URL redirects to {redirect_host(error)}; set it to the final URL")
        if error.code == 401:
            fail("the API key was refused (unknown, revoked or expired). Create a new one on the studio's MCP page.")
        try:
            detail = json.loads(error.read().decode() or "{}").get("error", "")
        except (ValueError, AttributeError, OSError):
            detail = ""
        fail(f"HTTP {error.code} from {MCP_URL}. {detail if isinstance(detail, str) else ''}".strip())
    except (TimeoutError, socket.timeout):
        fail(timeout_message(method, params))
    except urllib.error.URLError as error:
        if isinstance(error.reason, (TimeoutError, socket.timeout)):
            fail(timeout_message(method, params))
        fail(f"cannot reach {MCP_URL}: {error.reason}")
    except (OSError, ValueError) as error:
        # Never echo the exception text: it can carry request headers.
        fail(f"the request to {MCP_URL} failed ({type(error).__name__}).")

    try:
        body = json.loads(raw.decode() or "null")
    except (ValueError, UnicodeDecodeError):
        fail(f"{MCP_URL} did not answer with JSON. Check ANIMEBLIP_BASE_URL.")
    if not isinstance(body, dict) or body.get("jsonrpc") != "2.0":
        fail(f"{MCP_URL} did not answer with a JSON-RPC 2.0 message. Check ANIMEBLIP_BASE_URL.")
    if body.get("error") is not None:
        rpc_error = body["error"] if isinstance(body["error"], dict) else {}
        fail(f"{rpc_error.get('message', 'unknown error')} (JSON-RPC {rpc_error.get('code')})")
    result = body.get("result")
    if not isinstance(result, dict):
        fail(f"{MCP_URL} sent a JSON-RPC reply with no result.")
    expected_list = "tools" if method == "tools/list" else "content"
    if not isinstance(result.get(expected_list), list):
        fail(f"{MCP_URL} sent a {method} result without a '{expected_list}' list.")
    return result


def result_text(result: dict) -> str:
    return "\n".join(
        part.get("text", "") for part in result.get("content") or []
        if isinstance(part, dict) and part.get("type") == "text"
    )


def call_tool(name: str, arguments: dict, dry_run: bool) -> dict:
    return rpc("tools/call", {"name": tool_name(name), "arguments": arguments}, dry_run)


def read_args(args: argparse.Namespace) -> dict:
    try:
        if args.args_file:
            with open(args.args_file, encoding="utf-8") as handle:
                raw = handle.read()
        elif args.args == "-":
            raw = sys.stdin.read()
        else:
            raw = args.args or "{}"
    except (OSError, UnicodeDecodeError) as error:
        fail(f"cannot read the tool arguments: {error}")
    try:
        parsed = json.loads(raw)
    except ValueError as error:
        fail(f"tool arguments are not valid JSON: {error}")
    if not isinstance(parsed, dict):
        fail("tool arguments must be a JSON object, e.g. '{\"storyId\": \"...\"}'")
    return parsed


def cmd_tools(args: argparse.Namespace) -> None:
    tools = [t for t in rpc("tools/list", {}, args.dry_run)["tools"] if isinstance(t, dict) and "name" in t]
    if not args.name:
        for tool in tools:
            print(f"{tool['name']}  {tool.get('title', '')}")
        return
    wanted = tool_name(args.name)
    tool = next((t for t in tools if t["name"] == wanted), None)
    if not tool:
        fail(f"no tool named {wanted}. Run `animeblip.py tools` to list them.")
    print(tool["name"])
    print(tool.get("description", ""))
    print("\ninputSchema:")
    print(json.dumps(tool.get("inputSchema", {}), indent=2))


def cmd_call(args: argparse.Namespace) -> None:
    arguments = read_args(args)
    result = call_tool(args.name, arguments, args.dry_run)
    print(json.dumps(result, indent=2) if args.json else result_text(result))
    if result.get("isError"):
        sys.exit(1)


def parse_upload_link(text: str) -> tuple[str, str] | None:
    """uploadId and the signed https link from create_upload_url's text reply (it has no structured field)."""
    upload_id = re.search(r"^uploadId: (\S+)", text, re.MULTILINE)
    upload_url = re.search(r"--upload-file \S+ '([^']+)'", text)
    if not upload_id or not upload_url or not upload_url.group(1).startswith("https://"):
        return None
    return upload_id.group(1), upload_url.group(1)


def cmd_upload(args: argparse.Namespace) -> None:
    """create_upload_url -> PUT the file to the signed link -> upload_image / upload_video."""
    path = args.path
    if not os.path.isfile(path):
        fail(f"no file at {path}")
    content_type = args.content_type or mimetypes.guess_type(path)[0] or ""
    if not (content_type.startswith("image/") or content_type.startswith("video/")):
        fail(f"cannot tell the file type of {path}; pass --content-type, e.g. image/png or video/mp4")
    final_tool = "upload_video" if content_type.startswith("video/") else "upload_image"
    final_args = {"filename": os.path.basename(path)}
    if args.story:
        final_args["storyId"] = args.story
    if args.brand:
        final_args["brandId"] = args.brand

    if args.dry_run:
        print(f"DRY RUN: 1) tools/call animeblip_create_upload_url {{\"contentType\": \"{content_type}\"}}")
        print(f"DRY RUN: 2) PUT {path} to the returned signed link (Content-Type: {content_type}, no API key)")
        print(f"DRY RUN: 3) tools/call {TOOL_PREFIX}{final_tool} {json.dumps({**final_args, 'uploadId': '<uploadId>'})}")
        return

    link = call_tool("create_upload_url", {"contentType": content_type}, False)
    link_text = result_text(link)
    if link.get("isError"):
        fail(link_text, 1)
    parsed = parse_upload_link(link_text)
    if not parsed:
        fail(f"could not read the upload link from create_upload_url; upload by hand with the curl line in it:\n{link_text}")
    upload_id, upload_url = parsed
    storage_host = urllib.parse.urlsplit(upload_url).hostname or "the storage host"  # never print the signed URL

    # Streamed from disk with an explicit length. The signed link is the only credential the
    # storage host needs; the API key never goes there.
    try:
        with open(path, "rb") as handle:
            put = urllib.request.Request(
                upload_url,
                data=handle,
                headers={"Content-Type": content_type, "Content-Length": str(os.path.getsize(path))},
                method="PUT",
            )
            with _OPENER.open(put, timeout=UPLOAD_TIMEOUT_SEC):
                pass
    except urllib.error.HTTPError as error:
        if 300 <= error.code < 400:
            fail(f"the upload link redirects to {redirect_host(error)}; refused.")
        fail(f"the storage host {storage_host} refused the file (HTTP {error.code}). {UPLOAD_NOT_ADDED}")
    except (TimeoutError, socket.timeout):
        fail(f"the file upload to {storage_host} timed out after {UPLOAD_TIMEOUT_SEC}s. {UPLOAD_NOT_ADDED}")
    except urllib.error.URLError as error:
        reason = getattr(error.reason, "strerror", None) or type(error.reason).__name__
        fail(f"the file upload to {storage_host} failed ({reason}). {UPLOAD_NOT_ADDED}")
    except OSError as error:
        fail(f"the file upload to {storage_host} failed ({type(error).__name__}). {UPLOAD_NOT_ADDED}")

    result = call_tool(final_tool, {**final_args, "uploadId": upload_id}, False)
    print(result_text(result))
    if result.get("isError"):
        sys.exit(1)


def main() -> None:
    dry_run = "--dry-run" in sys.argv
    argv = [a for a in sys.argv[1:] if a != "--dry-run"]

    parser = argparse.ArgumentParser(description="Call the Animeblip MCP server (tools/list, tools/call).")
    sub = parser.add_subparsers(dest="command", required=True)

    tools_parser = sub.add_parser("tools", help="list tools, or show one tool's description and input schema")
    tools_parser.add_argument("name", nargs="?", help="a tool name to show in full")
    tools_parser.set_defaults(func=cmd_tools)

    call_parser = sub.add_parser("call", help="call one tool")
    call_parser.add_argument("name", help="tool name, e.g. create_story or animeblip_create_story")
    source = call_parser.add_mutually_exclusive_group()
    source.add_argument("--args", help="tool arguments as a JSON object, or - to read them from stdin")
    source.add_argument("--args-file", help="path to a JSON file with the tool arguments")
    call_parser.add_argument("--json", action="store_true", help="print the whole tool result as JSON")
    call_parser.set_defaults(func=cmd_call)

    upload_parser = sub.add_parser("upload", help="upload a local image or video file and print its assetId")
    upload_parser.add_argument("path", help="the file to upload")
    upload_parser.add_argument("--story", help="storyId: show the file in that story's sidebar")
    upload_parser.add_argument("--brand", help="brandId: keep the file in that brand's library")
    upload_parser.add_argument("--content-type", help="override the type guessed from the extension")
    upload_parser.set_defaults(func=cmd_upload)

    args = parser.parse_args(argv)
    args.dry_run = dry_run
    args.func(args)


if __name__ == "__main__":
    main()
