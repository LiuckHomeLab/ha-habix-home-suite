"""Logica pura del wizard Jarvis Setup.

Nessun default personale, nessuna credenziale: il wizard rileva, propone un
piano esplicito e applica solo dopo conferma dell'amministratore.
"""

from __future__ import annotations

import copy
import re
from typing import Any

from .const import EXPORT_SCHEMA, VERSION

# Catalogo moduli. `repo` = repository GitHub installabile dal Marketplace;
# `published=False` = non ancora pubblicato, il wizard lo dichiara e salta.
MODULES: dict[str, dict[str, Any]] = {
    "base": {
        "name": "Base",
        "icon": "mdi:home-heart",
        "description": "Card Jarvis, API di supporto, controllo salute casa, notifiche famiglia e dashboard Home.",
        "integrations": [
            {"domain": "jarvis_cards", "name": "Jarvis Cards", "repo": "LiuckHomeLab/ha-jarvis-cards", "published": True},
            {"domain": "jarvis_api", "name": "Jarvis API", "repo": "LiuckHomeLab/ha-jarvis-api", "published": True},
            {"domain": "home_doctor", "name": "Home Doctor", "repo": "LiuckHomeLab/ha-home-doctor", "published": True},
        ],
        "dashboards": ["home"],
        "automations": [],
        "questions": ["persons", "notify"],
    },
    "sicurezza": {
        "name": "Sicurezza",
        "icon": "mdi:shield-home",
        "description": "Allarme Fracarro Defender, permessi per utente, card allarme e notifiche critiche.",
        "integrations": [
            {"domain": "fracarro_defender", "name": "Fracarro Defender", "repo": "LiuckHomeLab/ha-fracarro-defender", "published": True},
        ],
        "dashboards": ["sicurezza"],
        "automations": ["allarme_casa_vuota"],
        "questions": ["alarm_users"],
        "manual": ["Inserire IP MOD-LAN e codice allarme nella configurazione Fracarro (mai nel wizard)."],
    },
    "riscaldamento": {
        "name": "Riscaldamento",
        "icon": "mdi:radiator",
        "description": "Caleffi CODE: zone, preset, allarmi batteria/segnale e plancia Riscaldamento.",
        "integrations": [
            {"domain": "caleffi_code", "name": "Caleffi CODE", "repo": "LiuckHomeLab/ha-caleffi-code", "published": True},
        ],
        "dashboards": ["riscaldamento"],
        "automations": [],
        "questions": [],
        "manual": ["Accedere con l'account Caleffi nella configurazione dell'integrazione."],
    },
    "energia": {
        "name": "Energia",
        "icon": "mdi:flash",
        "description": "Indici Energia: PUN/PSV, confronto tariffa fissa/indicizzata e costo avvio elettrodomestici.",
        "integrations": [
            {"domain": "indici_energia", "name": "Indici Energia", "repo": "LiuckHomeLab/ha-indici-energia", "published": True},
        ],
        "dashboards": ["consumi"],
        "automations": [],
        "questions": ["tariff"],
    },
    "rifiuti": {
        "name": "Rifiuti",
        "icon": "mdi:recycle",
        "description": "Serit Rifiuti: calendario raccolte, conferma fuori/rientro e promemoria serale.",
        "integrations": [
            {"domain": "serit_rifiuti", "name": "Serit Rifiuti", "repo": "LiuckHomeLab/ha-serit-rifiuti", "published": True},
        ],
        "dashboards": [],
        "automations": [],
        "questions": ["municipality"],
    },
    "elettrodomestici": {
        "name": "Elettrodomestici",
        "icon": "mdi:washing-machine",
        "description": "Appliance Monitor: cicli, manutenzione, costo ciclo e gestione carichi (pausa, non arresto).",
        "integrations": [
            {"domain": "appliance_monitor", "name": "Appliance Monitor", "repo": "LiuckHomeLab/ha-appliance-monitor", "published": True},
        ],
        "dashboards": ["elettrodomestici"],
        "automations": [],
        "questions": ["appliances"],
        "manual": ["Associare sensori potenza/programma reali: nessun sensore segnaposto viene attivato."],
    },
    "spesa": {
        "name": "Spesa",
        "icon": "mdi:cart",
        "description": "Lista spesa Jarvis su entità todo (es. Bring), catalogo, ricorrenti e carte fedeltà.",
        "integrations": [
            {"domain": "jarvis_cards", "name": "Jarvis Cards", "repo": "LiuckHomeLab/ha-jarvis-cards", "published": True},
        ],
        "dashboards": ["spesa"],
        "automations": [],
        "questions": ["todo_entity"],
        "manual": ["Collegare prima la lista todo (es. integrazione Bring) se non presente."],
    },
    "giardino": {
        "name": "Giardino",
        "icon": "mdi:sprinkler-variant",
        "description": "Irrigazione a zone/orari, salto pioggia, pre-avviso e riepilogo stagionale.",
        "integrations": [
            {"domain": "giardino", "name": "Giardino", "repo": "LiuckHomeLab/ha-garden-irrigation", "published": True},
        ],
        "dashboards": ["giardino"],
        "automations": [],
        "questions": ["valves"],
        "manual": ["Il generale irrigazione resta spento finché le valvole reali non sono provate."],
    },
    "acqua": {
        "name": "Acqua",
        "icon": "mdi:water",
        "description": "Water Monitor: livello sale, consumi, perdite notturne e pompa.",
        "integrations": [
            {"domain": "water_monitor", "name": "Water Monitor", "repo": "LiuckHomeLab/ha-water-monitor", "published": False},
        ],
        "dashboards": [],
        "automations": [],
        "questions": [],
        "manual": ["Water Monitor non è ancora pubblicato: il wizard lo segnala e non lo installa."],
    },
}

