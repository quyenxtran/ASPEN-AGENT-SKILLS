from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from aspen_skills.economics import DesignInputs, EconomicAssumptions, evaluate_screening_economics


class ScreeningEconomicsTest(unittest.TestCase):
    def setUp(self):
        self.assumptions = EconomicAssumptions()

    def test_higher_throughput_increases_capex(self):
        baseline = evaluate_screening_economics(
            cumene_tph=11.8610289,
            benzene_tph=7.811364,
            propylene_tph=4.44001774,
            boiler_feed_water_tph=1.1710996,
            steam_tph=1.1710996,
            fuel_gas_tph=0.259521295,
            design=DesignInputs(),
            assumptions=self.assumptions,
        )
        expanded = evaluate_screening_economics(
            cumene_tph=25.0,
            benzene_tph=16.0,
            propylene_tph=9.0,
            boiler_feed_water_tph=2.0,
            steam_tph=2.0,
            fuel_gas_tph=0.5,
            design=DesignInputs(ntube=5000, reactor_length_m=6.5),
            assumptions=self.assumptions,
        )
        self.assertGreater(expanded["capex_usd"], baseline["capex_usd"])

    def test_positive_margin_gives_positive_roi(self):
        economics = evaluate_screening_economics(
            cumene_tph=20.0,
            benzene_tph=12.0,
            propylene_tph=7.0,
            boiler_feed_water_tph=1.5,
            steam_tph=1.8,
            fuel_gas_tph=0.4,
            design=DesignInputs(ntube=4200, reactor_length_m=6.3),
            assumptions=self.assumptions,
        )
        self.assertGreater(economics["annual_cash_flow_usd"], 0.0)
        self.assertGreater(economics["roi_fraction"], 0.0)


if __name__ == "__main__":
    unittest.main()
