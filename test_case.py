import csv
import unittest

import analysis as a


class TestCase(unittest.TestCase):
    def test_reported_ratios_agree(self):
        """Revenue / area must match the sales per sq ft DMart itself reports (year-end area, within 6%)."""
        for r in a.HISTORY:
            self.assertAlmostEqual(r["revenue_crore"] * 10 / r["area_mn_sqft"] / r["revenue_per_sqft"], 1, delta=0.06)

    def test_store_value_by_hand(self):
        """With no growth, tax, stock or end value, the sum reduces to a simple annuity."""
        saved = a.TAX, a.END_MULTIPLE, a.RAMP, dict(a.FACTS)
        try:
            a.TAX, a.END_MULTIPLE, a.RAMP = 0, 0, (1.0,)
            a.FACTS["inventory_days"] = a.FACTS["payable_days"]
            case = {**a.BASE, "sales_growth": 0, "new_store_productivity": 1, "cannibalisation": 0, "discount_rate": 0.1}
            yearly = a.NOW["revenue_per_sqft"] * a.MARGIN
            annuity = yearly * (1 - 1.1 ** -a.YEARS) / 0.1
            self.assertAlmostEqual(a.store_value(case), 100 * (annuity / a.CAPEX_PER_SQFT - 1), places=6)
        finally:
            a.TAX, a.END_MULTIPLE, a.RAMP = saved[:3]
            a.FACTS.update(saved[3])

    def test_direction(self):
        self.assertGreater(a.store_value({**a.BASE, "new_store_productivity": 1}), a.store_value())
        self.assertLess(a.store_value({**a.BASE, "cannibalisation": 0.2}), a.store_value())
        self.assertGreater(a.online_plan(0.03)["value_crore"], a.online_plan(0.01)["value_crore"])
        self.assertLess(a.online_plan(0.02, years_to_fix=2)["cash_needed_crore"], a.online_plan(0.02)["cash_needed_crore"])

    def test_break_even_margin(self):
        m = a.margin_needed(150)
        self.assertAlmostEqual(a.online_plan(m)["value_crore"], 150, places=3)

    def test_first_year_loss_by_hand(self):
        flat = -a.FACTS["online_loss_fy26"] / a.FACTS["online_sales_fy26"]
        lost = sum(a.FACTS["online_loss_fy26"] * 1.17 ** t for t in range(1, 6))
        self.assertGreater(a.online_plan(flat)["cash_needed_crore"], lost)

    def test_every_fact_has_a_source(self):
        with open(a.ROOT / "data" / "facts.csv", newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                self.assertTrue(r["source"] and r["url"].startswith("https://"), r["key"])


if __name__ == "__main__":
    unittest.main()
