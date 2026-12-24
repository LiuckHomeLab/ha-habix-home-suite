"""Test backup configurazioni + centro aggiornamenti (logica pura)."""

import json
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest

pkg = Path(__file__).parents[1] / "custom_components" / "jarvis_setup"
module = types.ModuleType("jarvis_setup")
module.__path__ = [str(pkg)]
sys.modules.setdefault("jarvis_setup", module)
from jarvis_setup.backup_updates import (  # noqa: E402
    ENCRYPTED_FORMAT,
    aggregate_updates,
    build_backup,
    compatibility,
    is_secret_key,
    merge_by_id,
    merge_entry_options,
    preview_backup,
    sanitize_backup,
    validate_backup,
    version_newer,
)
from jarvis_setup.logic import HABIX_INTEGRATIONS  # noqa: E402

PANEL = pkg / "frontend" / "jarvis-setup-panel.js"


def _sections():
    return {
        "suite": {"available": True, "data": {
            "modules": ["base"], "answers": {"notify_group_name": "famiglia"}}},
        "entry_options": {"available": True, "data": {"entries": [
            {"domain": "smart_basket", "name": "Smart Basket",
             "title": "Smart Basket",
             "options": {"todo_entity": "todo.spesa",
                         "api_token": "segreto", "nested": {"password": "x"}}},
            {"domain": "key_vault", "name": "Key Vault", "title": "Key Vault",
             "options": {"qualsiasi": "vaultsentinel"}},
        ]}},
        "shortcuts": {"available": True, "data": {"shortcuts": {
            "a": {"id": "a", "name": "Arrivo", "pin": "1234"},
            "b": {"id": "b", "name": "Notte"}}}},
        "reminder": {"available": False, "data": {}},
        "waste": {"available": True, "data": {"entries": [
            {"domain": "serit_rifiuti", "name": "Waste",
             "title": "Rifiuti", "options": {"notify_enabled": True}}]}},
        "smart_basket": {"available": True, "data": {
            "associations": {"latte": {"name": "Latte", "icon": "🥛"}},
            "barcodes": {"800123": {"name": "Latte"}},
            "loyalty_cards": {"c1": {"code": "9999"}}}},
    }


def test_sanitize_recursive_secrets():
    clean = sanitize_backup({
        "password": "x", "nested": [{"api_token": "y", "ok": 1}],
        "alarm_code": "1", "pin": "2", "shipping": "resta",
        "codice_allarme": "3", "card_number": "4"})
    assert clean == {"nested": [{"ok": 1}], "shipping": "resta"}
    assert is_secret_key("refresh_token") and not is_secret_key("shipping")
    # Il codice a barre prodotto resta solo con keep_keys esplicito.
    assert sanitize_backup({"code": "800"}, frozenset({"code"})) == {"code": "800"}
    assert sanitize_backup({"code": "800"}) == {}


def test_build_backup_excludes_key_vault_and_secrets():
    backup = build_backup(_sections(), created_at="2026-12-23T20:00:00+00:00",
                          ha_version="2026.12.2")
    text = json.dumps(backup)
    assert backup["schema"] == "habix-backup/1"
    assert "segreto" not in text and "vaultsentinel" not in text
    assert "9999" not in text and "1234" not in text
    domains = [e["domain"] for e in
               backup["sections"]["entry_options"]["data"]["entries"]]
    assert domains == ["smart_basket"]
    assert backup["sections"]["reminder"]["available"] is False
    assert backup["sections"]["reminder"]["restorable"] is False
    assert backup["sections"]["shortcuts"]["count"] == 2


def test_validate_backup_rejects_encrypted_and_unknown():
    with pytest.raises(ValueError, match="cifrato"):
        validate_backup({"schema": ENCRYPTED_FORMAT["schema"]})
    with pytest.raises(ValueError, match="non riconosciuto"):
        validate_backup({"schema": "altro/9", "sections": {}})
    backup = build_backup(_sections(), created_at="x", ha_version=None)
    backup["sections"]["inventata"] = {"data": {}}
    clean = validate_backup(backup)
    assert clean["unknown_sections"] == ["inventata"]
    assert "inventata" not in clean["sections"]


