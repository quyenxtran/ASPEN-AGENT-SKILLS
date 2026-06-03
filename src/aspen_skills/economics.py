from __future__ import annotations

from dataclasses import dataclass
from math import pow


BASELINE_CUMENE_TPH = 11.8610289
BASELINE_BENZENE_TPH = 7.811364
BASELINE_PROPYLENE_TPH = 4.44001774
BASELINE_BFW_TPH = 1.1710996
BASELINE_FG_TPH = 0.259521295
BASELINE_NTUBE = 2500
BASELINE_LENGTH_M = 6.0
BASELINE_COLUMN_STAGES = {"C-1": 16, "C-2": 20, "C-3": 30}
BASELINE_COLUMN_RR = {"C-1": 4.12794786, "C-2": 0.66, "C-3": 0.9}


@dataclass(frozen=True)
class EconomicAssumptions:
    annual_operating_hours: float = 8000.0
    project_life_years: int = 10
    discount_rate: float = 0.10
    cumene_price_usd_per_ton: float = 1350.0
    benzene_price_usd_per_ton: float = 920.0
    propylene_blend_price_usd_per_ton: float = 980.0
    boiler_feed_water_cost_usd_per_ton: float = 4.0
    steam_credit_usd_per_ton: float = 18.0
    fuel_gas_credit_usd_per_ton: float = 220.0
    baseline_labor_and_overhead_usd_per_year: float = 4_200_000.0
    baseline_reactor_capex_usd: float = 14_000_000.0
    baseline_columns_capex_usd: float = 22_000_000.0
    baseline_heat_recovery_capex_usd: float = 12_000_000.0
    baseline_utilities_capex_usd: float = 9_000_000.0
    baseline_indirect_capex_usd: float = 8_000_000.0
    maintenance_fraction_of_capex: float = 0.04


@dataclass(frozen=True)
class DesignInputs:
    ntube: int = BASELINE_NTUBE
    reactor_length_m: float = BASELINE_LENGTH_M
    column_stages: dict[str, int] | None = None
    column_rr: dict[str, float] | None = None

    def normalized_column_stages(self) -> dict[str, int]:
        return self.column_stages or BASELINE_COLUMN_STAGES

    def normalized_column_rr(self) -> dict[str, float]:
        return self.column_rr or BASELINE_COLUMN_RR


def annualized_npv(initial_capex_usd: float, annual_cash_flow_usd: float, years: int, discount_rate: float) -> float:
    discounted_sum = 0.0
    for year in range(1, years + 1):
        discounted_sum += annual_cash_flow_usd / pow(1.0 + discount_rate, year)
    return discounted_sum - initial_capex_usd


def capex_from_design(
    cumene_tph: float,
    benzene_tph: float,
    propylene_tph: float,
    design: DesignInputs,
    assumptions: EconomicAssumptions,
) -> float:
    throughput_ratio = max(cumene_tph / BASELINE_CUMENE_TPH, 0.25)
    feed_ratio = max((benzene_tph + propylene_tph) / (BASELINE_BENZENE_TPH + BASELINE_PROPYLENE_TPH), 0.25)
    ntube_ratio = max(design.ntube / BASELINE_NTUBE, 0.25)
    length_ratio = max(design.reactor_length_m / BASELINE_LENGTH_M, 0.5)

    stage_ratio = sum(
        design.normalized_column_stages()[name] / BASELINE_COLUMN_STAGES[name]
        for name in BASELINE_COLUMN_STAGES
    ) / len(BASELINE_COLUMN_STAGES)
    rr_ratio = sum(
        design.normalized_column_rr()[name] / BASELINE_COLUMN_RR[name]
        for name in BASELINE_COLUMN_RR
    ) / len(BASELINE_COLUMN_RR)

    reactor_capex = assumptions.baseline_reactor_capex_usd * pow(ntube_ratio, 0.65) * pow(length_ratio, 0.20)
    columns_capex = (
        assumptions.baseline_columns_capex_usd
        * pow(throughput_ratio, 0.62)
        * pow(stage_ratio, 0.35)
        * pow(rr_ratio, 0.10)
    )
    heat_recovery_capex = assumptions.baseline_heat_recovery_capex_usd * pow(feed_ratio, 0.60)
    utilities_capex = assumptions.baseline_utilities_capex_usd * pow(feed_ratio, 0.55)
    indirect_capex = assumptions.baseline_indirect_capex_usd * pow(feed_ratio, 0.50)

    return reactor_capex + columns_capex + heat_recovery_capex + utilities_capex + indirect_capex


def evaluate_screening_economics(
    *,
    cumene_tph: float,
    benzene_tph: float,
    propylene_tph: float,
    boiler_feed_water_tph: float,
    steam_tph: float,
    fuel_gas_tph: float,
    design: DesignInputs,
    assumptions: EconomicAssumptions,
) -> dict[str, float]:
    capex_usd = capex_from_design(cumene_tph, benzene_tph, propylene_tph, design, assumptions)

    annual_cumene_revenue = cumene_tph * assumptions.annual_operating_hours * assumptions.cumene_price_usd_per_ton
    annual_benzene_feed_cost = benzene_tph * assumptions.annual_operating_hours * assumptions.benzene_price_usd_per_ton
    annual_propylene_feed_cost = (
        propylene_tph * assumptions.annual_operating_hours * assumptions.propylene_blend_price_usd_per_ton
    )
    annual_bfw_cost = boiler_feed_water_tph * assumptions.annual_operating_hours * assumptions.boiler_feed_water_cost_usd_per_ton
    annual_steam_credit = steam_tph * assumptions.annual_operating_hours * assumptions.steam_credit_usd_per_ton
    annual_fuel_gas_credit = fuel_gas_tph * assumptions.annual_operating_hours * assumptions.fuel_gas_credit_usd_per_ton
    labor_scale = max(cumene_tph / BASELINE_CUMENE_TPH, 0.25)
    annual_labor_and_overhead = assumptions.baseline_labor_and_overhead_usd_per_year * pow(labor_scale, 0.20)
    annual_maintenance_cost = assumptions.maintenance_fraction_of_capex * capex_usd

    opex_usd_per_year = (
        annual_benzene_feed_cost
        + annual_propylene_feed_cost
        + annual_bfw_cost
        + annual_labor_and_overhead
        + annual_maintenance_cost
        - annual_steam_credit
        - annual_fuel_gas_credit
    )
    annual_cash_flow_usd = annual_cumene_revenue - opex_usd_per_year
    npv_usd = annualized_npv(
        initial_capex_usd=capex_usd,
        annual_cash_flow_usd=annual_cash_flow_usd,
        years=assumptions.project_life_years,
        discount_rate=assumptions.discount_rate,
    )
    roi_fraction = annual_cash_flow_usd / capex_usd if capex_usd else 0.0

    return {
        "capex_usd": capex_usd,
        "opex_usd_per_year": opex_usd_per_year,
        "annual_revenue_usd": annual_cumene_revenue,
        "annual_cash_flow_usd": annual_cash_flow_usd,
        "npv_usd": npv_usd,
        "roi_fraction": roi_fraction,
        "annual_benzene_feed_cost_usd": annual_benzene_feed_cost,
        "annual_propylene_feed_cost_usd": annual_propylene_feed_cost,
        "annual_bfw_cost_usd": annual_bfw_cost,
        "annual_labor_and_overhead_usd": annual_labor_and_overhead,
        "annual_maintenance_cost_usd": annual_maintenance_cost,
        "annual_steam_credit_usd": annual_steam_credit,
        "annual_fuel_gas_credit_usd": annual_fuel_gas_credit,
    }
