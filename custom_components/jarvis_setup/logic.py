"""Logica pura Habix Home Suite e setup guidato.

Nessun default personale, nessuna credenziale: il wizard rileva, propone un
piano esplicito e applica solo dopo conferma dell'amministratore.
"""

from __future__ import annotations

import copy
import re
from typing import Any

from .const import EXPORT_SCHEMA, LEGACY_EXPORT_SCHEMA, VERSION

# Catalogo moduli. `repo` = repository GitHub installabile dal Marketplace;
# `published=False` = non ancora pubblicato, il wizard lo dichiara e salta.
MODULES: dict[str, dict[str, Any]] = {
    "base": {
        "name": "Base",
        "icon": "mdi:home-heart",
        "description": "Card per le plance e controllo salute della casa.",
        "integrations": [
            {"domain": "jarvis_cards", "name": "Habix Cards", "repo": "LiuckHomeLab/ha-habix-cards", "published": True},
            {"domain": "home_doctor", "name": "Home Doctor", "repo": "LiuckHomeLab/ha-home-doctor", "published": True},
        ],
        "dashboards": [],
        "automations": [],
        "questions": [],
    },
    "sicurezza": {
        "name": "Sicurezza",
        "icon": "mdi:shield-home",
        "description": "Allarme Fracarro Defender, permessi per utente e notifiche critiche.",
        "integrations": [
            {"domain": "fracarro_defender", "name": "Fracarro Defender", "repo": "LiuckHomeLab/ha-fracarro-defender", "published": True},
        ],
        "dashboards": [],
        "automations": ["allarme_casa_vuota"],
        "questions": ["alarm_users"],
        "manual": ["Inserire IP MOD-LAN e codice allarme dal flusso Fracarro; permessi e notifiche poi dalla pagina Habix (codice mai nel wizard)."],
    },
    "riscaldamento": {
        "name": "Riscaldamento",
        "icon": "mdi:radiator",
        "description": "Caleffi CODE: zone, preset e allarmi batteria/segnale.",
        "integrations": [
    {"domain": "caleffi_code", "name": "Caleffi CODE", "repo": "LiuckHomeLab/ha-caleffi-code", "published": True},
        ],
        "dashboards": [],
        "automations": [],
        "questions": [],
        "manual": ["Accedere con l'account Caleffi dal suo flusso; soglie e avvisi poi dalla pagina Habix."],
    },
    "energia": {
        "name": "Energia",
        "icon": "mdi:flash",
        "description": "Indici Energia e Habix Insights: PUN/PSV, confronto tariffa fissa/indicizzata, analisi clima e costo avvio elettrodomestici.",
        "integrations": [
            {"domain": "indici_energia", "name": "Indici Energia", "repo": "LiuckHomeLab/ha-indici-energia", "published": True},
            {"domain": "habix_insights", "name": "Habix Insights", "repo": "LiuckHomeLab/ha-habix-insights", "published": True},
        ],
        "dashboards": [],
        "automations": [],
        "questions": ["tariff"],
    },
    "rifiuti": {
        "name": "Rifiuti",
        "icon": "mdi:recycle",
        "description": "Waste Collection Calendar: calendario raccolte, conferma fuori/ritirato e promemoria serale.",
        "integrations": [
            {"domain": "serit_rifiuti", "name": "Waste Collection Calendar", "repo": "LiuckHomeLab/ha-waste-collection-calendar", "published": True},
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
        "dashboards": [],
        "automations": [],
        "questions": ["appliances"],
        "manual": ["Associare sensori potenza/programma reali: nessun sensore segnaposto viene attivato."],
    },
    "spesa": {
        "name": "Spesa",
        "icon": "mdi:cart",
        "description": "Smart Basket: lista spesa, catalogo, ricorrenti, barcode e carte fedeltà.",
        "integrations": [
            {"domain": "smart_basket", "name": "Smart Basket", "repo": "LiuckHomeLab/ha-smart-basket", "published": True},
        ],
        "dashboards": [],
        "automations": [],
        "questions": ["todo_entity"],
        "manual": ["Scegliere lista, ricorrenti, barcode e carte dalla pagina Habix Smart Basket."],
    },
    "promemoria": {
        "name": "Promemoria",
        "icon": "mdi:bell-outline",
        "description": "Reminder Hub: promemoria con destinatari, pausa, salta, rimanda e recupero dopo riavvio.",
        "integrations": [
            {"domain": "reminder_hub", "name": "Reminder Hub", "repo": "LiuckHomeLab/ha-reminder-hub", "published": True},
        ],
        "dashboards": [],
        "automations": [],
        "questions": [],
        "manual": [],
    },
    "giardino": {
        "name": "Giardino",
        "icon": "mdi:sprinkler-variant",
        "description": "Water & Garden Control: irrigazione a zone/orari, salto pioggia e riepilogo stagionale.",
        "integrations": [
            {"domain": "giardino", "name": "Water & Garden Control", "repo": "LiuckHomeLab/ha-water-garden-control", "published": True},
        ],
        "dashboards": [],
        "automations": [],
        "questions": ["valves"],
        "manual": ["Il generale irrigazione resta spento finché le valvole reali non sono provate."],
    },
    "acqua": {
        "name": "Acqua",
        "icon": "mdi:water",
        "description": "Modulo Acqua casa di Water & Garden Control: livello sale, consumi, perdite e pompa.",
        "integrations": [
            {"domain": "giardino", "name": "Water & Garden Control", "repo": "LiuckHomeLab/ha-water-garden-control", "published": True},
        ],
        "dashboards": [],
        "automations": [],
        "questions": [],
        "manual": ["Attivare il modulo Acqua casa dalla pagina Habix Water & Garden Control."],
    },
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

# Catalogo Habix Home Suite: integrazioni raggruppate nella pagina unica.
# `open_path` = pagina propria dell'integrazione quando esiste, altrimenti
# la sua pagina in Impostazioni HA (opzioni/configurazione).
HABIX_CATEGORIES: list[dict[str, Any]] = [
    {"key": "casa", "name": "Casa quotidiana", "icon": "🛒"},
    {"key": "sicurezza", "name": "Sicurezza", "icon": "🔒"},
    {"key": "energia", "name": "Energia e clima", "icon": "⚡"},
    {"key": "acqua", "name": "Acqua e giardino", "icon": "💧"},
    {"key": "sistema", "name": "Sistema", "icon": "🩺"},
]

HABIX_INTEGRATIONS: list[dict[str, Any]] = [
    {"domain": "smart_basket", "repo": "LiuckHomeLab/ha-smart-basket", "name": "Smart Basket", "category": "casa",
     "icon": "🛒", "subtitle": "Spesa", "requires_config": True,
     "config_page": "smart_basket",
     "description": "Lista della spesa, catalogo, carte fedeltà e modalità carrello."},
    {"domain": "reminder_hub", "repo": "LiuckHomeLab/ha-reminder-hub", "name": "Reminder Hub", "category": "casa",
     "icon": "⏰", "subtitle": "Promemoria", "requires_config": True,
     "config_page": "reminder", "open_path": "/reminder-hub",
     "description": "Promemoria con destinatari, pausa, salta e rimanda."},
    {"domain": "habix_shortcuts", "repo": "LiuckHomeLab/ha-habix-shortcuts", "name": "Habix Shortcuts",
     "category": "casa", "icon": "👆", "subtitle": "Shortcut e widget",
     "requires_config": True, "open_path": "/habix-shortcuts",
     "description": "Shortcut multi-azione configurabili e widget telefono, con impronta per le azioni sensibili."},
    {"domain": "serit_rifiuti", "repo": "LiuckHomeLab/ha-waste-collection-calendar", "name": "Waste Collection Calendar",
     "category": "casa", "icon": "♻️", "subtitle": "Rifiuti",
     "requires_config": True, "config_page": "waste",
     "description": "Calendario raccolte, conferma fuori/ritirato e promemoria serale."},
    {"domain": "fracarro_defender", "repo": "LiuckHomeLab/ha-fracarro-defender", "name": "Fracarro Defender",
     "category": "sicurezza", "icon": "🛡️", "subtitle": "Allarme",
     "requires_config": True, "config_page": "fracarro",
     "description": "Allarme, permessi per utente e notifiche critiche."},
    {"domain": "key_vault", "repo": "LiuckHomeLab/ha-key-vault", "name": "Key Vault",
     "category": "sicurezza", "icon": "🔑", "subtitle": "Password e PIN",
     "requires_config": True, "open_path": "/key-vault",
     "description": "Credenziali private per utente, cifrate, con condivisione e revoca."},
    {"domain": "habix_confirm", "repo": "LiuckHomeLab/ha-habix-confirm", "name": "Habix Confirm",
     "category": "sicurezza", "icon": "🫆", "subtitle": "Impronta e app",
     "requires_config": True, "open_path": "/habix-confirm",
     "description": "Conferma con impronta dal telefono e app Habix Home con widget."},
    {"domain": "caleffi_code", "repo": "LiuckHomeLab/ha-caleffi-code", "name": "Caleffi CODE", "category": "energia",
     "icon": "🌡️", "subtitle": "Riscaldamento", "requires_config": True,
     "config_page": "caleffi",
     "description": "Zone, preset e avvisi batteria/segnale dei sensori."},
    {"domain": "indici_energia", "repo": "LiuckHomeLab/ha-indici-energia", "name": "Indici Energia", "category": "energia",
     "icon": "📈", "subtitle": "Tariffe", "requires_config": True, "config_page": "indici",
     "description": "Confronto tariffa fissa e indicizzata, PUN e PSV."},
    {"domain": "habix_insights", "repo": "LiuckHomeLab/ha-habix-insights", "name": "Habix Insights",
     "category": "energia", "icon": "📊", "subtitle": "Analisi clima e prezzi",
     "requires_config": True, "config_page": "insights",
     "description": "Analisi riscaldamento e pompe di calore, tariffe luce e gas e proposte di cambio offerta."},
    {"domain": "appliance_monitor", "repo": "LiuckHomeLab/ha-appliance-monitor", "name": "Appliance Monitor",
     "category": "energia", "icon": "🧺", "subtitle": "Elettrodomestici",
     "requires_config": True, "config_page": "appliance",
     "description": "Cicli, costi, manutenzione e gestione carichi."},
    {"domain": "giardino", "repo": "LiuckHomeLab/ha-water-garden-control", "name": "Water & Garden Control",
     "category": "acqua", "icon": "🌱", "subtitle": "Irrigazione e acqua",
     "requires_config": True, "config_page": "water",
     "description": "Irrigazione, acqua casa, sale, consumi e perdite."},
    {"domain": "home_doctor", "repo": "LiuckHomeLab/ha-home-doctor", "name": "Home Doctor", "category": "sistema",
     "icon": "🩺", "subtitle": "Salute del sistema", "requires_config": True,
     "config_page": "home_doctor", "open_path": "/home-doctor",
     "description": "Problemi, backup e risorse."},
    {"domain": "jarvis_cards", "repo": "LiuckHomeLab/ha-habix-cards", "name": "Habix Cards", "category": "sistema",
     "icon": "🧩", "subtitle": "Card plance", "requires_config": False,
     "config_page": "jarvis_cards",
     "description": "Card generiche per le plance. Nessuna configurazione richiesta."},
]


def _norm(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def habix_overview(detection: dict[str, Any]) -> dict[str, Any]:
    """Stato Habix da rilevamento: installata/configurata/da configurare.

    ``detection["integrations"]`` mappa dominio -> {installed, version,
    entries: [{state, disabled}]}. Senza quella mappa si ripiega su
    loaded_components/configured_domains (compatibilità e test).
    """
    loaded = set(detection.get("loaded_components") or [])
    configured = set(detection.get("configured_domains") or [])
    detected = detection.get("integrations") or {}
    updates = detection.get("updates") or []
    items: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    for meta in HABIX_INTEGRATIONS:
        domain = meta["domain"]
        info = detected.get(domain) or {}
        entries = info.get("entries") or []
        installed = bool(info.get("installed")) or domain in loaded \
            or domain in configured or bool(entries)
        configure_path = f"/config/integrations/integration/{domain}"
        item = {**meta, "version": info.get("version"),
                "entry_count": len(entries),
                "open_path": meta.get("open_path") or configure_path,
                "configure_path": configure_path}
        if not installed:
            item.update(status="missing", status_label="Non installata",
                        action=None, detail="Non rilevata in Home Assistant.")
            missing.append(item)
            continue
        loaded_entries = [e for e in entries
                          if str(e.get("state", "")).lower().endswith("loaded")
                          and not e.get("disabled")]
        if entries and not loaded_entries:
            states = ", ".join(sorted({str(e.get("state") or "sconosciuto")
                                       for e in entries}))
            item.update(status="needs_configuration",
                        status_label="⚠ Da configurare", action="Configura",
                        detail=f"Configurazione presente ma non attiva ({states}).")
        elif entries or domain in configured:
            item.update(status="configured", status_label="✓ Configurata",
                        action="Apri", detail=meta["description"])
        elif meta["requires_config"]:
            item.update(status="needs_configuration",
                        status_label="⚠ Da configurare", action="Configura",
                        detail="Installata, ma non ancora configurata.")
        else:
            item.update(status="installed", status_label="Installata",
                        action="Apri", detail=meta["description"])
        # Aggiornamento disponibile: match per nome/dominio normalizzati.
        item["update_available"] = False
        item["latest_version"] = None
        for upd in updates:
            keys = {_norm(upd.get("entity_id")), _norm(upd.get("name")),
                    _norm(upd.get("title"))}
            if _norm(domain) in keys or _norm(meta["name"]) in keys or \
                    any(_norm(domain) and _norm(domain) in k for k in keys):
                if upd.get("latest_version") and \
                        upd.get("latest_version") != upd.get("installed_version"):
                    item["update_available"] = True
                    item["latest_version"] = upd["latest_version"]
                break
        items.append(item)
    needs = [i for i in items if i["status"] == "needs_configuration"]
    ok = [i for i in items if i["status"] in {"configured", "installed"}]
    categories = []
    for cat in HABIX_CATEGORIES:
        cat_items = [i for i in items if i["category"] == cat["key"]]
        if cat_items:
            categories.append({**cat, "items": cat_items,
                               "count": len(cat_items)})
    return {
        "categories": categories,
        "items": items,
        "missing": missing,
        "counts": {"installed": len(items), "needs_configuration": len(needs),
                   "ok": len(ok),
                   "updates": sum(1 for i in items if i["update_available"])},
    }


def automation_templates(modules: list[str], answers: dict[str, Any]) -> list[dict[str, Any]]:
    """Automazioni standard: categoria ed etichetta sempre con lo stesso nome."""
    notify = answers.get("notify_service") or "notify.notify"
    out: list[dict[str, Any]] = []
    if "sicurezza" in modules:
        out.append({
            "id": "jarvis_setup_allarme_casa_vuota",
            "alias": "Allarme - Ricorda attivazione quando casa è vuota",
            "description": "Creata da Habix Home Suite: casa vuota da 2 minuti e allarme disarmato.",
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
                                 "data": {"url": "/config/integrations/integration/fracarro_defender"}}}],
        })
    return out