DASHBOARDS: dict[str, dict[str, Any]] = {
    "home": {"title": "Home", "url_path": "dashboard-home-jarvis", "icon": "mdi:home", "sidebar": True},
    "sicurezza": {"title": "Sicurezza", "url_path": "dashboard-sicurezza-jarvis", "icon": "mdi:shield-home", "sidebar": True},
    "riscaldamento": {"title": "Riscaldamento", "url_path": "dashboard-riscaldamento-jarvis", "icon": "mdi:radiator", "sidebar": True},
    "consumi": {"title": "Consumi", "url_path": "dashboard-consumi-jarvis", "icon": "mdi:flash", "sidebar": True},
    "elettrodomestici": {"title": "Elettrodomestici", "url_path": "dashboard-elettrodomestici-jarvis", "icon": "mdi:washing-machine", "sidebar": True},
    "spesa": {"title": "Spesa", "url_path": "lista-spesa-jarvis", "icon": "mdi:cart", "sidebar": False},
    "giardino": {"title": "Giardino", "url_path": "dashboard-giardino-jarvis", "icon": "mdi:sprinkler-variant", "sidebar": True},
}

_SECRET_KEYS = re.compile(r"(password|token|secret|code|codice|credential|api_key|pin)", re.I)


def sanitize(value: Any) -> Any:
    """Rimuove ricorsivamente chiavi sensibili da export/import."""
    if isinstance(value, dict):
        return {k: sanitize(v) for k, v in value.items() if not _SECRET_KEYS.search(str(k))}
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    return value


def selected_integrations(modules: list[str]) -> list[dict[str, Any]]:
    """Integrazioni uniche dei moduli scelti, ordine stabile."""
    seen: dict[str, dict[str, Any]] = {}
    for module in modules:
        for integ in MODULES.get(module, {}).get("integrations", []):
            seen.setdefault(integ["domain"], integ)
    return list(seen.values())


def dashboard_template(key: str, answers: dict[str, Any]) -> dict[str, Any]:
    """Config Lovelace generata da template, solo card Jarvis/standard."""
    notify = answers.get("notify_service") or ""
    todo = answers.get("todo_entity") or "todo.casa"
    views: dict[str, list[dict[str, Any]]] = {
        "home": [{"title": "Home", "path": "home", "icon": "mdi:home", "type": "panel",
                  "cards": [{"type": "custom:jarvis-grid-card", "columns": 2, "mobile_columns": 1,
                             "cards": [{"type": "custom:jarvis-welcome-card"},
                                       {"type": "custom:jarvis-alarm-card",
                                        "entity": "alarm_control_panel.fracarro_defender_allarme"}]}]}],
        "sicurezza": [{"title": "Sicurezza", "path": "sicurezza", "icon": "mdi:shield-home",
                       "cards": [{"type": "custom:jarvis-alarm-card",
                                  "entity": "alarm_control_panel.fracarro_defender_allarme"}]}],
        "riscaldamento": [{"title": "Riscaldamento", "path": "riscaldamento", "icon": "mdi:radiator",
                           "cards": [{"type": "custom:jarvis-title-card", "title": "Riscaldamento"}]}],
        "consumi": [{"title": "Consumi", "path": "consumi", "icon": "mdi:flash",
                     "cards": [{"type": "custom:indici-energia-card"}]}],
        "elettrodomestici": [{"title": "Elettrodomestici", "path": "elettrodomestici",
                              "icon": "mdi:washing-machine",
                              "cards": [{"type": "custom:appliance-monitor-home-card"}]}],
        "spesa": [{"title": "Spesa", "path": "spesa", "icon": "mdi:cart", "type": "panel",
                   "cards": [{"type": "custom:jarvis-shopping-card", "entity": todo,
                              "title": "Casa", **({"notify_service": notify} if notify else {})}]}],
        "giardino": [{"title": "Giardino", "path": "giardino", "icon": "mdi:sprinkler-variant",
                      "cards": [{"type": "custom:giardino-card"}]}],
    }
    return {"views": copy.deepcopy(views[key])}


