"""Synthetic returns with separate winner and candidate fields."""

import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import build  # noqa: E402
import contestation  # noqa: E402
import mandates  # noqa: E402


class AnalysisTests(unittest.TestCase):
    def test_candidate_totals(self):
        raw = pd.DataFrame(
            {
                "Year": 2019,
                "निर्वाचित पद": "प्रधान (ग्राम पंचायत)",
                "जनपद": "D",
                "विकास खण्‍ड": "B",
                "ग्राम पंचायत": ["1-A"] * 3 + ["2-A"] * 3,
                "क्रमांक": [1, 2, 3] * 2,
                "आरक्षण स्थिति": "महिला",
                "विजयी प्रत्‍याशी का नाम": "X",
                "प्रथम रनर अप प्रत्‍याशी का नाम": "Y",
                "अभ्‍यर्थी का नाम": ["X", "Y", "Z"] * 2,
                "पिता/पति का नाम": "P",
                "प्राप्‍त मत": 50,
                "प्राप्‍त मत.1": 30,
                "प्राप्‍त मत.2": [50, 30, 20, 49, 30, 20],
            }
        )
        d = build.uttarakhand(raw)
        self.assertEqual(d.seat_id.nunique(), 2)
        self.assertEqual(d.votes.iloc[:3].tolist(), [50, 30, 20])
        self.assertTrue(d.votes.iloc[3:].isna().all())
        self.assertEqual(mandates.per_seat(d).win.tolist(), [0.5])
        self.assertAlmostEqual(
            contestation.seat_frame(d).eff_n.dropna().item(), 1 / 0.38
        )

    def test_incomplete_votes(self):
        d = pd.DataFrame(
            dict(
                seat_id=["a", "a", "b", "b", "b"],
                state="UP",
                votes=[20, None, 50, 30, 20],
            )
        )
        ps = mandates.per_seat(d)
        self.assertEqual(ps.index.tolist(), ["b"])
        self.assertFalse(ps.below_half.item())

    def test_partial_up_group(self):
        rows = pd.DataFrame(
            {
                "seat": [1, 2, 2, 2, 3],
                "result": ["विजेता", "विजेता", "", "", "विजेता"],
                "Unnamed: 15": [49.68, 33.33, 33.33, 33.33, None],
            }
        )
        keep = build.complete_up_groups(rows, ["seat"])
        self.assertEqual(keep.tolist(), [False, True, True, True, True])

    def test_labels(self):
        self.assertEqual(build.norm_name(float("nan")), "")
        self.assertEqual(build.caste_of("Scheduled Tribe"), "ST")
        self.assertEqual(build.caste_of("अन्य पिछड़ा वर्ग महिला"), "OBC")
