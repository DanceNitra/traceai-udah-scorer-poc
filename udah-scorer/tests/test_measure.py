import unittest

from udah_scorer import trajectory_v3_ultra as core
from udah_scorer.measure import measure_text

RU = ("Хотя недавние рыночные данные демонстрируют устойчивый рост, основные риски сохраняются. "
      "Сторонники считают, что необходимо начать сокращение; противники подчеркивают риски.")
EN_LINES = ("memory model drift session\nmemory model drift turn\n"
            "memory model drift session")
EN_ONE_REPEAT = ("Although recent market data shows steady growth, core risks remain. Dr. Smith said costs "
                 "may rise; while opponents emphasize that layoffs destroy team stability and raise risks.")
EN_NO_STOP = "this has many words but no full stops at all so the splitter sees one sentence only here"


class Measurement(unittest.TestCase):
    def test_cyrillic_is_silent(self):
        m = measure_text(RU)
        for k in "UDA":
            self.assertIsNone(m[k]["value"], k)
            self.assertEqual(m[k]["confidence"], "failed", k)

    def test_measured_text_is_high(self):
        m = measure_text(EN_LINES)
        self.assertEqual(m["U"]["confidence"], "high")
        self.assertIsNotNone(m["U"]["value"])

    def test_default_share_is_reported(self):
        u = measure_text(EN_ONE_REPEAT)["U"]
        self.assertEqual(u["confidence"], "degraded")
        self.assertGreater(u["provenance"]["default_share"], 0.5)
        self.assertLess(u["provenance"]["u_measured_terms_only"], u["value"])

    def test_single_sentence_a_is_degraded(self):
        a = measure_text(EN_NO_STOP)["A"]
        self.assertEqual(a["confidence"], "degraded")
        self.assertEqual(measure_text(EN_NO_STOP)["U"]["confidence"], "failed")

    def test_values_equal_core(self):
        for text in (EN_LINES, EN_ONE_REPEAT, EN_NO_STOP):
            m = measure_text(text)
            u, d, a, _ = core.score_text(text)
            for key, ref in (("U", u), ("D", d), ("A", a)):
                if m[key]["value"] is not None:
                    self.assertEqual(m[key]["value"], ref, key)

    def test_defect_still_reproduces(self):
        # control: if the core ever reads Cyrillic, the silent case above stops testing anything
        self.assertEqual(core.extract_terms(RU), [])
        self.assertEqual(core.compute_u(RU), 1.0)


if __name__ == "__main__":
    unittest.main()