def automation_templates(modules: list[str], answers: dict[str, Any]) -> list[dict[str, Any]]:
    """Automazioni standard: categoria ed etichetta sempre con lo stesso nome."""
    notify = answers.get("notify_service") or "notify.notify"
    out: list[dict[str, Any]] = []
    if "sicurezza" in modules:
        out.append({
            "id": "jarvis_setup_allarme_casa_vuota",
            "alias": "Allarme - Ricorda attivazione quando casa è vuota",
            "description": "Creata da Jarvis Setup: casa vuota da 2 minuti e allarme disarmato.",
            "category": "Sicurezza",
            "labels": ["Sicurezza"],
            "mode": "single",
            "trigger": [{"platform": "state", "entity_id": "zone.home", "to": "0",
                         "for": {"minutes": 2}}],
            "condition": [
                {"condition": "state", "entity_id": "zone.home", "state": "0"},
                {"condition": "state",
                 "entity_id": "alarm_control_panel.fracarro_defender_allarme",
                 "state": "disarmed"},
            ],
            "action": [{"service": notify,
                        "data": {"title": "🔓 Nessuno è in casa",
                                 "message": "L'allarme è disattivo. Tocca per armare con codice.",
                                 "data": {"url": "/dashboard-home-jarvis?jarvis-alarm=1"}}}],
        })
    return out


def build_plan(modules: list[str], detection: dict[str, Any],
               answers: dict[str, Any]) -> dict[str, Any]:
    """Piano esplicito prima di applicare: installa/configura/manuale."""
    modules = [m for m in modules if m in MODULES]
    loaded = set(detection.get("loaded_components") or [])
    configured = set(detection.get("configured_domains") or [])
    existing_dash = set(detection.get("dashboards") or [])
    steps: list[dict[str, Any]] = [{
        "kind": "backup", "title": "Snapshot di rollback",
        "detail": "Salva dashboard, automazioni e opzioni attuali prima di modificare.",
        "status": "ready",
    }]
    for integ in selected_integrations(modules):
        if not integ["published"]:
            status, detail = "manual", "Non ancora pubblicato: nessuna installazione."
        elif integ["domain"] in configured:
            status, detail = "done", "Già configurata: viene mantenuta."
        elif integ["domain"] in loaded:
            status, detail = "configure", "Installata: da configurare dall'interfaccia."
        else:
            status, detail = "install", f"Installa {integ['repo']} dal Marketplace."
        steps.append({"kind": "integration", "domain": integ["domain"],
                      "repo": integ["repo"], "title": integ["name"],
                      "detail": detail, "status": status})
    if answers.get("notify_recipients"):
        steps.append({"kind": "notify", "title": "Notifiche famiglia",
                      "detail": "Gruppo notify in Jarvis API verso i telefoni scelti, "
                                "con pulsanti e dati Companion preservati.",
                      "status": "ready" if "jarvis_api" in configured else "configure"})
    dash_keys: list[str] = []
    for module in modules:
        for key in MODULES[module]["dashboards"]:
            if key not in dash_keys:
                dash_keys.append(key)
    for key in dash_keys:
        meta = DASHBOARDS[key]
        exists = meta["url_path"] in existing_dash
        steps.append({"kind": "dashboard", "key": key, "url_path": meta["url_path"],
                      "title": f"Plancia {meta['title']}",
                      "detail": "Esiste già: non viene sovrascritta." if exists
                                else "Creata da template Jarvis Cards.",
                      "status": "done" if exists else "ready"})
    for auto in automation_templates(modules, answers):
        steps.append({"kind": "automation", "id": auto["id"], "title": auto["alias"],
                      "detail": f"Categoria ed etichetta: {auto['category']}.",
                      "status": "ready"})
    for module in modules:
        for note in MODULES[module].get("manual", []):
            steps.append({"kind": "manual", "title": MODULES[module]["name"],
                          "detail": note, "status": "manual"})
    steps.append({"kind": "health", "title": "Verifica finale",
                  "detail": "Health check moduli, dashboard, notifiche e backup.",
                  "status": "ready"})
    return {"modules": modules, "steps": steps,
            "dashboards": dash_keys,
            "automations": [a["id"] for a in automation_templates(modules, answers)]}


