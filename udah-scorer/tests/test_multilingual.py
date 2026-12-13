import unittest

from udah_scorer import multilingual as ML
from udah_scorer import trajectory_v3_ultra as core
from udah_scorer.measure import measure_text

RU = ("Совет директоров обсудил искусственный интеллект. Сторонники считают, что искусственный "
      "интеллект снизит расходы. Противники считают, что искусственный интеллект несет риски "
      "утечки данных. Совет директоров решил начать пилотный проект.")
KATA = "ジンコウチノウヲドウニュウスル。ジンコウチノウハリスクガアル。ジンコウチノウノパイロットヲハジメル。"


class Extension(unittest.TestCase):
    def test_presplit_keeps_abbreviations(self):
        out = ML.presplit("Dr. Smith said so. Costs rose! Then what? Fine.")
        self.assertEqual(out, "Dr. Smith said so.\nCosts rose!\nThen what?\nFine.")

    def test_cyrillic_is_measured_when_extended(self):
        m = measure_text(RU, extended=True)
        self.assertIsNotNone(m["U"]["value"])
        self.assertNotEqual(m["U"]["confidence"], "failed")
        self.assertEqual(m["D"]["confidence"], "high")
        self.assertEqual(m["A"]["confidence"], "failed")
        self.assertEqual(m["U"]["provenance"]["n_sentences"], 4)

    def test_katakana_terms(self):
        terms = ML.extract_terms_any(ML.presplit(KATA))
        self.assertTrue(any("ジンコウ" in t for t in terms))
        self.assertIsNotNone(measure_text(KATA, extended=True)["U"]["value"])

    def test_extended_values_are_core_values(self):
        split, terms = ML.prepare(RU)
        m = measure_text(RU, extended=True)
        self.assertEqual(m["U"]["value"], core.compute_u(split, terms))
        self.assertEqual(m["D"]["value"], core.compute_d(split, terms))

    def test_default_mode_is_unchanged(self):
        self.assertIsNone(measure_text(RU)["U"]["value"])

    def test_defect_still_reproduces(self):
        # control: the core alone still reads no Cyrillic term and no English full stop
        self.assertEqual(core.extract_terms(RU), [])
        self.assertEqual(len(core.split_sentences("One. Two. Three.")), 1)


if __name__ == "__main__":
    unittest.main()
