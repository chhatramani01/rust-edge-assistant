#!/usr/bin/env python3
"""Send bounded text through the ESP32-S3 router, then to the desktop assistant.

The board's class prediction is advisory. Only the original user request is
submitted to /api/chat; the bridge never calls tools or grants approvals.
"""

import argparse
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

MAX_INPUT_BYTES = 192
MAX_RESPONSE_BYTES = 4096
LABELS = (
    "workspace_list", "workspace_read", "workspace_search", "website_fetch",
    "dataset_info", "watch_add", "watch_check", "plugin_call", "calculate",
    "general_qa", "clarify", "unsupported",
)


def positive_finite_seconds(value):
    try:
        seconds = float(value)
    except (TypeError, ValueError) as exc:
        raise argparse.ArgumentTypeError("Timeout must be a positive finite number of seconds.") from exc
    if not math.isfinite(seconds) or seconds <= 0:
        raise argparse.ArgumentTypeError("Timeout must be a positive finite number of seconds.")
    return seconds


def encode_message(text):
    if not text or not text.strip():
        raise ValueError("Enter a nonempty request.")
    try:
        data = text.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError("The MCU router accepts ASCII only; use the desktop UI for other text.") from exc
    if len(data) > MAX_INPUT_BYTES:
        raise ValueError(f"The MCU router accepts at most {MAX_INPUT_BYTES} bytes; use the desktop UI for longer text.")
    if any(value != 9 and not 32 <= value <= 126 for value in data):
        raise ValueError("Requests must be one line without control characters.")
    return data


def api_endpoint(base_url):
    parsed = urllib.parse.urlsplit(base_url)
    if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost"}
            or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment or parsed.path not in {"", "/"}):
        raise ValueError("--api-url must be a local http://127.0.0.1:PORT or http://localhost:PORT address.")
    # Reading .port also validates malformed ports.
    if parsed.port is not None and not 1 <= parsed.port <= 65535:
        raise ValueError("Invalid API port.")
    return base_url.rstrip("/") + "/api/chat"


def exchange(port, payload, timeout=10.0, expected=("route", "error")):
    port.write(payload + b"\n")
    port.flush()
    deadline = time.monotonic() + timeout
    pending = bytearray()
    while time.monotonic() < deadline:
        chunk = port.read_until(b"\n", MAX_RESPONSE_BYTES + 1 - len(pending))
        if not chunk:
            continue
        pending.extend(chunk)
        if len(pending) > MAX_RESPONSE_BYTES:
            raise RuntimeError("Serial response exceeded the 4096-byte limit.")
        if not pending.endswith(b"\n"):
            continue
        try:
            reply = json.loads(pending)
        except (ValueError, UnicodeDecodeError):
            pending.clear()  # ROM boot messages are not protocol replies.
            continue
        pending.clear()
        if not isinstance(reply, dict):
            continue
        if reply.get("type") == "fatal":
            raise RuntimeError(f"Board reported a fatal error: {reply.get('error')}")
        if reply.get("protocol") == 1 and reply.get("type") in expected:
            return reply
    raise TimeoutError("No valid board response. Check the native USB port, firmware and cable.")


def validate_route(reply):
    if reply.get("type") == "error":
        raise ValueError(f"Board rejected the request: {reply.get('error')}")
    class_id = reply.get("class_id")
    if (type(class_id) is not int or not 0 <= class_id < len(LABELS)
            or reply.get("route") != LABELS[class_id] or reply.get("advisory") is not True):
        raise RuntimeError("Board returned an incompatible route response.")
    for key in ("confidence", "margin"):
        value = reply.get(key)
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
            raise RuntimeError(f"Board returned invalid {key}.")
    return reply


def handshake(port, timeout):
    """Allow boot-time loss of the first request without changing device state."""
    for attempt in range(3):
        try:
            return exchange(port, b":info", timeout / 3, ("info",))
        except TimeoutError:
            if attempt == 2:
                raise


