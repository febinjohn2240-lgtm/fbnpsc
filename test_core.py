import unittest

import psc_core as core


def good(**over):
    q = {
        "question": "Q?",
        "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
        "answer": "B",
        "topic": "Geography",
        "explanation": "because",
        "option_explanations": {"A": "x", "B": "y", "C": "z", "D": "w"},
        "related": [{"question": "r?", "answer": "r"}],
    }
    q.update(over)
    return q


class ParseTests(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(core.parse_json('{"a": 1}'), {"a": 1})

    def test_fenced(self):
        self.assertEqual(core.parse_json('```json\n{"a": 1}\n```'), {"a": 1})

    def test_stray_text(self):
        self.assertEqual(core.parse_json('Here you go: {"a": 1} hope it helps'), {"a": 1})

    def test_garbage_raises(self):
        with self.assertRaises(Exception):
            core.parse_json("no json here")


class CleanTests(unittest.TestCase):
    def test_valid(self):
        q = core.clean_question(good())
        self.assertEqual(q["answer"], "B")
        self.assertEqual(q["topic"], "Geography")

    def test_lowercase_and_dot_answer(self):
        self.assertEqual(core.clean_question(good(answer="c."))["answer"], "C")

    def test_bad_answers_rejected(self):
        for bad in ("", "AB", "E", "ANSWER", None):
            self.assertIsNone(core.clean_question(good(answer=bad)), bad)

    def test_missing_or_duplicate_options_rejected(self):
        self.assertIsNone(core.clean_question(good(options={"A": "a", "B": "b", "C": "c"})))
        self.assertIsNone(core.clean_question(good(options={"A": "a", "B": "a", "C": "c", "D": "d"})))
        self.assertIsNone(core.clean_question(good(question="  ")))

    def test_unknown_topic_falls_back(self):
        self.assertEqual(core.clean_question(good(topic="Nonsense"), "Geography")["topic"], "Geography")
        self.assertEqual(core.clean_question(good(topic="Nonsense"))["topic"], "General")

    def test_non_dict(self):
        self.assertIsNone(core.clean_question("text"))


class PromptTests(unittest.TestCase):
    def test_prompt_contents(self):
        p = core.build_prompt("Normal PSC Mains", "Geography", 7, "Hard", "English", False, ["old question"])
        self.assertIn("exactly 7", p)
        self.assertIn("old question", p)
        self.assertIn("empty array", p)
        self.assertIn("Main-exam", p)

    def test_random_lists_topics(self):
        p = core.build_prompt("Normal PSC Prelims", core.RANDOM, 1, "Easy", "Malayalam", True)
        self.assertIn("Kerala Renaissance", p)


class StatsTests(unittest.TestCase):
    def test_topic_stats_sorted_weakest_first(self):
        h = [
            {"subject": "A", "correct": True, "seconds": 10},
            {"subject": "B", "correct": False, "seconds": 20},
            {"subject": "B", "correct": True, "seconds": 30},
        ]
        rows = core.topic_stats(h)
        self.assertEqual([r["Topic"] for r in rows], ["B", "A"])
        self.assertEqual(rows[0]["Accuracy"], 50)
        self.assertEqual(rows[0]["Avg sec"], 25.0)

    def test_backup_validation(self):
        ok = {"history": [{"correct": True}], "mistakes": [good()], "bookmarks": []}
        self.assertIsNotNone(core.validate_backup(ok))
        self.assertIsNone(core.validate_backup({"history": "x"}))
        self.assertIsNone(core.validate_backup({"mistakes": [{"question": "only"}]}))
        self.assertIsNone(core.validate_backup([]))


if __name__ == "__main__":
    unittest.main()
