import unittest

from checker import check, split_claims
from examples import POLICY, EXAMPLES


class CheckerTests(unittest.TestCase):
    def test_examples(self):
        expected = {
            "Mixed": ["Supported", "Contradicted", "Unsupported"],
            "Supported": ["Supported"] * 3,
            "Unsupported": ["Unsupported"],
            "Contradiction": ["Contradicted"],
            "Off topic": ["Off topic"],
        }
        for name, verdicts in expected.items():
            with self.subTest(name=name):
                rows = check(POLICY, EXAMPLES[name])["claims"]
                self.assertEqual([row["verdict"] for row in rows], verdicts)

    def test_score_and_required_facts(self):
        facts = split_claims(POLICY)
        result = check(POLICY, EXAMPLES["Mixed"], facts)
        self.assertEqual(result["score"], 33.3)
        self.assertEqual(result["missing"], facts[1:])
        self.assertEqual(result["claims"][1]["evidence"], facts[1])
        self.assertEqual(check(POLICY, EXAMPLES["Supported"], facts)["missing"], [])

    def test_split_and_decimal(self):
        result = check("Shipping costs $4.50. A receipt is required.",
                       "Shipping costs $4.50 and a receipt is not required.")
        self.assertEqual([r["verdict"] for r in result["claims"]], ["Supported", "Contradicted"])

    def test_unverified_details(self):
        for answer in ("Shipping is free.", "Refunds take 5 days.", "Refunds take 5 business hours.",
                       "A digital receipt is required."):
            self.assertEqual(check(POLICY, answer)["claims"][0]["verdict"], "Unsupported")

    def test_missing_condition(self):
        report = check("Returns are allowed for unopened products.", "Returns are allowed.")
        self.assertEqual(report["claims"][0]["verdict"], "Unsupported")

    def test_exact_evidence_wins(self):
        result = check("Trials last 7 days. Trials last 14 days.", "Trials last 14 days.")
        self.assertEqual(result["score"], 100)

    def test_empty_input(self):
        for args in [("", POLICY), (POLICY, "   ")]:
            with self.assertRaises(ValueError):
                check(*args)
