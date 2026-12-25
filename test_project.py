import unittest
from unittest.mock import Mock
from app import create_app
from analyze import summary
from timeline import timeline, DatastoreFeed


class Tests(unittest.TestCase):
    def test_merge_against_full_sort(self):
        for size in (0, 1, 29, 30, 31, 59, 60, 100):
            authors = [str(i) for i in range(size)] + ["self"]
            rows = [dict(author=authors[i % len(authors)], created=i)
                    for i in reversed(range(400))]
            for limit in (1, 20, 100):
                with self.subTest(size=size, limit=limit):
                    calls = []

                    def fetch(group, count):
                        calls.append(group)
                        self.assertLessEqual(len(group), 30)
                        return [p for p in rows if p["author"] in group][:count]

                    result = timeline("self", authors * 2, fetch, limit)
                    self.assertEqual(result, rows[:limit])
                    self.assertEqual(len(calls), size // 30 + 1)

    def test_empty(self):
        self.assertEqual(timeline("u", [], lambda group, limit: []), [])

    def test_missing_user(self):
        client = Mock()
        client.get.return_value = None
        self.assertEqual(DatastoreFeed(client).follows("unknown"), [])

    def test_demo(self):
        client = create_app().test_client()
        r = client.get("/api/timeline?user=demo")
        self.assertEqual(r.json["count"], 20)
        self.assertEqual(r.json["items"][0]["author"], "demo")
        self.assertIn("Server-Timing", r.headers)
        for args in ("", "user=a&limit=0", "user=a&limit=101", "user=a&limit=x"):
            self.assertEqual(client.get("/api/timeline?" + args).status_code, 400)
        self.assertEqual(client.post("/admin/seed").status_code, 404)

    def test_measurements(self):
        m = summary()
        self.assertEqual((len(m), m.requests.sum(), m.failures.sum()), (67, 63306, 65))
        for name, row in m.iterrows():
            self.assertEqual(row.instances, int(name[7]) if name.startswith("part2") else 1)
        self.assertAlmostEqual(m.loc["part1_f100", "server_ms"], 1901.1)
        self.assertAlmostEqual(m.loc["part3_f100", "server_ms"], 95.6)