def test_preview_conflicts_and_restorable():
    backup = build_backup(_sections(), created_at="x", ha_version="2026.12.2")
    current = _sections()
    current["shortcuts"] = {"available": True, "data": {"shortcuts": {
        "a": {"id": "a"}, "z": {"id": "z"}}}}
    current["reminder"] = {"available": True, "data": {"reminders": {}}}
    preview = preview_backup(backup, current)
    rows = {r["key"]: r for r in preview["sections"]}
    assert rows["shortcuts"]["restorable"] is True
    assert any("1 elementi già presenti" in c
               for c in rows["shortcuts"]["conflicts"])
    assert any("restano intatti" in c for c in rows["shortcuts"]["conflicts"])
    # Sezione vuota nel backup: dichiarata, non ripristinabile.
    assert rows["reminder"]["restorable"] is False
    assert any("opzioni esistenti aggiornate" in c
               for c in rows["entry_options"]["conflicts"])
    assert any("Carte fedeltà" in c for c in rows["smart_basket"]["conflicts"])


def test_preview_missing_integration_not_restorable():
    backup = build_backup(_sections(), created_at="x", ha_version=None)
    current = _sections()
    current["shortcuts"] = {"available": False, "data": {}}
    rows = {r["key"]: r for r in preview_backup(backup, current)["sections"]}
    assert rows["shortcuts"]["restorable"] is False
    assert any("non presente" in c for c in rows["shortcuts"]["conflicts"])


def test_merge_entry_options_preserves_hidden_and_secrets():
    merged = merge_entry_options(
        {"host": "192.168.1.10", "password": "vera", "tecnico": 1,
         "notify": False},
        {"notify": True, "password": "dal-file", "nuova": 2})
    assert merged == {"host": "192.168.1.10", "password": "vera",
                      "tecnico": 1, "notify": True, "nuova": 2}


def test_merge_by_id_union_never_deletes():
    merged, new, updated = merge_by_id({"a": 1, "z": 9}, {"a": 2, "b": 3})
    assert merged == {"a": 2, "z": 9, "b": 3}
    assert (new, updated) == (1, 1)


def test_version_and_compatibility():
    assert version_newer("0.5.0", "0.4.6") is True
    assert version_newer("2026.12.2", "2026.12.10") is False
    assert version_newer(None, "1.0") is None
    assert compatibility("Novità varie", "2026.12.2")["status"] == "ignota"
    ok = compatibility("Richiede Home Assistant >= 2026.10.0", "2026.12.2")
    assert ok["status"] == "ok" and ok["required_ha"] == "2026.10.0"
    bad = compatibility("Home Assistant >= 2027.2.0", "2026.12.2")
    assert bad["status"] == "attenzione"


def test_aggregate_updates_kinds_catalog_and_app():
    states = [
        {"entity_id": "update.home_assistant_core_update", "state": "on",
         "platform": "hassio", "device_id": None,
         "attributes": {"friendly_name": "Home Assistant Core",
                        "title": "Home Assistant Core",
                        "installed_version": "2026.12.2",
                        "latest_version": "2026.12.3",
                        "release_summary": "Fix vari",
                        "release_url": "https://example.invalid/r"}},
        {"entity_id": "update.smart_basket_update", "state": "on",
         "platform": "hacs", "device_id": None,
         "attributes": {"friendly_name": "Smart Basket",
                        "installed_version": "0.2.4",
                        "latest_version": "0.2.5"}},
        {"entity_id": "update.televisore_firmware", "state": "on",
         "platform": "lg", "device_id": "dev1",
         "attributes": {"friendly_name": "TV firmware",
                        "installed_version": "1.0", "latest_version": "1.1"}},
        {"entity_id": "update.meteo", "state": "off",
         "platform": "meteo", "device_id": None,
         "attributes": {"friendly_name": "Meteo",
                        "installed_version": "2.0", "latest_version": "2.0"}},
    ]
    detection = {
        "smart_basket": {"installed": True, "version": "0.2.4"},
        "habix_confirm": {"installed": True, "version": "0.1.9"},
        "habix_shortcuts": {"installed": True, "version": "0.1.4"},
        "key_vault": {"installed": True, "version": "0.1.14"},
    }
    app = {"available_version": "0.4.1", "apk_url": "https://example.invalid/a",
           "devices": [{"name": "Telefono", "app_version": "0.4.0"}]}
    result = aggregate_updates(states, HABIX_INTEGRATIONS, detection, app,
                               "2026.12.2")
    rows = {r["id"]: r for r in result["rows"]}
    assert "update.home_assistant_core_update" not in rows
    assert rows["update.smart_basket_update"]["kind"] == "habix"
    assert rows["update.smart_basket_update"]["installable"] is True
    assert "update.televisore_firmware" not in rows
    assert "update.meteo" not in rows
    assert {r["kind"] for r in rows.values()} <= {"habix", "app"}
    # Catalogo Habix inclusi Confirm/Shortcuts anche senza update entity.
    assert rows["habix:habix_confirm"]["installed_version"] == "0.1.9"
    assert rows["habix:habix_shortcuts"]["installed_version"] == "0.1.4"
    assert rows["habix:habix_confirm"]["installable"] is False
    assert rows["habix:habix_confirm"]["note"] == ""
    # App: aggiornamento dichiarato, mai installabile da HA.
    assert rows["habix_home_app"]["update_available"] is True
    assert rows["habix_home_app"]["installable"] is False
    assert result["counts"]["installable"] == 1


