"""Unit tests for message encoding."""

import unittest

from ttt.protocol import LineDecoder, ProtocolError, encode


class ProtocolTest(unittest.TestCase):
    def test_round_trip(self):
        msg = {"cmd": "move", "action": "place", "cell": 4}
        self.assertEqual(LineDecoder().feed(encode(msg)), [msg])

    def test_message_split_in_two(self):
        d, data = LineDecoder(), encode({"cmd": "ping"})
        self.assertEqual(d.feed(data[:5]), [])
        self.assertEqual(d.feed(data[5:]), [{"cmd": "ping"}])

    def test_two_messages_at_once(self):
        data = encode({"a": 1}) + encode({"a": 2})
        self.assertEqual(LineDecoder().feed(data), [{"a": 1}, {"a": 2}])

    def test_not_json(self):
        with self.assertRaises(ProtocolError):
            LineDecoder().feed(b"hello\n")

    def test_not_an_object(self):
        with self.assertRaises(ProtocolError):
            LineDecoder().feed(b"[1,2]\n")

    def test_too_long(self):
        with self.assertRaises(ProtocolError):
            LineDecoder().feed(b"a" * 9000)


if __name__ == "__main__":
    unittest.main()
