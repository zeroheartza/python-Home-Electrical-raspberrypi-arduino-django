import unittest
from datetime import datetime, timezone

from mqtt_to_influx import parse_message

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


class ParseMessageTest(unittest.TestCase):
    def test_reading_becomes_point(self):
        point = parse_message("home/power/node1", b"  123.45", now=NOW)
        self.assertEqual(point, {
            "measurement": "power",
            "tags": {"device": "node1"},
            "time": "2026-01-01T12:00:00+00:00",
            "fields": {"value": 123.45},
        })

    def test_device_tag_is_last_topic_segment(self):
        self.assertEqual(parse_message("a/b/kitchen", b"5", now=NOW)["tags"]["device"], "kitchen")
        self.assertEqual(parse_message("single", b"5", now=NOW)["tags"]["device"], "single")

    def test_bad_payloads_are_skipped(self):
        for payload in (b"", b"abc", b"nan", b"-3", b"\xff\xfe"):
            with self.subTest(payload=payload):
                self.assertIsNone(parse_message("home/power/node1", payload, now=NOW))

    def test_zero_watts_is_valid(self):
        self.assertEqual(parse_message("home/power/n", b"0.00", now=NOW)["fields"]["value"], 0.0)


if __name__ == "__main__":
    unittest.main()