def test_aggregate_updates_app_unknown_declared():
    result = aggregate_updates([], HABIX_INTEGRATIONS, {}, None, "2026.12.2")
    app = [r for r in result["rows"] if r["id"] == "habix_home_app"][0]
    assert app["installed_version"] is None
    assert "non nota" in app["note"]


def test_marketplace_refresh_targets_only_suite_catalog():
    from jarvis_setup.backup_updates import marketplace_refresh_targets

    repos = [
        {"id": 1492469197,
         "full_name": "LiuckHomeLab/ha-waste-collection-calendar"},
        {"id": 42, "full_name": "altro/repo"},
        {"id": 43, "full_name": "LiuckHomeLab/ha-smart-basket"},
    ]
    targets = marketplace_refresh_targets(repos, HABIX_INTEGRATIONS)
    assert [t["repository_id"] for t in targets] == ["43", "1492469197"]
    assert [t["domain"] for t in targets] == [
        "smart_basket", "serit_rifiuti"]


def test_app_device_label_model_and_unknown_version():
    app = {"available_version": "0.4.2", "devices": [
        {"name": "23090RA98G", "user_name": "Luca", "app_version": None},
        {"name": "Telefono Giulia", "user_name": "Giulia",
         "app_version": "0.4.1"},
    ]}
    result = aggregate_updates([], HABIX_INTEGRATIONS, {}, app,
                               "2026.12.3")
    row = [r for r in result["rows"] if r["id"] == "habix_home_app"][0]
    assert row["installed_version"] == (
        "Telefono di Luca · versione non nota, "
        "Telefono Giulia · v0.4.1")
    assert "23090RA98G" not in row["installed_version"]
    assert "?" not in row["installed_version"]


def test_catalog_includes_confirm_and_shortcuts_once():
    domains = [i["domain"] for i in HABIX_INTEGRATIONS]
    assert domains.count("habix_confirm") == 1
    assert domains.count("habix_shortcuts") == 1


def test_encrypted_format_matches_panel_webcrypto():
    js = PANEL.read_text(encoding="utf-8")
    assert ENCRYPTED_FORMAT["schema"] in js
    assert "AES-GCM" in js and "PBKDF2" in js and "SHA-256" in js
    assert str(ENCRYPTED_FORMAT["iterations"]) in js
    # La password non viene mai mandata al backend.
    assert "backup/export" in js
    assert "password: bk.password" not in js