def apply_guard(modules: list[str], detection: dict[str, Any],
                answers: dict[str, Any]) -> dict[str, Any]:
    """Blocca l'applicazione su una casa già configurata.

    Se tutte le integrazioni pubblicate dei moduli scelti sono già
    configurate, applicare non installa nulla di nuovo: potrebbe solo
    duplicare automazioni e riscrivere il gruppo notifiche. In quel caso serve una forzatura
    esplicita dell'amministratore (``force``), mai il percorso normale.
    """
    modules = [m for m in modules if m in MODULES]
    configured = set(detection.get("configured_domains") or [])
    published = [i for i in selected_integrations(modules) if i["published"]]
    already = [i["name"] for i in published if i["domain"] in configured]
    missing = [i["name"] for i in published if i["domain"] not in configured]
    blocked = bool(published) and not missing and bool(
        automation_templates(modules, answers)
        or answers.get("notify_recipients"))
    reasons: list[str] = []
    if blocked:
        reasons.append(
            "Tutte le integrazioni scelte sono già configurate: "
            + ", ".join(already) + ".")
        if automation_templates(modules, answers):
            reasons.append(
                "Applicare potrebbe duplicare automazioni standard già presenti.")
        if answers.get("notify_recipients"):
            reasons.append(
                "Applicare riscriverebbe i destinatari del gruppo notifiche.")
    return {"blocked": blocked, "reasons": reasons,
            "already_configured": already, "missing": missing,
            "new_dashboards": []}


