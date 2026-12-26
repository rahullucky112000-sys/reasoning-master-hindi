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

    def test_generated_answers_appear_in_explanations(self):
        rng = random.Random(7721)
        for category, fn in GEN.GENERATORS.items():
            for row in fn(rng, 100):
                answer = row["options"][row["correct_option"]]
                if category == "Non-Verbal Reasoning":
                    self.assertIn(answer.split()[-1], row["explanation_hi"], row)
                else:
                    self.assertIn(answer, row["explanation_hi"], (category, row))

    def test_analogy_answer_uses_same_multiplier(self):
        import re
        for row in GEN.generate_analogy(random.Random(91), 100):
            a, b, c = map(int, re.search(r"(\d+) : (\d+) :: (\d+) : \?", row["question_hi"]).groups())
            self.assertEqual(int(row["options"][row["correct_option"]]), c * (b // a))

    def test_math_answer_key_is_arithmetically_correct(self):
        import re
        for row in GEN.generate_math(random.Random(92), 100):
            a, op, b = re.search(r"(\d+) ([+×-]) (\d+)", row["question_hi"]).groups()
            a, b = int(a), int(b)
            expected = a+b if op == "+" else a-b if op == "-" else a*b
            self.assertEqual(int(row["options"][row["correct_option"]]), expected)

    def test_puzzle_answer_key_reverses_the_operation(self):
        import re
        for row in GEN.generate_puzzles(random.Random(93), 100):
            b, c, total = map(int, re.search(r"में (\d+) का (\d+) गुना जोड़ने पर (\d+)", row["question_hi"]).groups())
            self.assertEqual(int(row["options"][row["correct_option"]]), total-b*c)

    def test_classification_has_large_unique_pool_and_valid_rule(self):
        rows = GEN.generate_classification(random.Random(445), 10000)
        self.assertEqual(len({r["question_hi"] for r in rows}), 10000)
        for row in rows:
            nums = [int(x) for x in row["options"]]
            answer = int(row["options"][row["correct_option"]])
            explanation = row["explanation_hi"]
            if "पूरी तरह विभाजित" in explanation:
                import re
                divisor = int(re.search(r"(\\d+) से पूरी तरह विभाजित", explanation).group(1))
                self.assertNotEqual(answer % divisor, 0)
                self.assertEqual(sum(v % divisor == 0 for v in nums), 3)

if __name__ == "__main__":
    unittest.main()
