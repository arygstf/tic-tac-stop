"""How messages travel: one JSON object per line, UTF-8, ending in a newline.
See docs/design.md for the list of messages."""

import json

MAX_LINE = 8192


class ProtocolError(Exception):
    pass


def encode(message):
    return (json.dumps(message) + "\n").encode("utf-8")


class LineDecoder:
    """TCP is a stream: one recv() may contain half a message or three
    messages. Feed the raw bytes in, get complete messages out."""

    def __init__(self):
        self._buffer = b""

    def feed(self, data):
        self._buffer += data
        *lines, self._buffer = self._buffer.split(b"\n")
        if len(self._buffer) > MAX_LINE or any(len(l) > MAX_LINE for l in lines):
            raise ProtocolError("message too long")
        messages = []
        for line in lines:
            try:
                message = json.loads(line.decode("utf-8"))
            except (ValueError, RecursionError):
                raise ProtocolError("message is not valid JSON") from None
            if not isinstance(message, dict):
                raise ProtocolError("message must be a JSON object")
            messages.append(message)
        return messages