def build_plan(modules: list[str], detection: dict[str, Any],
               answers: dict[str, Any]) -> dict[str, Any]:
    """Piano esplicito prima di applicare: installa/configura/manuale."""
    modules = [m for m in modules if m in MODULES]
    loaded = set(detection.get("loaded_components") or [])
    configured = set(detection.get("configured_domains") or [])
    steps: list[dict[str, Any]] = [{
        "kind": "backup", "title": "Snapshot di rollback",
        "detail": "Salva automazioni e opzioni attuali prima di modificare.",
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
    for auto in automation_templates(modules, answers):
        steps.append({"kind": "automation", "id": auto["id"], "title": auto["alias"],
                      "detail": f"Categoria ed etichetta: {auto['category']}.",
                      "status": "ready"})
    for module in modules:
        for note in MODULES[module].get("manual", []):
            steps.append({"kind": "manual", "title": MODULES[module]["name"],
                          "detail": note, "status": "manual"})
    steps.append({"kind": "health", "title": "Verifica finale",
                  "detail": "Health check moduli, notifiche e backup.",
                  "status": "ready"})
    return {"modules": modules, "steps": steps,
            "guard": apply_guard(modules, detection, answers),
            "dashboards": [],
            "automations": [a["id"] for a in automation_templates(modules, answers)]}


def health_check(modules: list[str], detection: dict[str, Any],
                 answers: dict[str, Any]) -> dict[str, Any]:
    """Verifica finale dichiarata: ok / da fare / manuale, niente invenzioni."""
    configured = set(detection.get("configured_domains") or [])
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
    if not isinstance(payload, dict) or payload.get("schema") not in {
            EXPORT_SCHEMA, LEGACY_EXPORT_SCHEMA}:
        raise ValueError(
            "Formato non riconosciuto: atteso habix-home-suite/1 "
            "(accettato anche il vecchio jarvis-setup/1).")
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
