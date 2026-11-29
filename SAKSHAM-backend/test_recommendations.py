import unittest

from app import app, ml_model
from catalog import snapshot
from evaluate import metrics
from profile_input import validate
from ranking import Ranker, result
from unittest.mock import patch


class Verification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ranker = Ranker(snapshot(), ml_model)
        cls.profile = dict(education="bachelor", skills=["python", "sql"], roles=["backend"],
                           projects="Built a Flask service.", location="Shillong", mode="on-site")

    def test_metrics(self):
        labels = {1: 2, 2: 1, 3: 2}
        self.assertEqual(metrics([1, 2, 3], labels), (2 / 5, 1))
        labels = {i: (2 if i in (1, 11) else 0) for i in range(1, 12)}
        self.assertEqual(metrics(list(labels), labels), (1 / 5, 1 / 2))
        self.assertEqual(metrics([2], {2: 0}), (0, None))
        with self.assertRaises(ValueError):
            metrics([1, 2], {1: 0})

    def test_shared_filters(self):
        for method in ("legacy", "bm25", "embedding"):
            for flag, expected in [
                ({"mode": "remote", "require_mode": True}, {9, 10, 14, 21}),
                ({"require_roles": True}, {2}),
                ({"require_location": True}, {2, 16, 25}),
            ]:
                ranked = self.ranker.rank(validate(dict(self.profile, **flag)), method)
                self.assertEqual({r["id"] for r, _ in ranked}, expected)

    def test_endpoint(self):
        client = app.test_client()
        with patch("app.index_catalog", return_value=self.ranker):
            response = client.post("/recommendations", json=self.profile)
            self.assertEqual(response.status_code, 200)
            first = response.json["internships"][0]
            self.assertEqual(first["id"], 2)
            self.assertEqual(first["matched_skills"], ["python", "sql", "flask"])
            self.assertFalse(first["missing_skills"])
            empty = dict(self.profile, require_location=True, location="Kochi")
            self.assertEqual(client.post("/recommendations", json=empty).json["internships"], [])
            self.assertEqual(client.post("/recommendations", json={"skills": "python"}).status_code, 400)
        row = self.ranker.rows[1]
        p = validate(dict(self.profile, projects="", summary="Built a flaskless service"))
        item = result(p, row, .1)
        self.assertEqual(item["missing_skills"], ["flask"])
        self.assertIn("flask", item["explanation"])
        self.assertIsNone(item["application_url"])
