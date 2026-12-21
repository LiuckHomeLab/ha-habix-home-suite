"""Test logica pura Habix Home Suite (nessun Home Assistant richiesto)."""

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
    apply_guard,
    automation_templates,
    build_plan,
    export_config,
    habix_overview,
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
                             "promemoria", "giardino", "acqua"]
    # Il setup non crea plance: non può sapere le stanze di una casa.
    assert all(not m["dashboards"] for m in MODULES.values())


def test_integrations_dedup():
    domains = [i["domain"] for i in selected_integrations(["base", "spesa"])]
    assert domains.count("jarvis_cards") == 1


def test_plan_statuses():
    plan = build_plan(["base", "acqua", "sicurezza"], DETECTION, ANSWERS)
    by_title = {s["title"]: s["status"] for s in plan["steps"]}
    assert by_title["Habix Cards"] == "done"
    assert by_title["Home Doctor"] == "install"
    assert by_title["Water & Garden Control"] == "install"
    assert not any(s["kind"] == "dashboard" for s in plan["steps"])
    assert plan["steps"][0]["kind"] == "backup"
    assert plan["steps"][-1]["kind"] == "health"


def test_automation_category_label():
    autos = automation_templates(["sicurezza"], ANSWERS)
    assert autos and autos[0]["category"] == autos[0]["labels"][0] == "Sicurezza"
    assert automation_templates(["base"], ANSWERS) == []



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


def test_guard_blocks_configured_house():
    # Casa già configurata: applicare duplicherebbe automazione/notify.
    detection = {"configured_domains": ["jarvis_cards", "jarvis_api",
                                        "home_doctor", "fracarro_defender"],
                 "dashboards": ["dashboard-home-ui", "lista-spesa"]}
    guard = apply_guard(["base", "sicurezza"], detection, ANSWERS)
    assert guard["blocked"] is True
    assert guard["new_dashboards"] == []
    assert guard["missing"] == []
    assert build_plan(["base"], detection, ANSWERS)["guard"]["blocked"] is True


def test_guard_allows_new_house():
    # Manca qualcosa da installare: percorso normale, nessun blocco.
    guard = apply_guard(["base", "sicurezza"], DETECTION, ANSWERS)
    assert guard["blocked"] is False
    assert "Home Doctor" in guard["missing"]


def test_guard_allows_when_nothing_would_change():
    # Tutto presente, niente notify/automazioni da duplicare.
    detection = {"configured_domains": ["jarvis_cards", "jarvis_api",
                                        "home_doctor"],
                 "dashboards": []}
    guard = apply_guard(["base"], detection, {})
    assert guard["blocked"] is False


def test_habix_overview_statuses():
    detection = {
        "integrations": {
            "smart_basket": {"installed": True, "version": "0.2.0",
                             "entries": [{"state": "loaded"}]},
            "reminder_hub": {"installed": True, "version": "0.1.14",
                             "entries": []},
            "home_doctor": {"installed": True, "version": "0.10.2",
                            "entries": [{"state": "setup_error"}]},
            "jarvis_cards": {"installed": True, "version": "0.3.37",
                             "entries": []},
        },
        "updates": [{"entity_id": "update.smart_basket_update",
                     "name": "Smart Basket", "installed_version": "0.2.0",
                     "latest_version": "0.2.1"}],
    }
    overview = habix_overview(detection)
    by_domain = {i["domain"]: i for i in overview["items"]}
    assert by_domain["smart_basket"]["status"] == "configured"
    assert by_domain["smart_basket"]["action"] == "Apri"
    assert by_domain["smart_basket"]["update_available"] is True
    assert by_domain["reminder_hub"]["status"] == "needs_configuration"
    assert by_domain["reminder_hub"]["action"] == "Configura"
    assert by_domain["reminder_hub"]["configure_path"] == \
        "/config/integrations/integration/reminder_hub"
    assert by_domain["home_doctor"]["status"] == "needs_configuration"
    assert by_domain["jarvis_cards"]["status"] == "installed"
    assert overview["counts"] == {"installed": 4, "needs_configuration": 2,
                                  "ok": 2, "updates": 1}
    assert {i["domain"] for i in overview["missing"]} >= {"caleffi_code"}
    assert [c["key"] for c in overview["categories"]] == [
        "casa", "sistema"]


