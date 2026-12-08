"""Tests for weather-dependent space heating demand (issue #1)."""

import copy
import pathlib

import pytest

from npro import api, cooling, scenario, settings

TEST_DATA_DIR = pathlib.Path(__file__).parent / "test_data"
BUILDING_NAME = "Mehrfamilienhaus (ab 2002) | central"
REF_AIRTEMP = cooling.extract_airtemp_from_csv(TEST_DATA_DIR / "npro_ref.csv")

DEFAULTS = {"shOption": "heatLoad", "peakDemHeatOption": "specific", "annDemSpecHeat": 72, "limitTempHeating": 12}
BUILDING = {
    "addrCountry": "DE",
    "addrCity": "Berlin",
    "buildingType": "x",
    "buildingSubtype": "y",
    "floorArea": 1000,
    "shOption": "heatLoad",
}


@pytest.fixture(autouse=True)
def _weather_dir(monkeypatch):
    monkeypatch.setattr(settings, "WEATHER_DIR", TEST_DATA_DIR)


@pytest.fixture
def _mock_defaults(monkeypatch):
    monkeypatch.setattr(api, "get_default_building_data", lambda _: dict(DEFAULTS))


def _weather(offset: float) -> dict:
    return {"airTemp": list(REF_AIRTEMP + offset)}


def _space_heat_sum(session, project_data, building_data, weather_data, update_data) -> float:
    building = scenario.adapt_building(building_data, update_data, weather_data)
    project_copy = copy.deepcopy(project_data)
    project_copy["proj_json"]["buildingList"] = {}
    result = api.calc_building(session, building, project_copy)
    return sum(result["spaceHeatProfile"])


def test_npro_uses_given_annual_heat_demand_in_both_mode():
    """With shOption "both", NPRO must take annDemSpecHeat as given annual demand."""
    session = api.setup_session()
    api.login(session)
    project_data = api.load_project(session)
    weather_data = scenario.load_weather_data("try_extr1_rcp85.p3.txt")
    project_data = scenario.update_weather_data(project_data, weather_data)
    building_data = scenario.get_building_by_name(api.get_list_of_buildings(project_data), BUILDING_NAME)

    base = {"floorArea": 1000, "shOption": "both", "peakDemHeatOption": "total"}
    low = _space_heat_sum(session, project_data, building_data, weather_data, {**base, "annDemSpecHeat": 72})
    high = _space_heat_sum(session, project_data, building_data, weather_data, {**base, "annDemSpecHeat": 90})

    assert high / low == pytest.approx(90 / 72, rel=0.01)


def test_heating_climate_factor_is_one_for_reference_and_lower_for_warmer_weather():
    """Reference weather keeps NPRO's calibrated demand; warmer weather lowers it."""
    assert cooling.calculate_climate_factor(REF_AIRTEMP, 20, 12, case="heating") == pytest.approx(1.0)
    assert cooling.calculate_climate_factor(REF_AIRTEMP + 2, 20, 12, case="heating") < 1.0


def test_adapt_building_scales_annual_heat_demand_by_weather(_mock_defaults):
    ref = scenario.adapt_building(BUILDING, {"calculate_heating_demand": True}, _weather(0))
    warm = scenario.adapt_building(BUILDING, {"calculate_heating_demand": True}, _weather(2))

    assert ref["annDemSpecHeat"] == pytest.approx(72)
    assert warm["annDemSpecHeat"] < 72
    assert ref["shOption"] == "both"
    assert ref["peakDemHeatOption"] == "total"
    assert "calculate_heating_demand" not in ref


def test_adapt_building_rejects_heating_flag_with_other_sh_option(_mock_defaults):
    with pytest.raises(ValueError, match="shOption"):
        scenario.adapt_building(BUILDING, {"calculate_heating_demand": True, "shOption": "heatLoad"}, _weather(0))



def _heating_factor(offset: float, limit_temp: float) -> float:
    return cooling.calculate_climate_factor(_weather(offset), scenario.INDOOR_TEMP_HEATING, limit_temp, case="heating")


def test_adapt_building_scales_given_annual_heat_demand(_mock_defaults):
    """A scenario's annDemSpecHeat replaces NPRO's default and is then scaled by weather."""
    result = scenario.adapt_building(BUILDING, {"calculate_heating_demand": True, "annDemSpecHeat": 130}, _weather(2))

    assert result["annDemSpecHeat"] == pytest.approx(130 * _heating_factor(2, DEFAULTS["limitTempHeating"]))


def test_adapt_building_uses_given_heating_limit_temperature(_mock_defaults):
    result = scenario.adapt_building(BUILDING, {"calculate_heating_demand": True, "limitTempHeating": 15}, _weather(2))

    assert result["annDemSpecHeat"] == pytest.approx(DEFAULTS["annDemSpecHeat"] * _heating_factor(2, 15))


def test_adapt_building_keeps_given_annual_heat_demand_without_flag(_mock_defaults):
    result = scenario.adapt_building(BUILDING, {"annDemSpecHeat": 130}, _weather(2))

    assert result["annDemSpecHeat"] == 130


def test_adapt_building_scales_given_annual_cool_demand_with_given_limit(monkeypatch):
    """A scenario's annDemSpecCool and limitTempCool replace NPRO's defaults before scaling by weather."""
    defaults = {**DEFAULTS, "annDemSpecCool": 10, "limitTempCool": 18}
    monkeypatch.setattr(api, "get_default_building_data", lambda _: dict(defaults))
    calls = []

    def fake_factor(weather_data, base_temp, limit_temp, case):
        calls.append((base_temp, limit_temp, case))
        return 2.0

    monkeypatch.setattr(cooling, "calculate_climate_factor", fake_factor)
    update = {"calculate_cooling_demand": True, "annDemSpecCool": 30, "limitTempCool": 22}

    result = scenario.adapt_building(BUILDING, update, _weather(0))

    assert result["annDemSpecCool"] == pytest.approx(60)
    assert calls == [(cooling.COOLING_DEGREE_DAY_BASE_TEMPERATURE, 22, "cooling")]
    assert "calculate_cooling_demand" not in result
