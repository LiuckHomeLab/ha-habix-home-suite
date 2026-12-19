"""Test logica pura Jarvis Setup (nessun Home Assistant richiesto)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "custom_components"))

# logic importa const con import relativo: carica come pacchetto.
import importlib.util

pkg = Path(__file__).parents[1] / "custom_components" / "jarvis_setup"
spec = importlib.util.spec_from_file_location(
    "jarvis_setup", pkg / "__init__.py", submodule_search_locations=[str(pkg)])
# __init__ importa homeassistant: usa un pacchetto vuoto fittizio.
import types

module = types.ModuleType("jarvis_setup")
module.__path__ = [str(pkg)]
sys.modules["jarvis_setup"] = module
from jarvis_setup.logic import (  # noqa: E402
    MODULES,
    automation_templates,
    build_plan,
    dashboard_template,
    export_config,
    health_check,
    import_config,
    rollback_plan,
    sanitize,
    selected_integrations,
)

DETECTION = {
    "ha_version": "2026.12.2",
    "loaded_components": ["jarvis_cards"],
    "configured_domains": ["jarvis_cards", "jarvis_api"],
    "dashboards": ["dashboard-home-jarvis"],
    "notify_services": ["notify.mobile_app_telefono"],
    "backup": {"last_success": "2026-12-19"},
}
ANSWERS = {"notify_recipients": ["notify.mobile_app_telefono"],
           "todo_entity": "todo.casa", "notify_service": "notify.famiglia"}


def test_modules_complete():
    assert list(MODULES) == ["base", "sicurezza", "riscaldamento", "energia",
                             "rifiuti", "elettrodomestici", "spesa",
                             "giardino", "acqua"]
    assert MODULES["acqua"]["integrations"][0]["published"] is False


def test_integrations_dedup():
    domains = [i["domain"] for i in selected_integrations(["base", "spesa"])]
    assert domains.count("jarvis_cards") == 1


def test_plan_statuses():
    plan = build_plan(["base", "acqua", "sicurezza"], DETECTION, ANSWERS)
    by_title = {s["title"]: s["status"] for s in plan["steps"]}
    assert by_title["Jarvis Cards"] == "done"
    assert by_title["Home Doctor"] == "install"
    assert by_title["Water Monitor"] == "manual"
    assert by_title["Plancia Home"] == "done"
    assert plan["steps"][0]["kind"] == "backup"
    assert plan["steps"][-1]["kind"] == "health"


def test_automation_category_label():
    autos = automation_templates(["sicurezza"], ANSWERS)
    assert autos and autos[0]["category"] == autos[0]["labels"][0] == "Sicurezza"
    assert automation_templates(["base"], ANSWERS) == []


def test_dashboard_templates():
    spesa = dashboard_template("spesa", ANSWERS)
    card = spesa["views"][0]["cards"][0]
    assert card["type"] == "custom:jarvis-shopping-card"
    assert card["notify_service"] == "notify.famiglia"
    home = dashboard_template("home", {})
    assert home["views"][0]["cards"][0]["type"] == "custom:jarvis-grid-card"


def test_health():
    health = health_check(["base"], DETECTION, ANSWERS)
    assert 0 < health["score"] <= 100
    assert any(c["name"] == "Backup" and c["status"] == "ok"
               for c in health["checks"])


def test_export_import_sanitizes():
    payload = export_config(["base", "spesa"],
                            {"todo_entity": "todo.casa", "password": "x",
                             "nested": {"alarm_code": "1234", "ok": 1}})
    assert "password" not in str(payload)
    assert "1234" not in str(payload)
    imported = import_config(payload)
    assert imported["modules"] == ["base", "spesa"]
    assert imported["answers"]["nested"] == {"ok": 1}


def test_import_rejects_unknown():
    try:
        import_config({"schema": "altro"})
    except ValueError:
        return
    raise AssertionError("schema sconosciuto accettato")


def test_sanitize_and_rollback():
    assert sanitize({"token": "a", "keep": [{"pin": 1, "v": 2}]}) == {"keep": [{"v": 2}]}
    actions = rollback_plan({"created_dashboards": ["x"],
                             "created_automations": ["y"],
                             "entry_options": {"e1": {"a": 1}}})
    assert [a["kind"] for a in actions] == [
        "delete_dashboard", "delete_automation", "restore_options"]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("tutti i test superati")
