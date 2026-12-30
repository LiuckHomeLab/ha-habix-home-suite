"""Habix Insights in Suite: catalogo, pagina, salvataggio (offline)."""

import sys
import types
from pathlib import Path

pkg = Path(__file__).parents[1] / "custom_components" / "jarvis_setup"
module = types.ModuleType("jarvis_setup")
module.__path__ = [str(pkg)]
sys.modules.setdefault("jarvis_setup", module)

from jarvis_setup.backup_updates import aggregate_updates  # noqa: E402
from jarvis_setup.logic import HABIX_INTEGRATIONS, habix_overview  # noqa: E402
from jarvis_setup.suite_config import (  # noqa: E402
    INSIGHTS_CLIMATE_KEYS,
    INSIGHTS_ENERGY_KEYS,
    PAGES,
    merge,
    schema_for,
    validate,
    view,
)

PANEL = pkg / "frontend" / "jarvis-setup-panel.js"
WEBSOCKET = pkg / "websocket.py"


def _fields():
    return [f for section in schema_for("insights")
            for f in section["fields"]]


def test_catalog_insights_energia_e_clima():
    meta = next(i for i in HABIX_INTEGRATIONS
                if i["domain"] == "habix_insights")
    assert meta["repo"] == "LiuckHomeLab/ha-habix-insights"
    assert meta["category"] == "energia"
    assert meta["config_page"] == "insights"
    assert meta["requires_config"] is True
    assert PAGES["insights"]["domain"] == "habix_insights"


def test_overview_insights_missing_and_configured():
    overview = habix_overview({"integrations": {}})
    assert any(i["domain"] == "habix_insights"
               for i in overview["missing"])
    overview = habix_overview({"integrations": {"habix_insights": {
        "installed": True, "version": "0.2.0",
        "entries": [{"state": "loaded", "disabled": False}]}}})
    item = next(i for i in overview["items"]
                if i["domain"] == "habix_insights")
    assert item["status"] == "configured"
    assert item["version"] == "0.2.0"
    energia = next(c for c in overview["categories"]
                   if c["key"] == "energia")
    assert any(i["domain"] == "habix_insights" for i in energia["items"])


def test_updates_center_insights_install_missing_and_installed():
    # Centro aggiornamenti guidato dal catalogo: mancante = Installa,
    # installata senza update entity = riga con versione installata.
    result = aggregate_updates([], HABIX_INTEGRATIONS, {}, None, "2026.12.2")
    row = next(r for r in result["rows"] if r["domain"] == "habix_insights")
    assert row["install_missing"] is True
    assert row["repo"] == "LiuckHomeLab/ha-habix-insights"
    result = aggregate_updates(
        [], HABIX_INTEGRATIONS,
        {"habix_insights": {"installed": True, "version": "0.2.0"}},
        None, "2026.12.2")
    row = next(r for r in result["rows"] if r["domain"] == "habix_insights")
    assert row["installed"] is True
    assert row["installed_version"] == "0.2.0"
    assert row["install_missing"] is False
    assert row["update_available"] is False


def test_schema_covers_climate_and_energy_keys_verbatim():
    keys = [f["key"] for f in _fields()]
    assert len(keys) == len(set(keys)), "chiavi duplicate nello schema"
    assert set(keys) == set(INSIGHTS_CLIMATE_KEYS) | set(INSIGHTS_ENERGY_KEYS)
    titles = [s["title"] for s in schema_for("insights")]
    assert titles[0] == "Sorgenti Clima"
    assert "Energia e prezzi" in titles


def test_entity_selectors_searchable_and_filtered():
    for field in _fields():
        if field["kind"] in ("entity", "entities", "notify"):
            assert field.get("searchable") is True, field["key"]
            if field["kind"] != "notify":
                assert field["domains"], field["key"]