def health_check(modules: list[str], detection: dict[str, Any],
                 answers: dict[str, Any]) -> dict[str, Any]:
    """Verifica finale dichiarata: ok / da fare / manuale, niente invenzioni."""
    configured = set(detection.get("configured_domains") or [])
    dashboards = set(detection.get("dashboards") or [])
    checks: list[dict[str, Any]] = []
    checks.append({"name": "Home Assistant", "status": "ok",
                   "detail": f"Versione {detection.get('ha_version') or 'sconosciuta'}."})
    backup = detection.get("backup") or {}
    checks.append({"name": "Backup", "status": "ok" if backup.get("last_success") else "todo",
                   "detail": (f"Ultimo riuscito: {backup['last_success']}."
                              if backup.get("last_success")
                              else "Nessun backup riuscito rilevato: attivarlo in Impostazioni → Sistema → Backup.")})
    for integ in selected_integrations(modules):
        if not integ["published"]:
            status, detail = "manual", "Non ancora pubblicato."
        elif integ["domain"] in configured:
            status, detail = "ok", "Configurata."
        else:
            status, detail = "todo", "Da installare/configurare."
        checks.append({"name": integ["name"], "status": status, "detail": detail})
    for module in modules:
        for key in MODULES[module]["dashboards"]:
            meta = DASHBOARDS[key]
            checks.append({"name": f"Plancia {meta['title']}",
                           "status": "ok" if meta["url_path"] in dashboards else "todo",
                           "detail": meta["url_path"]})
    if answers.get("notify_recipients"):
        services = set(detection.get("notify_services") or [])
        missing = [r for r in answers["notify_recipients"] if r not in services]
        checks.append({"name": "Notifiche famiglia",
                       "status": "ok" if not missing else "todo",
                       "detail": "Destinatari presenti." if not missing
                                 else f"Mancano: {', '.join(missing)}"})
    score = round(100 * sum(1 for c in checks if c["status"] == "ok") / max(1, len(checks)))
    return {"score": score, "checks": checks,
            "todo": [c for c in checks if c["status"] != "ok"]}


def export_config(modules: list[str], answers: dict[str, Any]) -> dict[str, Any]:
    """Export portabile senza credenziali."""
    return {"schema": EXPORT_SCHEMA, "version": VERSION,
            "modules": [m for m in modules if m in MODULES],
            "answers": sanitize(copy.deepcopy(answers))}


def import_config(payload: dict[str, Any]) -> dict[str, Any]:
    """Valida un export e restituisce moduli/risposte sanificate."""
    if not isinstance(payload, dict) or payload.get("schema") != EXPORT_SCHEMA:
        raise ValueError("Formato non riconosciuto: atteso jarvis-setup/1.")
    modules = [m for m in payload.get("modules") or [] if m in MODULES]
    answers = sanitize(payload.get("answers") or {})
    if not isinstance(answers, dict):
        raise ValueError("Risposte non valide.")
    return {"modules": modules, "answers": answers}


def rollback_plan(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    """Azioni di rollback dallo snapshot salvato prima dell'applicazione."""
    actions: list[dict[str, Any]] = []
    for url_path in snapshot.get("created_dashboards") or []:
        actions.append({"kind": "delete_dashboard", "url_path": url_path})
    for url_path, config in (snapshot.get("dashboard_configs") or {}).items():
        actions.append({"kind": "restore_dashboard", "url_path": url_path, "config": config})
    for auto_id in snapshot.get("created_automations") or []:
        actions.append({"kind": "delete_automation", "id": auto_id})
    for entry_id, options in (snapshot.get("entry_options") or {}).items():
        actions.append({"kind": "restore_options", "entry_id": entry_id, "options": options})
    return actions
