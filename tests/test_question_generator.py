import importlib.util
import random
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("generator", ROOT / "tools" / "generate_questions.py")
GEN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GEN)

class GeneratorTests(unittest.TestCase):
    def test_all_templates_emit_valid_four_option_questions(self):
        rng = random.Random(44117)
        for category, fn in GEN.GENERATORS.items():
            rows = fn(rng, 250)
            self.assertEqual(len(rows), 250, category)
            for row in rows:
                self.assertEqual(row["category"], category)
                self.assertEqual(len(row["options"]), 4)
                self.assertEqual(len(set(row["options"])), 4)
                self.assertIn(row["correct_option"], range(4))
                self.assertTrue(row["question_hi"].strip())
                self.assertTrue(row["explanation_hi"].strip())
                self.assertEqual(row["source_type"], "generated")

    def test_number_series_answer_is_next_arithmetic_term(self):
        rng = random.Random(19)
        rows = GEN.generate_number_series(rng, 100)
        for row in rows:
            seq = [int(x.strip()) for x in row["question_hi"].split(":")[1].split(",")[:-1]]
            answer = int(row["options"][row["correct_option"]])
            self.assertEqual(answer - seq[-1], seq[1] - seq[0])

    def test_missing_number_answer_follows_constant_difference(self):
        rng = random.Random(23)
        rows = GEN.generate_missing_numbers(rng, 100)
        for row in rows:
            vals = row["question_hi"].split(":")[1].split(",")
            idx = vals.index(" ?") if " ?" in vals else vals.index("?")
            seq = [None if j == idx else int(v.strip()) for j, v in enumerate(vals)]
            known_pairs = [(j, v) for j, v in enumerate(seq) if v is not None]
            (j0, v0), (j1, v1) = known_pairs[:2]
            d = (v1 - v0) // (j1 - j0)
            expected = v0 + d * (idx - j0)
            self.assertEqual(int(row["options"][row["correct_option"]]), expected)

    def test_deterministic_generation(self):
        a = GEN.generate_coding(random.Random(123), 50)
        b = GEN.generate_coding(random.Random(123), 50)
        self.assertEqual(a, b)

if __name__ == "__main__":
    unittest.main()
