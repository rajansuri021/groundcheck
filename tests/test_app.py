import unittest
from pathlib import Path

import numpy as np
from streamlit.testing.v1 import AppTest
from checker import check


class AppTests(unittest.TestCase):
    def test_review_updates(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=20)
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "33.3%")
        app.selectbox[0].select("Supported").run()
        self.assertEqual(app.metric[0].value, "100%")
        app.text_area[1].set_value("").run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric), 0)
        app.button[0].click().run()
        self.assertEqual(app.metric[0].value, "100%")

    def test_similarity_can_rank_but_not_prove(self):
        # Fixed unit vectors avoid downloading MiniLM in CI.
        vectors = np.array([[1, 0], [0, 1], [0, 1]])
        result = check("Returns are free. Delivery is free.", "Shipping is free.",
                       embed=lambda texts: vectors)
        row = result["claims"][0]
        self.assertEqual(row["verdict"], "Unsupported")
        self.assertEqual(row["evidence"], "Delivery is free.")