@pytest.mark.skipif(not shutil.which("node"), reason="node assente")
def test_encrypted_format_roundtrip_node_webcrypto():
    script = """
const subtle = crypto.subtle;
const b64 = b => Buffer.from(b).toString('base64');
const unb64 = s => new Uint8Array(Buffer.from(s, 'base64'));
async function key(pw, salt, it) {
  const m = await subtle.importKey('raw', new TextEncoder().encode(pw),
    'PBKDF2', false, ['deriveKey']);
  return subtle.deriveKey({name:'PBKDF2', salt, iterations: it,
    hash:'SHA-256'}, m, {name:'AES-GCM', length:256}, false,
    ['encrypt','decrypt']);
}
(async () => {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const plain = JSON.stringify({schema:'habix-backup/1', ok:true});
  const data = await subtle.encrypt({name:'AES-GCM', iv},
    await key('prova', salt, %d), new TextEncoder().encode(plain));
  const file = {schema:'%s', iterations:%d, salt:b64(salt), iv:b64(iv),
    data:b64(new Uint8Array(data))};
  const out = await subtle.decrypt({name:'AES-GCM', iv:unb64(file.iv)},
    await key('prova', unb64(file.salt), file.iterations), unb64(file.data));
  console.log(new TextDecoder().decode(out));
  try {
    await subtle.decrypt({name:'AES-GCM', iv:unb64(file.iv)},
      await key('sbagliata', unb64(file.salt), file.iterations),
      unb64(file.data));
    console.log('WRONG-PASSWORD-ACCEPTED');
  } catch { console.log('wrong-password-rejected'); }
})();
""" % (ENCRYPTED_FORMAT["iterations"], ENCRYPTED_FORMAT["schema"],
       ENCRYPTED_FORMAT["iterations"])
    proc = subprocess.run(["node", "-e", script], capture_output=True,
                          text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert '"ok":true' in proc.stdout
    assert "wrong-password-rejected" in proc.stdout
    assert "WRONG-PASSWORD-ACCEPTED" not in proc.stdout


def test_updates_panel_only_suite_and_compact_when_current():
    js = PANEL.read_text(encoding="utf-8")
    assert "Solo app della suite Habix" in js
    assert "Altre integrazioni" not in js
    assert "Home Assistant e sistema" not in js
    assert 'r.kind === "habix" || r.kind === "app"' in js
    assert '"Installata " + this._esc(version(r.installed_version))' in js
    # Dettagli release/compatibilità solo nel ramo aggiornamento reale.
    current = js.split("if (!r.update_available) {", 1)[1].split("return `", 1)[0]
    assert "compatibilità" not in current
    assert "Novità della release" not in current
    # Apertura Centro aggiornamenti ricontrolla Marketplace; pulsante
    # forza il controllo oltre il throttle backend.
    assert "Controlla aggiornamenti" in js
    assert "force_refresh: true" in js
    assert "this._up.checking = true" in js


def test_aggregate_updates_missing_suite_apps_installable():
    from jarvis_setup.backup_updates import find_marketplace_repository

    result = aggregate_updates([], HABIX_INTEGRATIONS, {
        "smart_basket": {"installed": True, "version": "0.2.4"},
    }, None, "2026.12.3")
    rows = {r["domain"]: r for r in result["rows"] if r["kind"] == "habix"}
    assert rows["smart_basket"]["status"] == "installed"
    assert rows["smart_basket"]["install_missing"] is False
    assert rows["key_vault"]["status"] == "missing"
    assert rows["key_vault"]["installed_version"] is None
    assert rows["key_vault"]["install_missing"] is True
    assert rows["key_vault"]["repo"] == "LiuckHomeLab/ha-key-vault"
    assert result["counts"]["missing"] == len(HABIX_INTEGRATIONS) - 1
    assert all(r["repo"] for r in rows.values())
    # App telefono mai installabile da HA.
    app = [r for r in result["rows"] if r["kind"] == "app"][0]
    assert app["install_missing"] is False

    repos = [{"id": 42, "full_name": "LiuckHomeLab/ha-key-vault"},
             {"id": 7, "full_name": "altro/repo"}]
    assert find_marketplace_repository(
        repos, "liuckhomelab/HA-KEY-VAULT")["id"] == 42
    assert find_marketplace_repository(repos, "LiuckHomeLab/assente") is None
    with pytest.raises(ValueError, match="Più voci Marketplace"):
        find_marketplace_repository(repos + [dict(repos[0], id=43)],
                                    "LiuckHomeLab/ha-key-vault")


def test_guided_setup_hidden_but_code_kept_and_missing_install_ui():
    js = PANEL.read_text(encoding="utf-8")
    assert "const GUIDED_SETUP_VISIBLE = false" in js
    assert '${GUIDED_SETUP_VISIBLE ? `<button class="setupBtn" id="toSetup">' in js
    assert 'if (!GUIDED_SETUP_VISIBLE && this._view === "setup")' in js
    # Codice wizard conservato, riattivabile con la costante.
    assert "🪄 Setup guidato" in js
    assert "Non installata" in js
    assert "Conferma installazione" in js
    assert "jarvis_setup/updates/install_missing" in js
    assert "confirm: true" in js
    assert "habix-home-suite-panel-0-5-3" in js
