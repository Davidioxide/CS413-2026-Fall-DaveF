import unittest
from pathlib import Path


ROOT = Path(__file__).parents[1]


class ClientAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "index.html").read_text()
        cls.js = (ROOT / "app.js").read_text()
        cls.css = (ROOT / "style.css").read_text()

    def test_required_controls_and_assets_exist(self):
        for control in ("start", "step", "play", "next", "reset", "speed"):
            self.assertIn(f'id="{control}"', self.html)
        self.assertIn('href="style.css"', self.html)
        self.assertIn('src="app.js"', self.html)

    def test_board_uses_textual_q_and_dot_representation(self):
        self.assertIn("?'Q':'.'", self.js)
        self.assertNotIn("♛", self.js)
        self.assertIn("monospace", self.css)

    def test_next_solution_requests_one_event_at_a_time(self):
        self.assertIn("document.querySelector('#next').onclick", self.js)
        self.assertIn("fetchEvents(1)", self.js)

    def test_event_styles_are_present(self):
        for event in ("try", "place", "reject", "backtrack", "solution"):
            self.assertIn(f".{event}", self.css)


if __name__ == "__main__":
    unittest.main()
