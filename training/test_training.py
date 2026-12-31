import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("arash_train", Path(__file__).with_name("train_lora.py"))
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

def row(domain, split, n):
    return {"messages":[{"role":"user","content":f"prompt {n}"},{"role":"assistant","content":f"answer {n}"}],
            "metadata":{"domain":domain,"split":split,"sourceLicense":"original-user-content"}}

class FakeTokenizer:
    eos_token_id = 99
    pad_token_id = 0

    def apply_chat_template(self, messages, tokenize, add_generation_prompt):
        assert tokenize is True
        assert add_generation_prompt is True
        return [10, 11, 12]

    def encode(self, text, add_special_tokens=False):
        assert add_special_tokens is False
        return [20, 21]


class TrainingDataTests(unittest.TestCase):
    def test_only_assistant_tokens_receive_training_loss(self):
        messages = [
            {"role": "system", "content": "system instruction"},
            {"role": "user", "content": "user prompt"},
            {"role": "assistant", "content": "approved answer"}
        ]
        features = MODULE.build_supervised_features(messages, FakeTokenizer(), max_length=8)
        self.assertEqual(features["input_ids"], [10, 11, 12, 20, 21, 99, 0, 0])
        self.assertEqual(features["labels"], [-100, -100, -100, 20, 21, 99, -100, -100])
        self.assertEqual(features["attention_mask"], [1, 1, 1, 1, 1, 1, 0, 0])

    def test_rejects_missing_final_assistant_target(self):
        messages = [{"role": "user", "content": "prompt"}]
        with self.assertRaisesRegex(ValueError, "assistant"):
            MODULE.build_supervised_features(messages, FakeTokenizer(), max_length=8)

    def test_valid_dataset_and_readiness(self):
        rows = [row("characters","train",i) for i in range(90)]
        rows += [row("characters","evaluation",i) for i in range(10)]
        train, evaluation, domains = MODULE.check_readiness(rows)
        self.assertEqual(len(train),90)
        self.assertEqual(len(evaluation),10)
        self.assertEqual(domains,{"characters":100})

    def test_rejects_small_dataset(self):
        with self.assertRaisesRegex(ValueError,"not ready"):
            MODULE.check_readiness([row("characters","train",1)])

    def test_rejects_missing_license(self):
        bad = row("motion","train",1)
        bad["metadata"].pop("sourceLicense")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"data.jsonl"
            path.write_text(json.dumps(bad)+"\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"license"):
                MODULE.load_and_validate(path)

    def test_rejects_invalid_split(self):
        bad = row("motion","validation",1)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"data.jsonl"
            path.write_text(json.dumps(bad)+"\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"split"):
                MODULE.load_and_validate(path)

if __name__ == "__main__":
    unittest.main()
