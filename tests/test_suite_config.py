"""Test pagine Habix restanti: view/validate/merge senza Home Assistant."""

import sys
import types
from pathlib import Path

pkg = Path(__file__).parents[1] / "custom_components" / "jarvis_setup"
module = types.ModuleType("jarvis_setup")
module.__path__ = [str(pkg)]
sys.modules.setdefault("jarvis_setup", module)

from jarvis_setup.suite_config import merge, validate, view  # noqa: E402


def test_smart_seed_from_card_and_merge_preserves_hidden():
    seed = {"entity": "todo.casa", "title": "Casa",
            "notify_service": "notify.famiglia", "notify_url": "/lista-spesa/spesa"}
    cfg = view("smart_basket", {}, {}, seed=seed)
    assert cfg["entity"] == "todo.casa"
    assert cfg["notify_services"] == ["notify.famiglia"]
    assert cfg["barcode_lookup"] is False
    clean, error = validate("smart_basket", cfg)
    assert error is None
    options, data_updates = merge(
        "smart_basket", {}, {"chiave_nascosta": 1}, clean)
    assert options["chiave_nascosta"] == 1
    assert options["entity"] == "todo.casa"
    assert data_updates == {}


def test_fracarro_never_exposes_code_and_defaults_admins():
    data = {"host": "192.168.1.190", "port": 50080, "code": "segreto"}
    cfg = view("fracarro", data, {}, admin_ids=["admin1"])
    assert "code" not in cfg
    assert cfg["arm_users"] == ["admin1"]
    assert cfg["exclude_users"] == ["admin1"]
    clean, error = validate("fracarro", cfg, ctx={"user_ids": ["admin1"]})
    assert error is None
    options, data_updates = merge("fracarro", data, {"x": 1}, clean)
    assert options["x"] == 1 and "code" not in options
    assert data_updates == {"host": "192.168.1.190", "port": 50080}


def test_caleffi_password_never_in_view_and_cross_validation():
    data = {"email": "a@b.c", "password": "segreta"}
    cfg = view("caleffi", data, {"notify_service": "notify.famiglia"})
    assert "password" not in cfg and "email" not in cfg
    assert cfg["preheat_enabled"] is False
    clean, error = validate("caleffi", cfg)
    assert error is None
    cfg["preheat_enabled"] = True
    _clean, error = validate("caleffi", cfg)
    assert "chi è in casa" in error


def test_water_full_copy_preserves_and_clears_home_water():
    data = {"master_enabled": False, "zones": [
        {"id": "zona_1", "name": "Zona 1", "valve": "valve.a"}],
        "schedules": [{"id": "s1", "time": "22:00", "weekdays": [0],
                       "mode": "sequenza", "enabled": True,
                       "zones": {"zona_1": 10}}],
        "modules": {"irrigation": True, "home_water": False},
        "season_state": {"litri": 5}}
    cfg = view("water", data, {})
    assert cfg["master_enabled"] is False
    clean, error = validate("water", cfg)
    assert error is None
    options, _ = merge("water", data, {}, clean)
    assert options["season_state"] == {"litri": 5}
    assert options["master_enabled"] is False
    assert options["home_water"]["salt_low_threshold_pct"] == 20
    assert "salt_entity" not in options["home_water"]


def test_water_requires_module_and_zone():
    cfg = view("water", {}, {})
    cfg["modules"] = {"irrigation": False, "home_water": False}
    _clean, error = validate("water", cfg)
    assert "modulo" in error


def test_appliance_optional_clear_becomes_none_and_hidden_preserved():
    data = {"entry_kind": "appliance", "name": "Lavatrice",
            "power_entity": "sensor.lav", "legacy": True}
    cfg = view("appliance", data, {}, kind="appliance")
    cfg["power_entity"] = ""
    cfg["running_entity"] = "binary_sensor.lav"
    clean, error = validate("appliance", cfg, kind="appliance")
    assert error is None
    options, _ = merge("appliance", data, {"legacy_opt": 2}, clean,
                       kind="appliance")
    assert options["power_entity"] is None
    assert options["legacy_opt"] == 2


def test_appliance_source_required():
    cfg = view("appliance", {"name": "X"}, {}, kind="appliance")
    _clean, error = validate("appliance", cfg, kind="appliance")
    assert "sorgente" in error


def test_home_and_climate_views():
    home = view("appliance", {"entry_kind": "home"}, {}, kind="home")
    assert home["threshold_pct"] == 90
    clean, error = validate("appliance", home, kind="home")
    assert error is None
    climate = view("appliance", {"entry_kind": "climate", "name": "Clima",
                                 "climate_entity": "climate.a"}, {},
                   kind="climate")
    clean, error = validate("appliance", climate, kind="climate")
    assert error is None
