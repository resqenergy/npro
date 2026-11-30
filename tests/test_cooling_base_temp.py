"""Cooling degree days must use CDD18 base, not the cooling supply temperature (issue #2)."""

from npro import api, cooling, scenario


def test_adapt_building_uses_cdd18_base(monkeypatch):
    defaults = {
        "shOption": "heatLoad",
        "peakDemHeatOption": "total",
        "limitTempCool": 18,
        "supplyTempSpaceCool": 12,
        "annDemSpecCool": 10.0,
    }
    monkeypatch.setattr(api, "get_default_building_data", lambda _: dict(defaults))
    calls = []

    def fake_factor(weather_data, base_temp, limit_temp):
        calls.append((base_temp, limit_temp))
        return 2.0

    monkeypatch.setattr(cooling, "calculate_cooling_factor", fake_factor)
    building = {key: None for key in scenario.BUILDING_TRIGGERS} | {"shOption": "heatLoad"}

    result = scenario.adapt_building(building, {"calculate_cooling_demand": True}, weather_data={})

    assert calls[0][0] == 18
    assert result["annDemSpecCool"] == 20.0
