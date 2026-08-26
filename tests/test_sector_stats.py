"""Sector stats engine tests — run:  python -m unittest discover tests

Every expected value is hand-computed from the spec; arithmetic shown in comments.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from sector_stats import (  # noqa: E402
    classical_decompose,
    hhi_outlets,
    location_quotient,
    shift_share,
    zscore_outliers,
)


class TestLocationQuotient(unittest.TestCase):
    def test_basic_lq(self):
        # (10/50) / (100/1000) = 0.2 / 0.1 = 2.0
        out = location_quotient(10, 50, 100, 1000)
        self.assertEqual(out["lq"], 2.0)
        self.assertFalse(out["low_confidence"])

    def test_low_confidence_small_population(self):
        # population 4000 < 4100 -> flagged even though town_total is healthy
        out = location_quotient(10, 50, 100, 1000, population=4000)
        self.assertEqual(out["lq"], 2.0)
        self.assertTrue(out["low_confidence"])

    def test_low_confidence_small_town_total(self):
        # town_total 19 < 20 -> flagged; lq = (5/19)/(100/1000) = 0.26316/0.1 = 2.63
        out = location_quotient(5, 19, 100, 1000)
        self.assertEqual(out["lq"], 2.63)
        self.assertTrue(out["low_confidence"])

    def test_population_at_threshold_not_flagged(self):
        # population 4100 is NOT < 4100 -> no flag
        out = location_quotient(10, 50, 100, 1000, population=4100)
        self.assertFalse(out["low_confidence"])

    def test_zero_town_total(self):
        self.assertIsNone(location_quotient(10, 0, 100, 1000)["lq"])

    def test_zero_state_total(self):
        self.assertIsNone(location_quotient(10, 50, 100, 0)["lq"])

    def test_zero_state_sector(self):
        # state share 0/1000 = 0 is the divisor of the ratio -> None
        self.assertIsNone(location_quotient(10, 50, 0, 1000)["lq"])


class TestZscoreOutliers(unittest.TestCase):
    def test_single_outlier_at_threshold_two(self):
        # values 10,10,10,10,20: mean = 60/5 = 12
        # deviations -2,-2,-2,-2,8; squares 4+4+4+4+64 = 80; var = 80/5 = 16; std = 4
        # z: a..d = -2/4 = -0.5 ; e = 8/4 = 2.0 -> only e passes |z| >= 2.0 (boundary inclusive)
        items = [("a", 10), ("b", 10), ("c", 10), ("d", 10), ("e", 20)]
        out = zscore_outliers(items, threshold=2.0)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["key"], "e")
        self.assertEqual(out[0]["value"], 20)
        self.assertEqual(out[0]["z"], 2.0)

    def test_sorted_by_abs_z_descending(self):
        # values 4,-8,1,1,1,1: sum = 0, mean = 0
        # squares 16+64+1+1+1+1 = 84; var = 84/6 = 14; std = sqrt(14) = 3.74166
        # z: p = 4/3.74166 = 1.0690 -> 1.07 ; q = -8/3.74166 = -2.1381 -> -2.14
        #    r..u = 1/3.74166 = 0.2673 -> below threshold 1.0
        # expect q first (|z| 2.14), then p (1.07)
        items = [("p", 4), ("q", -8), ("r", 1), ("s", 1), ("t", 1), ("u", 1)]
        out = zscore_outliers(items, threshold=1.0)
        self.assertEqual([d["key"] for d in out], ["q", "p"])
        self.assertEqual(out[0]["z"], -2.14)
        self.assertEqual(out[1]["z"], 1.07)

    def test_zero_std_returns_empty(self):
        self.assertEqual(zscore_outliers([("a", 5), ("b", 5), ("c", 5)]), [])

    def test_fewer_than_three_returns_empty(self):
        self.assertEqual(zscore_outliers([("a", 1), ("b", 100)], threshold=1.0), [])


class TestClassicalDecompose(unittest.TestCase):
    # 24-point series = linear trend (10 + 0.5*i) + period-4 pattern [2,-1,-2,1]
    # (pattern sums to 0, so the 2x4 centered MA recovers the linear trend exactly
    # and the seasonal indices should come back ~equal to the pattern).
    PATTERN = [2.0, -1.0, -2.0, 1.0]

    def _series(self):
        return [10 + 0.5 * i + self.PATTERN[i % 4] for i in range(24)]

    def test_seasonal_index_recovered(self):
        out = classical_decompose(self._series(), period=4)
        self.assertEqual(len(out["trend"]), 24)
        self.assertEqual(len(out["seasonal"]), 24)
        self.assertEqual(len(out["residual"]), 24)
        self.assertEqual(len(out["seasonal_index"]), 4)
        for got, expected in zip(out["seasonal_index"], self.PATTERN):
            self.assertAlmostEqual(got, expected, delta=0.15)

    def test_seasonal_index_sums_to_zero(self):
        out = classical_decompose(self._series(), period=4)
        self.assertAlmostEqual(sum(out["seasonal_index"]), 0.0, delta=0.01)

    def test_trend_edge_nones(self):
        # even period 4 -> 2xMA needs i-2..i+2, so half a period (2) is None each end
        trend = classical_decompose(self._series(), period=4)["trend"]
        self.assertIsNone(trend[0])
        self.assertIsNone(trend[1])
        self.assertIsNone(trend[22])
        self.assertIsNone(trend[23])
        for i in range(2, 22):
            self.assertIsNotNone(trend[i])

    def test_trend_matches_known_linear(self):
        # e.g. trend[2]: windows [0..3] and [1..4] of the underlying line average to
        # 10.75 and 11.25 -> (10.75+11.25)/2 = 11.0 = 10 + 0.5*2 (seasonal cancels)
        trend = classical_decompose(self._series(), period=4)["trend"]
        self.assertAlmostEqual(trend[2], 11.0, delta=0.15)
        self.assertAlmostEqual(trend[11], 15.5, delta=0.15)  # 10 + 0.5*11
        self.assertAlmostEqual(trend[21], 20.5, delta=0.15)  # 10 + 0.5*21

    def test_residual_structure(self):
        # residual = series - trend - seasonal; construction is exactly trend+seasonal,
        # so residual should be ~0 wherever trend exists, None elsewhere
        out = classical_decompose(self._series(), period=4)
        for i, r in enumerate(out["residual"]):
            if out["trend"][i] is None:
                self.assertIsNone(r)
            else:
                self.assertAlmostEqual(r, 0.0, delta=0.15)

    def test_short_series_raises(self):
        # len 7 < 2*4
        with self.assertRaises(ValueError):
            classical_decompose([1.0] * 7, period=4)


class TestShiftShare(unittest.TestCase):
    def test_hand_worked_example(self):
        # town 10->13, sector 100->110, state 1000->1050
        # g_nat = 50/1000 = 0.05 ; g_ind = 10/100 = 0.10 ; g_loc = 3/10 = 0.30
        # national = 10*0.05 = 0.5 ; mix = 10*(0.10-0.05) = 0.5
        # competitive = 10*(0.30-0.10) = 2.0 ; total_change = 13-10 = 3
        out = shift_share(10, 13, 100, 110, 1000, 1050)
        self.assertEqual(out["national_effect"], 0.5)
        self.assertEqual(out["industry_mix"], 0.5)
        self.assertEqual(out["competitive"], 2.0)
        self.assertEqual(out["total_change"], 3)

    def test_components_sum_to_total_change(self):
        # shift-share identity: 0.5 + 0.5 + 2.0 = 3
        out = shift_share(10, 13, 100, 110, 1000, 1050)
        total = out["national_effect"] + out["industry_mix"] + out["competitive"]
        self.assertAlmostEqual(total, out["total_change"], places=2)

    def test_zero_base_returns_none(self):
        self.assertIsNone(shift_share(0, 13, 100, 110, 1000, 1050))
        self.assertIsNone(shift_share(10, 13, 0, 110, 1000, 1050))
        self.assertIsNone(shift_share(10, 13, 100, 110, 0, 1050))


class TestHhiOutlets(unittest.TestCase):
    def test_duopoly_concentrated(self):
        # shares 0.5/0.5 -> (0.25+0.25)*10000 = 5000 > 2500
        out = hhi_outlets({"A": 5, "B": 5})
        self.assertEqual(out["hhi"], 5000)
        self.assertEqual(out["label"], "concentrated")

    def test_ten_equal_brands_fragmented(self):
        # 10 shares of 0.1 -> 10*0.01*10000 = 1000 < 1500
        counts = {f"brand{i}": 1 for i in range(10)}
        out = hhi_outlets(counts)
        self.assertEqual(out["hhi"], 1000)
        self.assertEqual(out["label"], "fragmented")

    def test_five_equal_brands_moderate(self):
        # 5 shares of 0.2 -> 5*0.04*10000 = 2000, inside 1500-2500
        out = hhi_outlets({"A": 1, "B": 1, "C": 1, "D": 1, "E": 1})
        self.assertEqual(out["hhi"], 2000)
        self.assertEqual(out["label"], "moderately concentrated")

    def test_boundary_2500_is_moderate(self):
        # 4 shares of 0.25 -> 4*0.0625*10000 = 2500; "concentrated" is strictly >2500
        out = hhi_outlets({"A": 1, "B": 1, "C": 1, "D": 1})
        self.assertEqual(out["hhi"], 2500)
        self.assertEqual(out["label"], "moderately concentrated")

    def test_empty_dict(self):
        self.assertEqual(hhi_outlets({}), {"hhi": 0, "label": "fragmented"})


if __name__ == "__main__":
    unittest.main()
