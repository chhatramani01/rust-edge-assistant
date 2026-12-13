import argparse
import json
import unittest
from collections import deque

import serial_bridge as bridge


class FakeSerial:
    def __init__(self, lines):
        self.lines = deque(lines)
        self.written = bytearray()

    def write(self, data):
        self.written.extend(data)

    def flush(self):
        pass

    def read_until(self, terminator, size):
        if not self.lines:
            return b""
        return self.lines.popleft()


class ProtocolTests(unittest.TestCase):
    def test_timeout_arguments_are_positive_and_finite(self):
        self.assertEqual(bridge.positive_finite_seconds("300"), 300.0)
        self.assertEqual(bridge.positive_finite_seconds("0.5"), 0.5)
        for value in ("0", "-1", "nan", "inf", "-inf", "not-a-number"):
            with self.subTest(value=value):
                with self.assertRaises(argparse.ArgumentTypeError):
                    bridge.positive_finite_seconds(value)

    def test_input_limits_prevent_multiline_or_truncated_request(self):
        self.assertEqual(bridge.encode_message("x" * 192), b"x" * 192)
        for text in ("x" * 193, "read\nsecret", "hello\x00", "café", "   "):
            with self.assertRaises(ValueError):
                bridge.encode_message(text)

    def test_proxy_or_remote_endpoints_are_not_accepted(self):
        self.assertEqual(bridge.api_endpoint("http://127.0.0.1:8765"), "http://127.0.0.1:8765/api/chat")
        for url in ("https://example.com", "http://127.0.0.1.evil.example", "http://user@localhost:8765", "http://localhost:8765/other"):
            with self.assertRaises(ValueError):
                bridge.api_endpoint(url)

    def test_rom_output_and_fragmented_json_are_handled(self):
        port = FakeSerial([b"ESP-ROM boot\n", b'{"type":"po', b'ng","protocol":1}\n'])
        self.assertEqual(bridge.exchange(port, b":ping", expected=("pong",))["type"], "pong")
        self.assertEqual(port.written, b":ping\n")

    def test_invalid_route_cannot_advance_to_desktop(self):
        valid = {"type": "route", "class_id": 0, "route": "workspace_list", "confidence": 0.5, "margin": 0.1, "advisory": True}
        self.assertEqual(bridge.validate_route(valid), valid)
        for change in ({"confidence": float("nan")}, {"advisory": False}, {"class_id": 99}, {"route": "delete_everything"}):
            with self.assertRaises(RuntimeError):
                bridge.validate_route({**valid, **change})
        with self.assertRaises(ValueError):
            bridge.validate_route({"type": "error", "error": "input_too_long"})


if __name__ == "__main__":
    unittest.main()