def test_import_legacy_jarvis_setup_schema():
    imported = import_config({"schema": "jarvis-setup/1",
                              "modules": ["base"], "answers": {}})
    assert imported["modules"] == ["base"]
    assert export_config(["base"], {})["schema"] == "habix-home-suite/1"


def test_indici_config_preserva_e_cancella():
    from jarvis_setup.indici_config import (
        indici_view, merge_indici_options, validate_indici)
    current = {"chiave_futura": {"x": 1}, "billy_entity": "sensor.billy"}
    view = indici_view(current, {"prezzo_luce": 0.1496, "months": 24,
                                 "notify_service": "notify.famiglia"})
    assert view["prezzo_luce"] == 0.1496 and view["tipo_tariffa_luce"] == ""
    values = dict(view)
    values["prezzo_luce"] = ""  # svuotato: None esplicito, non risorge
    values["spread_luce"] = "0,0200"
    values["scadenza_tariffa_luce"] = "2027-12-31"
    clean, error = validate_indici(values)
    assert error is None and clean["prezzo_luce"] is None
    assert clean["spread_luce"] == 0.02
    merged = merge_indici_options(current, clean)
    assert merged["chiave_futura"] == {"x": 1}
    assert merged["billy_entity"] == "sensor.billy"
    assert indici_view(merged, {"prezzo_luce": 0.1496})["prezzo_luce"] is None
    values["ore_confronto_avvio"] = 99
    assert validate_indici(values)[1]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("tutti i test superati")



def test_waste_config_preserva_chiavi_nascoste():
    from jarvis_setup.waste_config import (
        merge_waste_options, validate_waste, waste_view)
    current = {"calendario": "Mozzecane Zona A e B", "comune": "Mozzecane",
               "zona": "A", "pdf_url": "", "bin_reset_days": 2,
               "bin_types": ["umido"], "chiave_futura": {"x": 1},
               "notify_enabled": True, "notify_time": "20:30:00",
               "notify_targets": ["notify.famiglia"]}
    view = waste_view(current, {})
    assert view["notify_time"] == "20:30" and view["comune"] == "Mozzecane"
    assert view["bin_out_types"] == ["umido"]  # legacy
    values = {k: view[k] for k in (
        "notify_enabled", "notify_time", "notify_targets", "notify_when_empty",
        "calendar_change_notify_enabled", "bin_out_types",
        "bin_reminder_enabled", "bin_reminder_time", "bin_return_types",
        "bin_return_reminder_enabled", "bin_return_reminder_time",
        "bin_reminder_targets", "diapers_enabled", "diapers_types",
        "diapers_note", "diapers_confirm_enabled",
        "ecocentro_mode", "ecocentro_show", "ecocentro_primary",
        "ecocentro_change_notify_enabled", "ecocentro_manual_name",
        "ecocentro_manual_address", "ecocentro_manual_schedule",
        "ecocentro_manual_note")}
    values["notify_time"] = "21:00"
    clean, error = validate_waste(values)
    assert error is None and clean["notify_time"] == "21:00:00"
    merged = merge_waste_options(current, clean)
    assert merged["pdf_url"] == "" and merged["bin_reset_days"] == 2
    assert merged["chiave_futura"] == {"x": 1} and merged["zona"] == "A"
    assert merged["notify_time"] == "21:00:00"
    values["notify_targets"] = []
    assert validate_waste(values)[1]  # attivo senza destinatari
    # Pannolini: spenti di default; attivi senza raccolte = errore.
    assert view["diapers_enabled"] is False and view["diapers_types"] == []
    values["notify_targets"] = ["notify.famiglia"]
    values["diapers_enabled"] = True
    assert validate_waste(values)[1]
    values["diapers_types"] = ["secco", "umido"]
    values["diapers_note"] = " Sacco dedicato "
    clean, error = validate_waste(values)
    assert error is None and clean["diapers_note"] == "Sacco dedicato"
    merged = merge_waste_options(current, clean)
    assert set(merged["diapers_types"]) == {"secco", "umido"}
    assert merged["chiave_futura"] == {"x": 1}
    # Ecocentro: automatico di default; manuale richiede orari validi.
    assert view["ecocentro_mode"] == "auto" and view["ecocentro_show"] is True
    values["ecocentro_mode"] = "manual"
    assert validate_waste(values)[1]
    values["ecocentro_manual_schedule"] = (
        "Mar, Gio 14:00-17:00; Sab 09:00-12:00, 14:00-17:00")
    clean, error = validate_waste(values)
    assert error is None and clean["ecocentro_mode"] == "manual"
    merged = merge_waste_options(current, clean)
    assert merged["ecocentro_manual_schedule"].startswith("Mar, Gio")
    assert merged["chiave_futura"] == {"x": 1}


