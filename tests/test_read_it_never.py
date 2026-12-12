import os, pathlib, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import read_it_never as rin

class Parse(unittest.TestCase):
    def test_demo_html_folders_and_dates(self):
        marks = rin.parse(rin.DEMO_HTML)
        self.assertEqual(len(marks), 6)
        self.assertEqual(marks[0]["folder"], "Read Later")
        self.assertIsNotNone(marks[0]["when"])

    def test_duplicates_and_debt(self):
        r = rin.analyze(rin.parse(rin.DEMO_HTML))
        self.assertEqual(r["duplicates"], 1)
        self.assertGreater(r["reading_debt_hours"], 0)
        self.assertEqual(r["insecure_http"], 1)

    def test_demo_scale(self):
        r = rin.analyze(rin._demo_bookmarks())
        self.assertEqual(r["bookmarks"], 241)
        self.assertGreater(r["night_saves"], 0)

class Privacy(unittest.TestCase):
    def test_no_network_code(self):
        src = pathlib.Path(rin.__file__).read_text()
        for banned in ("socket", "urllib.request", "requests", "http.client"):
            self.assertNotIn(banned, src)

if __name__ == "__main__":
    unittest.main()