def ask_desktop(endpoint, message, timeout=300.0):
    request = urllib.request.Request(
        endpoint,
        data=json.dumps({"message": message}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    # The desktop endpoint is local. Ignore proxy environment variables for it.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            raise urllib.error.HTTPError(req.full_url, code, "Desktop API redirects are disabled", headers, fp)

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=timeout) as response:
        body = response.read(2 * 1024 * 1024 + 1)
    if len(body) > 2 * 1024 * 1024:
        raise RuntimeError("Desktop API response exceeded 2 MiB.")
    reply = json.loads(body)
    if not isinstance(reply, dict):
        raise RuntimeError("Desktop API returned an unexpected response.")
    return reply


def smoke_test(port, timeout):
    """Explicit physical-board checks. This function is not run during packaging."""
    info = handshake(port, timeout)
    if (info.get("chip") != "esp32s3" or info.get("max_bytes") != MAX_INPUT_BYTES
            or info.get("classes") != len(LABELS)):
        raise RuntimeError(f"Unexpected board info: {info}")
    exchange(port, b":ping", timeout, ("pong",))
    for payload, error in ((b"x" * 193, "input_too_long"), (b"\xc3\xa9", "ascii_required")):
        reply = exchange(port, payload, timeout, ("error",))
        if reply.get("error") != error:
            raise RuntimeError(f"Expected {error}, received {reply}")
    # Verify recovery after rejected frames; do not assert statistical accuracy.
    route = validate_route(exchange(port, b"list files in my workspace", timeout))
    print(json.dumps({"physical_smoke_test": "passed", "info": info, "sample_route": route}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, help="Native S3 USB serial port, e.g. /dev/ttyACM0 or COM5")
    parser.add_argument("--api-url", default="http://127.0.0.1:8765")
    parser.add_argument("--message", help="Send one request instead of starting an interactive prompt")
    parser.add_argument("--no-api", action="store_true", help="Only classify on the board")
    parser.add_argument("--smoke-test", action="store_true", help="Run explicit physical-board protocol checks without calling the API")
    parser.add_argument("--serial-timeout", type=positive_finite_seconds, default=10.0)
    parser.add_argument("--api-timeout", type=positive_finite_seconds, default=300.0,
                        help="Desktop HTTP timeout in seconds (default: 300); one request may include multiple model rounds")
    parser.add_argument("--verbose", action="store_true", help="Include desktop tool trace and sources")
    args = parser.parse_args()
    try:
        endpoint = api_endpoint(args.api_url)
        import serial
    except ImportError:
        parser.error("Install the bridge dependency: python -m pip install -r firmware/bridge/requirements.txt")
    except ValueError as exc:
        parser.error(str(exc))

    try:
        # Set control-line state before opening; do not deliberately reset a board
        # or ask it to enter its ROM download mode while starting the bridge.
        port = serial.Serial(port=None, baudrate=115200, timeout=0.2, write_timeout=3)
        port.dtr = False
        port.rts = False
        port.port = args.port
        port.open()
        with port:
            if args.smoke_test:
                smoke_test(port, args.serial_timeout)
                return 0
            info = handshake(port, args.serial_timeout)
            print(json.dumps(info), file=sys.stderr)
            while True:
                try:
                    message = args.message if args.message is not None else input("you> ")
                except EOFError:
                    return 0
                if message in {":quit", ":exit"}:
                    return 0
                try:
                    payload = encode_message(message)
                    if message in {":info", ":ping"}:
                        expected = ("info",) if message == ":info" else ("pong",)
                        print(json.dumps(exchange(port, payload, args.serial_timeout, expected)))
                        if args.message is not None:
                            return 0
                        continue
                    reply = exchange(port, payload, args.serial_timeout)
                    route = validate_route(reply)
                    print(json.dumps(route))
                    if not args.no_api:
                        answer = ask_desktop(endpoint, message, args.api_timeout)
                        print(answer.get("answer", json.dumps(answer, indent=2)))
                        if args.verbose:
                            print(json.dumps({key: answer.get(key) for key in ("mode", "sources", "tool_trace")}, indent=2))
                        if any(isinstance(item, dict) and isinstance(item.get("result"), dict)
                               and item["result"].get("approval_required")
                               for item in answer.get("tool_trace", [])):
                            print("Review the pending action in the desktop UI. This bridge does not grant approvals.")
                except (ValueError, RuntimeError, TimeoutError, urllib.error.URLError) as exc:
                    print(f"Error: {exc}", file=sys.stderr)
                    if args.message is not None:
                        return 1
                if args.message is not None:
                    return 0
    except (OSError, RuntimeError, TimeoutError, KeyboardInterrupt) as exc:
        print(f"Bridge stopped: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