def test_home_doctor_config_preserva_chiavi_nascoste():
    from jarvis_setup.home_doctor_config import (
        home_doctor_view, merge_home_doctor_options, validate_home_doctor)
    current = {"chiave_futura": {"x": 1}, "notify_enabled": True,
               "notify_targets": ["notify.famiglia"],
               "weekly_report_day": "6", "weekly_report_time": "10:00:00",
               "system_cpu_entity": "sensor.cpu"}
    view = home_doctor_view(current, {"battery_threshold": 15})
    assert view["battery_threshold"] == 15
    assert view["weekly_report_time"] == "10:00"
    assert view["backup_max_age_days"] == 3  # default reale
    values = {k: v for k, v in view.items() if k != "domain_hours"}
    values["battery_threshold"] = 25
    values["system_cpu_entity"] = ""  # torna automatico
    clean, error = validate_home_doctor(values)
    assert error is None and clean["system_cpu_entity"] is None
    assert clean["weekly_report_time"] == "10:00:00"
    merged = merge_home_doctor_options(current, clean)
    assert merged["chiave_futura"] == {"x": 1}
    assert merged["battery_threshold"] == 25
    values["notify_targets"] = []
    assert validate_home_doctor(values)[1]  # avvisi senza destinatari
    values["notify_targets"] = ["notify.famiglia"]
    values["system_disk_critical"] = 80  # sotto soglia pieno 85
    assert validate_home_doctor(values)[1]


def test_reminder_config_preserva_chiavi_nascoste():
    from jarvis_setup.reminder_config import (
        merge_reminder_options, reminder_view, validate_reminder)
    current = {"chiave_futura": {"x": 1}, "catch_up_hours": 12}
    assert reminder_view(current, {})["catch_up_hours"] == 12
    assert reminder_view({}, {})["catch_up_hours"] == 12
    clean, error = validate_reminder({
        "catch_up_hours": 24,
        "recipient_visibility": {"notify.famiglia": False,
                                 "mobile_app_telefono": True}})
    assert error is None
    assert clean["recipient_visibility"] == {"famiglia": False,
                                              "mobile_app_telefono": True}
    merged = merge_reminder_options(current, clean)
    assert merged["chiave_futura"] == {"x": 1}
    assert merged["catch_up_hours"] == 24
    assert validate_reminder({"catch_up_hours": 13})[1]
    assert validate_reminder({"catch_up_hours": 12,
                              "recipient_visibility": {"x": "si"}})[1]

def test_indici_config_v3_bidirezionale_proposte():
    from jarvis_setup.indici_config import indici_view, validate_indici
    view = indici_view({}, {})
    assert view["tipo_tariffa_gas"] == ""
    assert view["proposte_arera_attive"] is True
    assert view["tipo_proposte"] == "tutte"
    values = dict(view)
    values.update({
        "tipo_tariffa_luce": "fissa", "tipo_tariffa_gas": "indicizzata",
        "comune": "Mozzecane", "cap": "37060",
        "consumo_annuo_luce_kwh": 3240, "consumo_annuo_gas_smc": 960,
        "proposte_arera_attive": True, "tipo_proposte": "fisse",
        "soglia_risparmio_proposte_eur": 30,
        "scadenza_alternativa_gas": "2027-01-31",
    })
    clean, error = validate_indici(values)
    assert error is None
    assert clean["tipo_tariffa_gas"] == "indicizzata"
    assert clean["comune"] == "Mozzecane"
    assert validate_indici({"cap": "123"})[1]
