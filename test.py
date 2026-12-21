import unittest
from engine import Engine, meta, LANG, torch


class ScratchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        cls.engine = Engine()

    def test_architecture(self):
        for name, net in [("news", self.engine.news), ("chat", self.engine.chat)]:
            self.assertEqual(
                sum(p.numel() for p in net.parameters()), meta(name)["parameters"]
            )
            self.assertFalse(net.training)

    def test_tense(self):
        for x, word in [
            ("Kal meeting cancel ho gayi thi.", "yesterday"),
            ("Kal meeting hogi.", "tomorrow"),
        ]:
            self.assertIn(word, self.engine.translate(x, "English")["output"].lower())

    def test_mixed(self):
        for x in [
            "আজ আমার meeting আছে।",
            "Aaj amar meeting ache",
            "Aaj meri meeting hai.",
        ]:
            self.assertEqual(
                self.engine.translate(x, "English")["output"], "I have a meeting today."
            )

    def test_languages(self):
        outputs = [
            self.engine.translate("Kal meeting cancel ho gayi thi.", lang)
            for lang in LANG
        ]
        self.assertTrue(all(r["model"] == "Conversation" for r in outputs))
        self.assertEqual(len({r["output"] for r in outputs}), 3)

    def test_time_and_link(self):
        r = self.engine.translate(
            "Kal I have a meeting at 3 PM. https://sample.org/ghar", "English"
        )
        self.assertIn("3 PM", r["output"])
        self.assertIn("https://sample.org/ghar", r["output"])

    def test_unknown(self):
        r = self.engine.translate("zxqv unknown domain example 98", "English")
        self.assertEqual(r["model"], "Outside coverage")
        self.assertTrue(r["note"])

    def test_single_word(self):
        self.assertEqual(
            self.engine.translate("meeting", "English")["model"], "Glossary"
        )
        self.assertEqual(self.engine.translate("kal", "English")["model"], "Ambiguous")

    def test_site_examples(self):
        for phrase in [
            "आज शाम meeting है, please bring the report.",
            "Kal mera exam ache.",
            "Mujhe help chahiye.",
            "Tumi ki homework complete korecho?",
            "Please send the report আগামীকাল।",
        ]:
            with self.subTest(phrase=phrase):
                r = self.engine.translate(phrase, "English")
                self.assertEqual(r["model"], "Conversation", r)

    def test_three_targets(self):
        self.assertEqual(set(LANG), {"English", "Hindi", "Bengali"})
        for lang in ["German", "French", "Vietnamese", "Spanish"]:
            with self.assertRaises(ValueError):
                self.engine.translate("hello", lang)

    def test_partial(self):
        r = self.engine.translate("hi ami ami helllo", "Hindi")
        self.assertEqual(r["model"], "Word hints")
        self.assertIn("नमस्ते", r["output"])
        self.assertIn("मैं", r["output"])
        self.assertIn("Repeated words", r["note"])
        self.assertIn("Repeated letters", r["note"])
        self.assertEqual(self.engine.translate("helllo", "Hindi")["output"], "नमस्ते।")

    def test_extended_phrases(self):
        for phrase, output in [
            ("Tumi ki homework complete korecho?", "Have you finished the homework?"),
            ("Kal mera exam ache", "I have an exam tomorrow."),
            ("Bhai please amake help koro", "Brother, please help me."),
            ("Ami actually confused achi", "I am actually confused."),
            ("Hello ami bhalo achi", "Hello. I am fine."),
            ("আপনি কেমন আছেন", "How are you?"),
            ("I'm busy", "I am busy."),
            ("Hi mera naam Abir hai", "Hello. My name is Abir."),
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(
                    self.engine.translate(phrase, "English")["output"], output
                )

    def test_negation_across_scripts(self):
        for phrase in [
            "Ami ajke office jabo na",
            "আমি আজ office যাব না।",
            "मैं आज office नहीं जाऊँगा।",
            "I will not go to the office today",
        ]:
            for lang, output in zip(
                LANG,
                [
                    "I will not go to the office today.",
                    "मैं आज दफ़्तर नहीं जाऊँगा।",
                    "আমি আজ অফিস যাব না।",
                ],
            ):
                with self.subTest(phrase=phrase, target=lang):
                    self.assertEqual(
                        self.engine.translate(phrase, lang)["output"], output
                    )
        self.assertEqual(
            self.engine.translate("Ami ajke office jabo", "English")["output"],
            "I will go to the office today.",
        )

    def test_learned_hints(self):
        for target, table in self.engine.word_model["tables"].items():
            self.assertGreater(len(table), 100)
        self.assertEqual(self.engine.word_model["spell"]["aabar"], "আবার")
        self.assertIn("আবার", self.engine.translate("aabar", "Bengali")["output"])

    def test_informal_bengali(self):
        for x in [
            "Tui chinbi nahh",
            '"Tui chinbi nahh"',
            "তুই চিনবি না।",
            "TUI chinbi naaa!",
            "তুই chinbi nah",
            "Tui chinbina",
            "তুই চিনবিনা",
        ]:
            for lang, expected in zip(
                LANG, ["You won’t recognize them.", "तू नहीं पहचानेगा।", "তুই চিনবি না।"]
            ):
                with self.subTest(x=x, lang=lang):
                    r = self.engine.translate(x, lang)
                    self.assertEqual(r["model"], "Conversation")
                    self.assertEqual(r["output"], expected)
                    if lang == "English":
                        self.assertIn("unstated", r["note"])

    def test_informal_contrast(self):
        for x, expected in [
            ("tui chinbi", "You will recognize them."),
            ("tui amake chinbi nah", "You won’t recognize me."),
            ("তুই আমাকে চিনবি?", "Will you recognize me?"),
            ("tumi eta chinbe na", "You won’t recognize it."),
            ("Tui bujhbi nahh", "You won’t understand."),
            ("তুই যাবি না", "You won’t go."),
            ("Tui ashbi?", "Will you come?"),
            ("Tui ki amake chinbi na?", "Won’t you recognize me?"),
            ("Ami ajke office jabo nahh", "I will not go to the office today."),
        ]:
            with self.subTest(x=x):
                r = self.engine.translate(x, "English")
                self.assertEqual(r["output"], expected)
                if "amake" in x:
                    self.assertEqual(r["note"], "")
        from tokenizer import source

        self.assertEqual(source("nahh"), "nahh")

    def test_boundaries(self):
        for s, t in [("", "Hindi"), ("hi", "None"), ("x" * 501, "English")]:
            with self.assertRaises(ValueError):
                self.engine.translate(s, t)


if __name__ == "__main__":
    unittest.main()