def test_view_defaults_and_normalization():
    cfg = view("insights", {"climate_zones": ["climate.sala"],
                            "months": "36", "tipo_tariffa_luce": "boh",
                            "ore_confronto_avvio": 999}, {})
    assert cfg["climate_zones"] == ["climate.sala"]
    assert cfg["heat_pumps"] == []
    assert cfg["pump_power_w"] == 1200
    assert cfg["sample_interval_min"] == 1
    assert cfg["months"] == 36
    assert cfg["tipo_tariffa_luce"] == ""
    assert cfg["ore_confronto_avvio"] == 48
    assert cfg["proposte_arera_attive"] is True
    assert cfg["tipo_proposte"] == "tutte"
    assert cfg["prezzo_luce"] is None
    clean, error = validate("insights", cfg)
    assert error is None, error
    assert clean["months"] == 36


def test_save_preserves_hidden_keys_and_clears_correctly():
    data = {"climate_zones": ["climate.sala"], "prezzo_luce": 0.15,
            "comune": "Esempio", "boiler_sensor": "binary_sensor.x"}
    cfg = view("insights", data, {"chiave_nascosta": {"a": 1},
                                  "altra_nascosta": "resta"})
    cfg["prezzo_luce"] = None          # svuotato: None esplicito
    cfg["comune"] = ""                 # Energia svuotato: None
    cfg["boiler_sensor"] = ""          # sorgente Clima: "" nativo
    cfg["scadenza_tariffa_gas"] = "2027-01-31"
    cfg["climate_zones"] = ["climate.sala", "climate.bagno"]
    clean, error = validate("insights", cfg)
    assert error is None, error
    options, data_updates = merge(
        "insights", data,
        {"chiave_nascosta": {"a": 1}, "altra_nascosta": "resta"}, clean)
    assert data_updates == {}
    assert options["chiave_nascosta"] == {"a": 1}
    assert options["altra_nascosta"] == "resta"
    assert options["prezzo_luce"] is None
    assert options["comune"] is None
    assert options["boiler_sensor"] == ""
    assert options["scadenza_tariffa_gas"] == "2027-01-31"
    assert options["climate_zones"] == ["climate.sala", "climate.bagno"]
    # Ogni chiave mostrata è scritta nelle opzioni (niente resurrezioni
    # dai dati iniziali per i campi svuotati).
    for key in INSIGHTS_CLIMATE_KEYS + INSIGHTS_ENERGY_KEYS:
        assert key in options, key


def test_validation_italian_errors():
    cfg = view("insights", {}, {})
    cfg["cap"] = "123"
    _clean, error = validate("insights", cfg)
    assert "CAP" in error
    cfg = view("insights", {}, {})
    cfg["scadenza_tariffa_luce"] = "31/01/2027"
    _clean, error = validate("insights", cfg)
    assert "data valida" in error
    cfg = view("insights", {}, {})
    cfg["climate_zones"] = ["sensor.non_clima"]
    _clean, error = validate("insights", cfg)
    assert "non valida" in error
    cfg = view("insights", {}, {})
    cfg["notify_service"] = "telefono"
    clean, error = validate("insights", cfg)
    assert error is None and clean["notify_service"] == "notify.telefono"


def test_panel_insights_logo_searchable_snapshot_missing():
    js = PANEL.read_text(encoding="utf-8")
    assert "habix_insights:" in js  # logo Habix v4 nel catalogo/pagina
    assert "data-ssearch" in js and "data-spick" in js
    assert "_suiteSnapshot" in js
    # Snapshot prima del salvataggio: errore = form intatto.
    assert "this._suiteSnapshot();\n    this._suiteBusy" in js
    assert "d.missing" in js
    assert "Non installata o non ancora configurata" in js
    assert "sMissingUpdates" in js


def test_websocket_missing_payload_and_admin_async_response():
    src = WEBSOCKET.read_text(encoding="utf-8")
    assert '"missing": True' in src
    # Handler pagine Suite: admin + async_response (regola 22/12/2026).
    assert src.count("@websocket_api.require_admin") == \
        src.count("@websocket_api.async_response")
    assert 'f"jarvis_setup/{page}/get"' in src
    assert 'f"jarvis_setup/{page}/save"' in src
