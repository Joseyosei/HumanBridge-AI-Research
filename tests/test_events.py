import json
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from live.events import search_events


class FakeResponse(BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.close()


class TicketmasterAdapterTests(unittest.TestCase):
    def test_no_key_returns_no_fabricated_events(self):
        with patch("live.events.urlopen") as open_url:
            result = search_events("painting", "Manchester", "GB", env={})
        self.assertEqual(result, {"configured": False, "events": []})
        open_url.assert_not_called()

    def test_maps_provider_listing_to_clickable_event(self):
        payload = {
            "_embedded": {
                "events": [{
                    "id": "real-id",
                    "name": "Community Art Night",
                    "url": "https://www.ticketmaster.co.uk/event/real-id",
                    "dates": {"start": {"dateTime": "2027-02-03T18:00:00Z"}},
                    "priceRanges": [{"currency": "GBP", "min": 0, "max": 12}],
                    "_embedded": {"venues": [{
                        "name": "Example Hall",
                        "city": {"name": "Manchester"},
                        "country": {"name": "United Kingdom"},
                    }]},
                }]
            }
        }
        with patch("live.events.urlopen", return_value=FakeResponse(json.dumps(payload).encode())) as open_url:
            result = search_events("painting", "Manchester", "GB", env={"TICKETMASTER_API_KEY": "test-key"})
        self.assertTrue(result["configured"])
        self.assertEqual(len(result["events"]), 1)
        event = result["events"][0]
        self.assertEqual(event["title"], "Community Art Night")
        self.assertEqual(event["url"], "https://www.ticketmaster.co.uk/event/real-id")
        self.assertEqual(event["venue"], "Example Hall")
        self.assertEqual(event["price"], "GBP 0–12")
        params = parse_qs(urlsplit(open_url.call_args.args[0].full_url).query)
        self.assertEqual(params["city"], ["Manchester"])
        self.assertEqual(params["countryCode"], ["GB"])
        self.assertEqual(params["sort"], ["eventDate,date.asc"])

    def test_rejects_non_https_or_unrelated_event_links(self):
        payload = {
            "_embedded": {
                "events": [{
                    "id": "unsafe",
                    "name": "Untrusted link",
                    "url": "https://example.org/event",
                    "dates": {"start": {"localDate": "2027-02-03"}},
                }]
            }
        }
        with patch("live.events.urlopen", return_value=FakeResponse(json.dumps(payload).encode())):
            result = search_events("art", "Manchester", "GB", env={"TICKETMASTER_API_KEY": "test-key"})
        self.assertEqual(result["events"], [])

    def test_requires_coarse_location_and_country(self):
        with self.assertRaises(ValueError):
            search_events("art", "", "GB", env={"TICKETMASTER_API_KEY": "test-key"})
        with self.assertRaises(ValueError):
            search_events("art", "Manchester", "not-a-code", env={"TICKETMASTER_API_KEY": "test-key"})


if __name__ == "__main__":
    unittest.main()
