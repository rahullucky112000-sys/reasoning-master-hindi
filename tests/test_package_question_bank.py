import gzip, importlib.util, json, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("package_question_bank", ROOT / "tools" / "package_question_bank.py")
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)

class PackageQuestionBankTests(unittest.TestCase):
    def test_packages_categories_into_deterministic_gzip_shards(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "questions.jsonl"
            rows = [
                {"category":"Number Series","question_hi":f"प्रश्न {i}","options":["a","b","c","d"],"correct_option":0,"explanation_hi":"हल"}
                for i in range(5)
            ] + [
                {"category":"Analogy","question_hi":f"संबंध {i}","options":["a","b","c","d"],"correct_option":1,"explanation_hi":"हल"}
                for i in range(3)
            ]
            source.write_text("".join(json.dumps(x, ensure_ascii=False)+"\n" for x in rows), encoding="utf-8")
            out = root / "out"
            manifest = MOD.package(source, out, shard_size=2)
            self.assertEqual(manifest["total_questions"], 8)
            self.assertEqual(manifest["categories"], {"Analogy":3,"Number Series":5})
            self.assertEqual(len(manifest["shards"]), 5)
            for shard in manifest["shards"]:
                data = gzip.decompress((out / shard["path"]).read_bytes())
                self.assertEqual(len(json.loads(data)), shard["count"])
            first = (out / manifest["shards"][0]["path"]).read_bytes()
            MOD.package(source, out, shard_size=2)
            self.assertEqual(first, (out / manifest["shards"][0]["path"]).read_bytes())

    def test_rejects_empty_bank(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "empty.jsonl"
            source.write_text("", encoding="utf-8")
            with self.assertRaises(ValueError):
                MOD.package(source, Path(tmp) / "out")

if __name__ == "__main__":
    unittest.main()
