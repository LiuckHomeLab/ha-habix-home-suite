"""Websocket admin-only Habix: rilevamento, piano, applica, rollback.

L'applicazione è conservativa: snapshot prima di modificare, dashboard
esistenti mai sovrascritte, integrazioni installate via Marketplace/Jarvis API
quando il ponte è disponibile, altrimenti passo manuale dichiarato.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import time
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .const import DOMAIN, STORE_KEY, STORE_VERSION
from .indici_config import (
    INDICI_DOMAIN,
    indici_view,
    merge_indici_options,
    validate_indici,
)
from .home_doctor_config import (
    HOME_DOCTOR_DOMAIN,
    home_doctor_view,
    merge_home_doctor_options,
    validate_home_doctor,
)
from .waste_config import (
    WASTE_DOMAIN,
    merge_waste_options,
    validate_waste,
    waste_view,
)
from .reminder_config import (
    REMINDER_DOMAIN,
    merge_reminder_options,
    reminder_view,
    validate_reminder,
)
from .suite_config import PAGES as SUITE_PAGES
from .suite_config import merge as suite_merge
from .suite_config import schema_for as suite_schema
from .suite_config import validate as suite_validate
from .suite_config import view as suite_view
from .logic import (
    HABIX_INTEGRATIONS,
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
)

_LOGGER = logging.getLogger(__name__)


def _store(hass: HomeAssistant) -> Store:
    return Store(hass, STORE_VERSION, STORE_KEY)


async def _detection(hass: HomeAssistant) -> dict[str, Any]:
    users = []
    try:
        for user in await hass.auth.async_get_users():
            if user.is_active and not user.system_generated:
                users.append({"id": user.id, "name": user.name,
                              "is_admin": bool(user.is_admin)})
    except Exception:  # noqa: BLE001
        _LOGGER.debug("Utenti non leggibili", exc_info=True)
    persons = [{"entity_id": s.entity_id, "name": s.attributes.get("friendly_name")}
               for s in hass.states.async_all("person")]
    notify = sorted(f"notify.{name}" for name in hass.services.async_services().get("notify", {}))
    dashboards: list[str] = []
    try:
        lovelace = hass.data.get("lovelace")
        dashboards = sorted((getattr(lovelace, "dashboards", {}) or {}).keys())
    except Exception:  # noqa: BLE001
        dashboards = []
    backup: dict[str, Any] = {}
    try:
        manager = hass.data.get("backup")
        backups = await manager.async_get_backups() if manager else []
        done = [b for b in backups if getattr(b, "completed", True)]
        if done:
            latest = max(done, key=lambda b: str(getattr(b, "date", "")))
            backup = {"last_success": str(getattr(latest, "date", "")),
                      "count": len(done)}
    except Exception:  # noqa: BLE001
        backup = {}
    integrations: dict[str, Any] = {}
    try:
        from homeassistant.loader import async_get_integration
    except Exception:  # noqa: BLE001
        async_get_integration = None  # type: ignore[assignment]
    for meta in HABIX_INTEGRATIONS:
        domain = meta["domain"]
        entries = [{
            "entry_id": e.entry_id,
            "title": e.title,
            "state": getattr(e.state, "value", str(e.state)),
            "disabled": bool(getattr(e, "disabled_by", None)),
        } for e in hass.config_entries.async_entries(domain)]
        version = None
        installed = domain in hass.config.components or bool(entries)
        if async_get_integration is not None:
            try:
                integration = await async_get_integration(hass, domain)
                installed = True
                version = getattr(integration, "version", None)
                if version is not None:
                    version = str(version)
            except Exception:  # noqa: BLE001 - non installata
                pass
        integrations[domain] = {"installed": installed, "version": version,
                                "entries": entries}
    updates = []
    for state in hass.states.async_all("update"):
        attrs = state.attributes
        updates.append({
            "entity_id": state.entity_id,
            "name": attrs.get("friendly_name"),
            "title": attrs.get("title"),
            "installed_version": attrs.get("installed_version"),
            "latest_version": attrs.get("latest_version"),
        })
    return {
        "integrations": integrations,
        "updates": updates,
        "ha_version": HA_VERSION,
        "location_name": hass.config.location_name,
        "users": users,
        "persons": persons,
        "notify_services": notify,
        "loaded_components": sorted(hass.config.components),
        "configured_domains": sorted({e.domain for e in hass.config_entries.async_entries()}),
        "dashboards": dashboards,
        "backup": backup,
        "todo_entities": sorted(s.entity_id for s in hass.states.async_all("todo")),
    }


async def _snapshot(hass: HomeAssistant) -> dict[str, Any]:
    """Snapshot per rollback: opzioni entry e dashboard esistenti."""
    options = {}
    for entry in hass.config_entries.async_entries():
        if entry.domain in {"jarvis_api", "fracarro_defender"}:
            options[entry.entry_id] = dict(entry.options)
    return {"created_dashboards": [], "dashboard_configs": {},
            "created_automations": [], "entry_options": options}


async def _ws_call(hass: HomeAssistant, connection, msg_type: str,
                   payload: dict[str, Any], timeout: float = 10) -> Any:
    """Chiama un handler websocket interno; None se non disponibile."""
    handlers = hass.data.get(websocket_api.DOMAIN, {})
    handler = handlers.get(msg_type) if isinstance(handlers, dict) else None
    # HA recente registra (handler, schema): estrai la callable.
    if isinstance(handler, (tuple, list)):
        handler = handler[0] if handler else None
    if not callable(handler):
        return None
    result: dict[str, Any] = {}
    done = asyncio.Event()

    class _Conn:
        def send_result(self, _id, res=None):
            result["result"] = res
            done.set()

        def send_error(self, _id, code, message):
            result["error"] = {"code": code, "message": message}
            done.set()

        def send_message(self, message):
            if isinstance(message, dict) and message.get("type") == "result":
                if message.get("success"):
                    result["result"] = message.get("result")
                else:
                    result["error"] = message.get("error") or {
                        "code": "error", "message": "Errore sconosciuto"}
                done.set()

        subscriptions: dict[str, Any] = {}
        user = connection.user

    # async_response registra un callback sincrono che schedula il task
    # e ritorna None: non va atteso, va attesa la risposta su _Conn.
    returned = handler(hass, _Conn(), {"id": 1, "type": msg_type, **payload})
    if inspect.isawaitable(returned):
        await returned
    if not done.is_set():
        try:
            await asyncio.wait_for(done.wait(), timeout=timeout)
        except TimeoutError:
            return {"error": {"code": "timeout",
                              "message": f"{msg_type} senza risposta"}}
    return result


async def _apply(hass: HomeAssistant, connection, modules, answers,
                 force: bool = False) -> dict[str, Any]:
    detection = await _detection(hass)
    guard = apply_guard(modules, detection, answers)
    if guard["blocked"] and not force:
        raise ValueError("Casa già configurata: " + " ".join(guard["reasons"]))
    plan = build_plan(modules, detection, answers)
    store = _store(hass)
    state = await store.async_load() or {}
    snapshot = await _snapshot(hass)
    results: list[dict[str, Any]] = []

    for step in plan["steps"]:
        kind = step["kind"]
        if kind == "integration" and step["status"] == "install":
            # Ponte Jarvis API se presente, altrimenti Marketplace diretto,
            # altrimenti passo manuale dichiarato (mai finto successo).
            res = await _ws_call(hass, connection, "marketplace/repositories/add",
                                 {"repository": step["repo"], "category": "integration"})
            if res and "error" not in res:
                results.append({**step, "outcome": "repository aggiunto: installare dal Marketplace e riavviare su conferma"})
            else:
                results.append({**step, "outcome": "manuale: aggiungere il repository dal Marketplace"})
        elif kind == "automation":
            auto = next(a for a in automation_templates(modules, answers)
                        if a["id"] == step["id"])
            res = await _ws_call(hass, connection, "config/automation/create",
                                 {"config": auto})
            if res and "error" not in res:
                snapshot["created_automations"].append(auto["id"])
                results.append({**step, "outcome": "creata"})
            else:
                results.append({**step, "outcome": "manuale: automazione generata, da creare dall'interfaccia"})
        elif kind == "notify":
            done = False
            for entry in hass.config_entries.async_entries("jarvis_api"):
                options = dict(entry.options)
                options.update({"notify_group_enabled": True,
                                "notify_group_name": answers.get("notify_group_name") or "famiglia",
                                "notify_group_services": list(answers.get("notify_recipients") or [])})
                hass.config_entries.async_update_entry(entry, options=options)
                done = True
            results.append({**step, "outcome": "configurata in Jarvis API" if done
                            else "manuale: installare/configurare Jarvis API"})
        else:
            results.append({**step, "outcome": step["status"]})

    state.update({"modules": modules, "answers": sanitize(answers),
                  "snapshot": snapshot})
    await store.async_save(state)
    return {"plan": plan, "results": results,
            "health": health_check(modules, await _detection(hass), answers)}


# ----------------------------------------------------------------------
# Backup configurazioni + centro aggiornamenti (fasi 1-2, 23/12/2026)
# ----------------------------------------------------------------------

# Store delle integrazioni Habix lette senza dipendenze rigide: se
# l'integrazione non è configurata la sezione è dichiarata assente.
_EXTERNAL_STORES = {
    "shortcuts": ("habix_shortcuts", 1, "habix_shortcuts"),
    "reminder": ("reminder_hub", 1, "reminder_hub.data"),
    "smart_basket": ("smart_basket", 1, "smart_basket.data"),
}


async def _collect_sections(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    """Sezioni backup dallo stato attuale (anche base per l'anteprima)."""
    from .backup_updates import EXCLUDED_DOMAINS

    sections: dict[str, dict[str, Any]] = {}
    state = await _store(hass).async_load() or {}
    sections["suite"] = {
        "available": True,
        "data": {"modules": state.get("modules") or [],
                 "answers": state.get("answers") or {}},
    }
    entries = []
    for meta in HABIX_INTEGRATIONS:
        domain = meta["domain"]
        if domain in EXCLUDED_DOMAINS or domain == "serit_rifiuti":
            continue
        for entry in hass.config_entries.async_entries(domain):
            entries.append({"domain": domain, "name": meta["name"],
                            "title": entry.title,
                            "options": dict(entry.options)})
    sections["entry_options"] = {
        "available": bool(entries),
        "data": {"entries": entries},
        "note": "" if entries else "Nessuna integrazione Habix configurata.",
    }
    waste_entries = [{
        "domain": "serit_rifiuti", "name": "Waste Collection Calendar",
        "title": entry.title, "options": dict(entry.options),
    } for entry in hass.config_entries.async_entries("serit_rifiuti")]
    sections["waste"] = {
        "available": bool(waste_entries),
        "data": {"entries": waste_entries},
        "note": "" if waste_entries else
                "Waste Collection Calendar non configurata.",
    }
    for key, (domain, version, store_key) in _EXTERNAL_STORES.items():
        configured = bool(hass.config_entries.async_entries(domain))
        data: dict[str, Any] = {}
        note = ""
        if configured:
            try:
                raw = await Store(hass, version, store_key).async_load() or {}
            except Exception:  # noqa: BLE001 - sezione dichiarata illeggibile
                _LOGGER.exception("Store %s non leggibile per il backup", domain)
                raw, note = {}, "Dati non leggibili: sezione esclusa."
                configured = False
            if key == "shortcuts":
                data = {"shortcuts": raw.get("shortcuts") or {}}
            elif key == "reminder":
                data = {"reminders": raw.get("reminders") or {},
                        "recipient_visibility":
                            raw.get("recipient_visibility") or {},
                        "recipient_users": raw.get("recipient_users") or {}}
            elif key == "smart_basket":
                # Carte fedeltà mai esportate (numeri carta); storico
                # acquisti escluso: non è configurazione.
                data = {"associations": raw.get("associations") or {},
                        "barcodes": raw.get("barcodes") or {}}
        sections[key] = {
            "available": configured, "data": data,
            "note": note or ("" if configured else
                             "Integrazione non configurata su questa casa."),
        }
    return sections


def _match_entry(hass: HomeAssistant, item: dict[str, Any]):
    entries = hass.config_entries.async_entries(item.get("domain") or "")
    for entry in entries:
        if entry.title == item.get("title"):
            return entry
    return entries[0] if len(entries) == 1 else None


async def _restore_sections(hass: HomeAssistant, connection,
                            payload: dict[str, Any],
                            selected: list[str]) -> dict[str, Any]:
    """Ripristino selettivo: unione, mai eliminazione, esiti per sezione."""
    from .backup_updates import (
        SECTION_META, merge_by_id, merge_entry_options, validate_backup)

    backup = validate_backup(payload)
    results: list[dict[str, Any]] = []
    for key in selected:
        section = backup["sections"].get(key)
        if section is None or key not in SECTION_META:
            results.append({"key": key, "ok": False,
                            "detail": "Sezione non presente nel backup."})
            continue
        data = section["data"]
        try:
            if key == "suite":
                store = _store(hass)
                state = await store.async_load() or {}
                state["modules"] = [m for m in data.get("modules") or []
                                    if m in MODULES]
                state["answers"] = sanitize(data.get("answers") or {})
                await store.async_save(state)
                detail = "Moduli e risposte del setup ripristinati."
            elif key in ("entry_options", "waste"):
                done, skipped = [], []
                for item in data.get("entries") or []:
                    entry = _match_entry(hass, item)
                    if entry is None:
                        skipped.append(item.get("name") or item.get("domain"))
                        continue
                    hass.config_entries.async_update_entry(
                        entry, options=merge_entry_options(
                            dict(entry.options), item.get("options") or {}))
                    done.append(item.get("name") or item.get("domain"))
                detail = ("Opzioni aggiornate: " + (", ".join(done) or "nessuna")
                          + (". Saltate (nessuna configurazione "
                             "corrispondente): " + ", ".join(skipped)
                             if skipped else "")
                          + ". Chiavi nascoste e segreti esistenti preservati.")
            elif key in ("shortcuts", "reminder"):
                domain, version, store_key = _EXTERNAL_STORES[key]
                if not hass.config_entries.async_entries(domain):
                    raise ValueError("Integrazione non configurata su "
                                     "questa casa.")
                store = Store(hass, version, store_key)
                raw = await store.async_load() or {}
                if key == "shortcuts":
                    merged, new, updated = merge_by_id(
                        raw.get("shortcuts") or {}, data.get("shortcuts") or {})
                    await store.async_save(
                        {"shortcuts": merged, "runs": raw.get("runs") or []})
                else:
                    merged, new, updated = merge_by_id(
                        raw.get("reminders") or {}, data.get("reminders") or {})
                    await store.async_save({
                        **raw, "reminders": merged,
                        "recipient_visibility":
                            data.get("recipient_visibility")
                            or raw.get("recipient_visibility") or {},
                        "recipient_users":
                            data.get("recipient_users")
                            or raw.get("recipient_users") or {},
                    })
                # Ricarica l'integrazione perché rilegga lo Store:
                # nessun riavvio di Home Assistant.
                for entry in hass.config_entries.async_entries(domain):
                    await hass.config_entries.async_reload(entry.entry_id)
                detail = (f"{new} nuovi, {updated} aggiornati; quelli "
                          "presenti solo qui restano intatti.")
            elif key == "smart_basket":
                if not hass.config_entries.async_entries("smart_basket"):
                    raise ValueError("Smart Basket non configurata su "
                                     "questa casa.")
                ok = failed = 0
                for record in (data.get("associations") or {}).values():
                    if not isinstance(record, dict):
                        failed += 1
                        continue
                    res = await _ws_call(
                        hass, connection,
                        "smart_basket/shopping_associations/set", dict(record))
                    if res and "error" not in res:
                        ok += 1
                    else:
                        failed += 1
                for code, record in (data.get("barcodes") or {}).items():
                    name = (record or {}).get("name") \
                        if isinstance(record, dict) else None
                    res = await _ws_call(
                        hass, connection, "smart_basket/shopping_barcode/set",
                        {"code": code, "name": name})
                    if res and "error" not in res:
                        ok += 1
                    else:
                        failed += 1
                detail = (f"{ok} voci ripristinate"
                          + (f", {failed} non accettate da Smart Basket"
                             if failed else "")
                          + ". Carte fedeltà da reinserire a mano.")
            else:  # pragma: no cover
                detail = "Sezione non ripristinabile automaticamente."
            results.append({"key": key, "ok": True, "detail": detail})
        except Exception as err:  # noqa: BLE001 - esito dichiarato, si continua
            _LOGGER.exception("Ripristino sezione %s fallito", key)
            results.append({"key": key, "ok": False,
                            "detail": f"Non ripristinata: {err}"})
    return {"results": results}


_UPDATES_REFRESH_SECONDS = 300


async def _refresh_suite_marketplace(
        hass: HomeAssistant, connection,
        catalog: list[dict[str, Any]],
        force: bool = False) -> dict[str, Any]:
    """Ricontrolla i repository Habix prima di leggere gli update.

    Le entità ``update`` riflettono la cache Marketplace: senza questo
    refresh una release appena pubblicata resta invisibile nel Centro
    aggiornamenti finché Marketplace non ricontrolla da solo. Solo
    repository della suite, in parallelo limitato, errori dichiarati
    ma non bloccanti; throttle di 5 minuti salvo controllo forzato.
    """
    from .backup_updates import marketplace_refresh_targets

    state = hass.data.setdefault(DOMAIN, {})
    lock = state.setdefault("updates_refresh_lock", asyncio.Lock())
    async with lock:
        now = time.monotonic()
        last = float(state.get("updates_refresh_at") or 0)
        if not force and last and now - last < _UPDATES_REFRESH_SECONDS:
            return {"attempted": 0, "refreshed": 0, "failed": 0,
                    "throttled": True}
        # Segna il tentativo subito: aperture ravvicinate del pannello
        # non devono martellare GitHub anche se un refresh fallisce.
        state["updates_refresh_at"] = now
        res = await _ws_call(hass, connection,
                             "marketplace/repositories/list", {},
                             timeout=30)
        repositories = (res or {}).get("result") \
            if isinstance(res, dict) else None
        if not isinstance(repositories, list):
            _LOGGER.debug("Elenco Marketplace non leggibile: %s", res)
            return {"attempted": 0, "refreshed": 0, "failed": 1,
                    "throttled": False}
        try:
            targets = marketplace_refresh_targets(repositories, catalog)
        except ValueError as err:
            _LOGGER.warning("Refresh aggiornamenti Habix: %s", err)
            return {"attempted": 0, "refreshed": 0, "failed": 1,
                    "throttled": False}
        semaphore = asyncio.Semaphore(4)

        async def refresh_one(target: dict[str, str]) -> bool:
            async with semaphore:
                result = await _ws_call(
                    hass, connection, "marketplace/repository/refresh",
                    {"repository": target["repository_id"]}, timeout=30)
            ok = isinstance(result, dict) and "error" not in result
            if not ok:
                _LOGGER.debug("Refresh Marketplace %s non riuscito: %s",
                              target["repo"], result)
            return ok

        outcomes = await asyncio.gather(
            *(refresh_one(t) for t in targets), return_exceptions=True)
        refreshed = sum(1 for outcome in outcomes if outcome is True)
        return {"attempted": len(targets), "refreshed": refreshed,
                "failed": len(targets) - refreshed, "throttled": False}


async def _updates_payload(hass: HomeAssistant, connection,
                           refresh: bool = False,
                           force_refresh: bool = False) -> dict[str, Any]:
    from .backup_updates import aggregate_updates
    from .const import VERSION as SUITE_VERSION
    from .logic import HABIX_INTEGRATIONS as _catalog

    catalog = [{"domain": "jarvis_setup", "name": "Habix Home Suite",
                "repo": "LiuckHomeLab/ha-habix-home-suite"}, *_catalog]
    refresh_info = None
    if refresh or force_refresh:
        refresh_info = await _refresh_suite_marketplace(
            hass, connection, catalog, force=force_refresh)
    platform: dict[str, tuple[str | None, str | None]] = {}
    try:
        from homeassistant.helpers import entity_registry as er
        registry = er.async_get(hass)
        for entity_id, entry in registry.entities.items():
            if entity_id.startswith("update."):
                platform[entity_id] = (entry.platform, entry.device_id)
    except Exception:  # noqa: BLE001 - classificazione ridotta, dichiarata
        _LOGGER.debug("Registro entità non leggibile", exc_info=True)
    states = []
    for state in hass.states.async_all("update"):
        plat, device_id = platform.get(state.entity_id, (None, None))
        states.append({"entity_id": state.entity_id, "state": state.state,
                       "platform": plat, "device_id": device_id,
                       "attributes": dict(state.attributes)})
    detection = dict((await _detection(hass))["integrations"])
    detection["jarvis_setup"] = {"installed": True,
                                 "version": SUITE_VERSION}
    app_info = None
    res = await _ws_call(hass, connection, "habix_confirm/status", {})
    if res and "error" not in res:
        result = res.get("result") or {}
        app_info = {
            "available_version": result.get("app_version"),
            "apk_url": result.get("apk_url"),
            "devices": [{
                "name": d.get("device_name") or d.get("name"),
                "user_name": result.get("user_name"),
                # Habix Confirm espone la versione dichiarata
                # all'abbinamento dentro auth_capabilities.
                "app_version": d.get("app_version") or
                (d.get("auth_capabilities") or {}).get("app_version"),
            } for d in result.get("devices") or []],
        }
    payload = aggregate_updates(states, catalog, detection,
                                app_info, HA_VERSION)
    if refresh_info is not None:
        payload["refresh"] = refresh_info
    return payload



async def _install_missing_suite_app(hass: HomeAssistant, connection,
                                     domain: str) -> dict[str, Any]:
    """Installa una sola app suite mancante dal Marketplace.

    Solo catalogo Habix, solo se davvero non rilevata: aggiunge il
    repository se assente, lo aggiorna e installa senza parametro
    version e con confirm_replace_built_in=False. Nessun riavvio.
    """
    from .backup_updates import find_marketplace_repository
    from .logic import HABIX_INTEGRATIONS as _catalog

    meta = next((m for m in _catalog if m["domain"] == domain), None)
    if meta is None or not meta.get("repo"):
        raise ValueError("Non è un'app della suite Habix installabile da qui.")
    detection = (await _detection(hass))["integrations"].get(domain) or {}
    if detection.get("installed"):
        raise ValueError(f"{meta['name']} risulta già installata.")

    async def marketplace(command: str, payload: dict[str, Any],
                          timeout: float = 120) -> Any:
        res = await _ws_call(hass, connection, command, payload,
                             timeout=timeout)
        if res is None:
            raise ValueError("Marketplace non disponibile su questa "
                             "Home Assistant.")
        if isinstance(res, dict) and "error" in res:
            error = res["error"] or {}
            raise ValueError("Marketplace: " + str(
                error.get("message") or error.get("code") or error))
        return (res or {}).get("result") if isinstance(res, dict) else res

    repositories = await marketplace("marketplace/repositories/list", {})
    repo = find_marketplace_repository(
        repositories if isinstance(repositories, list) else [], meta["repo"])
    if repo is None:
        await marketplace("marketplace/repositories/add",
                          {"repository": meta["repo"],
                           "category": "integration"})
        repositories = await marketplace("marketplace/repositories/list", {})
        repo = find_marketplace_repository(
            repositories if isinstance(repositories, list) else [],
            meta["repo"])
    if repo is None:
        raise ValueError(f"Repository {meta['repo']} non trovato nel "
                         "Marketplace dopo l'aggiunta.")
    repository_id = str(repo["id"])
    if repo.get("installed"):
        return {"domain": domain, "name": meta["name"], "ok": True,
                "detail": "Già installata dal Marketplace: se non compare "
                          "ancora, serve il riavvio separato qui sotto."}
    # Refresh best-effort: noto che può andare in timeout pur avendo
    # aggiornato; l'installazione resta la verifica vera, con errore
    # visibile se fallisce.
    try:
        await marketplace("marketplace/repository/refresh",
                          {"repository": repository_id}, timeout=60)
    except Exception:  # noqa: BLE001 - dichiarato nei log, si installa
        _LOGGER.debug("Refresh Marketplace %s non confermato",
                      meta["repo"], exc_info=True)
    await marketplace("marketplace/repository/install", {
        "repository": repository_id,
        "confirm_replace_built_in": False,
    }, timeout=600)
    return {"domain": domain, "name": meta["name"], "ok": True,
            "detail": "Installata dal Marketplace. Riavvio separato, "
                      "solo se lo confermi qui sotto; poi configurala "
                      "dalla sua pagina Habix."}


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    @websocket_api.require_admin
    @websocket_api.websocket_command({vol.Required("type"): "jarvis_setup/state"})
    @websocket_api.async_response
    async def ws_state(hass, connection, msg):
        state = await _store(hass).async_load() or {}
        detection = await _detection(hass)
        connection.send_result(msg["id"], {
            "modules": MODULES, "detection": detection,
            "habix": habix_overview(detection),
            "saved": {"modules": state.get("modules") or [],
                      "answers": state.get("answers") or {}},
            "has_snapshot": bool(state.get("snapshot")),
        })

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/plan",
        vol.Required("modules"): [str],
        vol.Optional("answers", default=dict): dict,
    })
    @websocket_api.async_response
    async def ws_plan(hass, connection, msg):
        detection = await _detection(hass)
        connection.send_result(msg["id"], {
            "plan": build_plan(msg["modules"], detection, msg["answers"]),
            "health": health_check(msg["modules"], detection, msg["answers"]),
        })

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/apply",
        vol.Required("modules"): [str],
        vol.Optional("answers", default=dict): dict,
        vol.Required("confirm"): bool,
        vol.Optional("force", default=False): bool,
    })
    @websocket_api.async_response
    async def ws_apply(hass, connection, msg):
        if not msg["confirm"]:
            connection.send_error(msg["id"], "not_confirmed",
                                  "Applicazione non confermata.")
            return
        try:
            result = await _apply(hass, connection, msg["modules"],
                                  msg["answers"], force=msg["force"])
        except ValueError as err:
            connection.send_error(msg["id"], "already_configured", str(err))
            return
        connection.send_result(msg["id"], result)

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/export",
        vol.Required("modules"): [str],
        vol.Optional("answers", default=dict): dict,
    })
    @websocket_api.async_response
    async def ws_export(hass, connection, msg):
        connection.send_result(msg["id"], export_config(msg["modules"], msg["answers"]))

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/import",
        vol.Required("payload"): dict,
    })
    @websocket_api.async_response
    async def ws_import(hass, connection, msg):
        try:
            connection.send_result(msg["id"], import_config(msg["payload"]))
        except ValueError as err:
            connection.send_error(msg["id"], "invalid", str(err))

    @websocket_api.require_admin
    @websocket_api.websocket_command({vol.Required("type"): "jarvis_setup/rollback"})
    @websocket_api.async_response
    async def ws_rollback(hass, connection, msg):
        store = _store(hass)
        state = await store.async_load() or {}
        snapshot = state.get("snapshot") or {}
        done = []
        for action in rollback_plan(snapshot):
            if action["kind"] == "delete_dashboard":
                res = await _ws_call(hass, connection, "lovelace/dashboards/delete",
                                     {"dashboard_id": action["url_path"]})
                done.append({**action, "outcome": "eliminata" if res and "error" not in res else "manuale"})
            elif action["kind"] == "restore_options":
                for entry in hass.config_entries.async_entries():
                    if entry.entry_id == action["entry_id"]:
                        hass.config_entries.async_update_entry(
                            entry, options=action["options"])
                done.append({**action, "outcome": "opzioni ripristinate"})
            else:
                done.append({**action, "outcome": "manuale"})
        state.pop("snapshot", None)
        await store.async_save(state)
        connection.send_result(msg["id"], {"actions": done})


    def _waste_entry(entry_id):
        entries = hass.config_entries.async_entries(WASTE_DOMAIN)
        if entry_id:
            return next((e for e in entries if e.entry_id == entry_id), None)
        return entries[0] if entries else None

    def _notify_options():
        # Solo destinatari veri e leggibili: niente citofono, assistenti
        # vocali o servizi tecnici; mai entity_id grezzi come nome.
        technical = ("doorbell", "google_assistant", "persistent_notification",
                     "send_message")
        def pretty(entity_id, friendly=None):
            if friendly and not friendly.startswith("notify."):
                return friendly
            slug = entity_id.split(".", 1)[-1]
            slug = slug.removeprefix("mobile_app_")
            words = [w for w in slug.split("_") if w and not w.isalnum()
                     or w.isalpha()]
            return " ".join(words).capitalize() or entity_id
        notify = []
        for state in hass.states.async_all("notify"):
            friendly = state.attributes.get("friendly_name")
            hay = f"{state.entity_id} {friendly or ''}".lower()
            if any(x in hay for x in technical):
                continue
            notify.append({"entity_id": state.entity_id,
                           "name": pretty(state.entity_id, friendly)})
        # Servizi notify senza entità (gruppi) restano scegliibili se
        # sono gruppi/telefoni, non servizi tecnici.
        known = {n["entity_id"] for n in notify}
        for name in hass.services.async_services().get("notify", {}):
            eid = f"notify.{name}"
            if eid in known or any(x in name for x in technical):
                continue
            if name.startswith("mobile_app_") or "_" not in name:
                notify.append({"entity_id": eid, "name": pretty(eid)})
        # Dedup per nome leggibile (entità e servizio dello stesso telefono).
        seen, out = set(), []
        for n in sorted(notify, key=lambda n: n["name"].lower()):
            if n["name"].lower() in seen:
                continue
            seen.add(n["name"].lower()); out.append(n)
        return out

    def _waste_payload(entry):
        entries = hass.config_entries.async_entries(WASTE_DOMAIN)
        notify = _notify_options()
        view = waste_view(dict(entry.options), dict(entry.data)) if entry else {}
        # Prossima raccolta dal sensore Waste, se presente.
        for state in hass.states.async_all("sensor"):
            attrs = state.attributes
            if attrs.get("comune") and attrs.get("prossime_raccolte") is not None:
                view["prossima"] = state.state
                view["calendario_fino_a"] = attrs.get("calendario_fino_a")
                break
        return {"entry_id": entry.entry_id if entry else None,
                "title": entry.title if entry else None,
                "entries": [{"entry_id": e.entry_id, "title": e.title} for e in entries],
                "config": view,
                "notify_options": notify}

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/waste/get",
        vol.Optional("entry_id"): str,
    })
    @websocket_api.async_response
    async def ws_waste_get(hass, connection, msg):
        entry = _waste_entry(msg.get("entry_id"))
        if entry is None:
            connection.send_error(msg["id"], "not_found",
                                  "Waste Collection Calendar non configurata.")
            return
        connection.send_result(msg["id"], _waste_payload(entry))

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/waste/save",
        vol.Optional("entry_id"): str,
        vol.Required("values"): dict,
    })
    @websocket_api.async_response
    async def ws_waste_save(hass, connection, msg):
        entry = _waste_entry(msg.get("entry_id"))
        if entry is None:
            connection.send_error(msg["id"], "not_found",
                                  "Waste Collection Calendar non configurata.")
            return
        clean, error = validate_waste(msg["values"])
        if error:
            connection.send_error(msg["id"], "invalid", error)
            return
        # Solo le chiavi mostrate cambiano: calendario/zona/PDF e ogni
        # altra chiave esistente restano preservate. L'update listener
        # Waste ricarica l'integrazione.
        hass.config_entries.async_update_entry(
            entry, options=merge_waste_options(dict(entry.options), clean))
        connection.send_result(msg["id"], {**_waste_payload(entry), "saved": True})


    def _home_doctor_entry(entry_id):
        entries = hass.config_entries.async_entries(HOME_DOCTOR_DOMAIN)
        if entry_id:
            return next((e for e in entries if e.entry_id == entry_id), None)
        return entries[0] if entries else None

    def _home_doctor_payload(entry):
        def options(domain=None):
            states = hass.states.async_all(domain) if domain else hass.states.async_all()
            return sorted(
                ({"entity_id": st.entity_id,
                  "name": st.attributes.get("friendly_name") or st.entity_id}
                 for st in states),
                key=lambda n: n["name"].lower())
        return {"entry_id": entry.entry_id if entry else None,
                "title": entry.title if entry else None,
                "config": home_doctor_view(dict(entry.options), dict(entry.data)) if entry else {},
                "notify_options": _notify_options(),
                "sensor_options": options("sensor"),
                "entity_options": options()}

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/home_doctor/get",
        vol.Optional("entry_id"): str,
    })
    @websocket_api.async_response
    async def ws_home_doctor_get(hass, connection, msg):
        entry = _home_doctor_entry(msg.get("entry_id"))
        if entry is None:
            connection.send_error(msg["id"], "not_found",
                                  "Home Doctor non configurata.")
            return
        connection.send_result(msg["id"], _home_doctor_payload(entry))

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/home_doctor/save",
        vol.Optional("entry_id"): str,
        vol.Required("values"): dict,
    })
    @websocket_api.async_response
    async def ws_home_doctor_save(hass, connection, msg):
        entry = _home_doctor_entry(msg.get("entry_id"))
        if entry is None:
            connection.send_error(msg["id"], "not_found",
                                  "Home Doctor non configurata.")
            return
        clean, error = validate_home_doctor(msg["values"])
        if error:
            connection.send_error(msg["id"], "invalid", error)
            return
        # Solo le chiavi mostrate cambiano; l'update listener Home
        # Doctor ricarica l'integrazione, senza riavvio.
        hass.config_entries.async_update_entry(
            entry, options=merge_home_doctor_options(dict(entry.options), clean))
        connection.send_result(
            msg["id"], {**_home_doctor_payload(entry), "saved": True})


    def _indici_entry(entry_id):
        entries = hass.config_entries.async_entries(INDICI_DOMAIN)
        if entry_id:
            return next((e for e in entries if e.entry_id == entry_id), None)
        return entries[0] if entries else None

    def _indici_payload(entry):
        sensors = sorted(
            ({"entity_id": st.entity_id,
              "name": st.attributes.get("friendly_name") or st.entity_id}
             for st in hass.states.async_all("sensor")),
            key=lambda n: n["name"].lower())
        return {"entry_id": entry.entry_id if entry else None,
                "title": entry.title if entry else None,
                "config": indici_view(dict(entry.options), dict(entry.data)) if entry else {},
                "notify_options": _notify_options(),
                "sensor_options": sensors}

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/indici/get",
        vol.Optional("entry_id"): str,
    })
    @websocket_api.async_response
    async def ws_indici_get(hass, connection, msg):
        entry = _indici_entry(msg.get("entry_id"))
        if entry is None:
            connection.send_error(msg["id"], "not_found",
                                  "Indici Energia non configurata.")
            return
        connection.send_result(msg["id"], _indici_payload(entry))

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/indici/save",
        vol.Optional("entry_id"): str,
        vol.Required("values"): dict,
    })
    @websocket_api.async_response
    async def ws_indici_save(hass, connection, msg):
        entry = _indici_entry(msg.get("entry_id"))
        if entry is None:
            connection.send_error(msg["id"], "not_found",
                                  "Indici Energia non configurata.")
            return
        clean, error = validate_indici(msg["values"])
        if error:
            connection.send_error(msg["id"], "invalid", error)
            return
        # Solo le chiavi mostrate cambiano; i campi svuotati restano
        # None esplicito e l'update listener Indici ricarica senza riavvio.
        hass.config_entries.async_update_entry(
            entry, options=merge_indici_options(dict(entry.options), clean))
        connection.send_result(
            msg["id"], {**_indici_payload(entry), "saved": True})


    def _reminder_entry(entry_id):
        entries = hass.config_entries.async_entries(REMINDER_DOMAIN)
        if entry_id:
            return next((e for e in entries if e.entry_id == entry_id), None)
        return entries[0] if entries else None

    async def _reminder_payload(connection, entry):
        # Catalogo destinatari dal comando di Reminder Hub: telefoni
        # riconosciuti, gruppo Famiglia letto automaticamente, avanzati.
        res = await _ws_call(hass, connection, "reminder_hub/list", {})
        catalog = []
        if res and "error" not in res:
            catalog = (res.get("result") or {}).get("notify_services") or []
        recipients = [{
            "id": item.get("id"),
            "name": item.get("name") or item.get("id"),
            "kind": item.get("kind"),
            "automatic": bool(item.get("automatic")),
            "member_source": item.get("member_source"),
            "people": [p.get("name") for p in item.get("people") or []],
            "visible_in_creation": bool(item.get("visible_in_creation")),
            "advanced": bool(item.get("advanced")),
            "available": bool(item.get("available")),
        } for item in catalog if item.get("id")]
        return {"entry_id": entry.entry_id if entry else None,
                "title": entry.title if entry else None,
                "config": reminder_view(dict(entry.options), dict(entry.data)) if entry else {},
                "recipients": recipients}

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/reminder/get",
        vol.Optional("entry_id"): str,
    })
    @websocket_api.async_response
    async def ws_reminder_get(hass, connection, msg):
        entry = _reminder_entry(msg.get("entry_id"))
        if entry is None:
            connection.send_error(msg["id"], "not_found",
                                  "Reminder Hub non configurata.")
            return
        connection.send_result(msg["id"], await _reminder_payload(connection, entry))

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/reminder/save",
        vol.Optional("entry_id"): str,
        vol.Required("values"): dict,
    })
    @websocket_api.async_response
    async def ws_reminder_save(hass, connection, msg):
        entry = _reminder_entry(msg.get("entry_id"))
        if entry is None:
            connection.send_error(msg["id"], "not_found",
                                  "Reminder Hub non configurata.")
            return
        clean, error = validate_reminder(msg["values"])
        if error:
            connection.send_error(msg["id"], "invalid", error)
            return
        # Visibilità destinatari: solo cambiamenti reali, tramite il
        # comando di Reminder Hub (admin verificato anche lì).
        payload = await _reminder_payload(connection, entry)
        current = {r["id"]: r["visible_in_creation"]
                   for r in payload["recipients"] if not r["advanced"]}
        for service, visible in clean["recipient_visibility"].items():
            if service not in current or current[service] == visible:
                continue
            res = await _ws_call(
                hass, connection, "reminder_hub/recipient_visibility",
                {"service": service, "visible": visible})
            if not res or "error" in res:
                message = ((res or {}).get("error") or {}).get(
                    "message", "visibilità destinatario non salvata")
                connection.send_error(msg["id"], "invalid", message)
                return
        # Finestra recupero nelle opzioni, altre chiavi preservate;
        # l'update listener Reminder Hub ricarica senza riavvio.
        hass.config_entries.async_update_entry(
            entry, options=merge_reminder_options(dict(entry.options), clean))
        connection.send_result(
            msg["id"], {**await _reminder_payload(connection, entry),
                        "saved": True})

    # --- Pagine Habix restanti (schema dichiarativo, suite_config) ---
    def _suite_entries(page):
        return hass.config_entries.async_entries(SUITE_PAGES[page]["domain"])

    def _suite_entry(page, entry_id):
        entries = _suite_entries(page)
        if entry_id:
            return next((e for e in entries if e.entry_id == entry_id), None)
        if page == "appliance":
            # Prima Casa se esiste, altrimenti prima entry.
            for e in entries:
                kind = {**e.data, **e.options}.get("entry_kind")
                if kind == "home":
                    return e
        return entries[0] if entries else None

    def _suite_kind(entry):
        return {**entry.data, **entry.options}.get("entry_kind") or "appliance"

    async def _suite_users():
        users = []
        try:
            for user in await hass.auth.async_get_users():
                if user.is_active and not user.system_generated:
                    users.append({"id": user.id, "name": user.name or user.id,
                                  "is_admin": bool(user.is_admin)})
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Utenti non leggibili", exc_info=True)
        return users

    def _entity_options():
        options = {}
        for state in hass.states.async_all():
            domain = state.entity_id.split(".")[0]
            options.setdefault(domain, []).append({
                "entity_id": state.entity_id,
                "name": state.attributes.get("friendly_name") or state.entity_id,
            })
        for items in options.values():
            items.sort(key=lambda n: n["name"].lower())
        return options

    def _smart_seed():
        """Config card Smart Basket dalle plance (migrazione in Habix).

        Solo se le opzioni integrazione sono vuote: i valori oggi nella
        card diventano il punto di partenza della pagina, senza perderli.
        """
        found = []

        def walk(node):
            if found:
                return
            if isinstance(node, dict):
                if node.get("type") in ("custom:smart-basket-card",
                                        "custom:jarvis-shopping-card"):
                    found.append({k: v for k, v in node.items()
                                  if k != "type"})
                    return
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        try:
            lovelace = hass.data.get("lovelace")
            dashboards = getattr(lovelace, "dashboards", {}) or {}
            for dashboard in dashboards.values():
                config = getattr(dashboard, "config", None)
                if isinstance(config, dict):
                    walk(config)
                if found:
                    break
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Seed Smart Basket non letto", exc_info=True)
        return found[0] if found else {}

    def _water_master_entity(entry):
        """Switch generale Water: il valore vero vive nello Store
        dell'integrazione, non in config (master_enabled in config è
        solo il default iniziale e viene sovrascritto allo startup)."""
        try:
            from homeassistant.helpers import entity_registry as er
            registry = er.async_get(hass)
            entity_id = registry.async_get_entity_id(
                "switch", "giardino", "giardino_irrigazione_automatica")
            if entity_id:
                return entity_id
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Switch master Water non trovato", exc_info=True)
        return None

    def _water_master_state(entry):
        entity_id = _water_master_entity(entry)
        state = hass.states.get(entity_id) if entity_id else None
        if state is not None and state.state in ("on", "off"):
            return state.state == "on"
        cfg = {**entry.data, **entry.options}
        return bool(cfg.get("master_enabled", True))

    def _suite_config(page, entry, seed, users):
        kind = _suite_kind(entry) if page == "appliance" else None
        config = suite_view(
            page, dict(entry.data), dict(entry.options), seed=seed,
            kind=kind, admin_ids=[u["id"] for u in users if u["is_admin"]])
        if page == "water":
            config["master_enabled"] = _water_master_state(entry)
        return config

    async def _suite_payload(page, entry):
        users = await _suite_users()
        kind = _suite_kind(entry) if page == "appliance" else None
        seed = _smart_seed() if page == "smart_basket" and not entry.options else None
        entries = []
        for e in _suite_entries(page):
            e_kind = _suite_kind(e) if page == "appliance" else None
            merged = {**e.data, **e.options}
            entries.append({
                "entry_id": e.entry_id, "title": e.title, "kind": e_kind,
                "name": merged.get("name") or e.title,
                "appliance_type": merged.get("appliance_type"),
            })
        summary = []
        if page == "smart_basket":
            summary = ["✓ Lista collegata", "Catalogo e carte fedeltà attivi"]
        elif page == "fracarro":
            summary = ["✓ Centrale collegata", "Codice mai mostrato"]
        elif page == "caleffi":
            summary = ["✓ Zone collegate"]
        elif page == "water":
            cfg = {**entry.data, **entry.options}
            summary = [f"✓ {len(cfg.get('zones') or [])} zone · "
                       f"{len(cfg.get('schedules') or [])} orari",
                       "Generale acceso" if _water_master_state(entry)
                       else "Generale spento"]
        elif page == "appliance":
            count = sum(1 for e in entries if e["kind"] != "home")
            summary = [f"✓ {count} elettrodomestici seguiti",
                       "Pausa, non arresto"]
        elif page == "insights":
            cfg = {**entry.data, **entry.options}
            zones = len(cfg.get("climate_zones") or [])
            pumps = len(cfg.get("heat_pumps") or [])
            summary = [
                f"✓ {zones} zone · {pumps} pompe di calore"
                if zones or pumps else
                "⚠ Nessuna sorgente Clima scelta",
                "Tariffe luce/gas da completare"
                if not (cfg.get("prezzo_luce") or cfg.get("spread_luce")
                        or cfg.get("prezzo_gas") or cfg.get("spread_gas"))
                else "✓ Tariffe impostate",
            ]
        return {
            "page": page, "entry_id": entry.entry_id, "title": entry.title,
            "kind": kind, "entries": entries, "summary": summary,
            "meta": SUITE_PAGES[page],
            "schema": suite_schema(page, kind),
            "config": _suite_config(page, entry, seed, users),
            "notify_options": _notify_options(),
            "entity_options": _entity_options(),
            "users": users,
        }

    def _suite_handlers(page):
        @websocket_api.require_admin
        @websocket_api.websocket_command({
            vol.Required("type"): f"jarvis_setup/{page}/get",
            vol.Optional("entry_id"): str,
        })
        @websocket_api.async_response
        async def ws_get(hass, connection, msg, _page=page):
            entry = _suite_entry(_page, msg.get("entry_id"))
            if entry is None:
                # Non installata o non ancora configurata: payload
                # dichiarato, la pagina mostra le azioni coerenti
                # (installa dal Centro aggiornamenti / configura in
                # Home Assistant) invece di un errore o un caricamento
                # infinito.
                connection.send_result(msg["id"], {
                    "page": _page, "missing": True, "entry_id": None,
                    "title": None, "kind": None, "entries": [],
                    "summary": [], "meta": SUITE_PAGES[_page],
                    "schema": [], "config": {},
                    "notify_options": [], "entity_options": {},
                    "users": [],
                })
                return
            connection.send_result(
                msg["id"], await _suite_payload(_page, entry))

        @websocket_api.require_admin
        @websocket_api.websocket_command({
            vol.Required("type"): f"jarvis_setup/{page}/save",
            vol.Optional("entry_id"): str,
            vol.Required("values"): dict,
        })
        @websocket_api.async_response
        async def ws_save(hass, connection, msg, _page=page):
            entry = _suite_entry(_page, msg.get("entry_id"))
            if entry is None:
                connection.send_error(
                    msg["id"], "not_found",
                    f"{SUITE_PAGES[_page]['name']} non configurata.")
                return
            kind = _suite_kind(entry) if _page == "appliance" else None
            users = await _suite_users()
            clean, error = suite_validate(
                _page, msg["values"], kind=kind,
                ctx={"user_ids": [u["id"] for u in users]})
            if error:
                connection.send_error(msg["id"], "invalid", error)
                return
            if _page == "appliance" and kind == "climate":
                entity_id = clean.get("climate_entity")
                for other in _suite_entries(_page):
                    if other.entry_id == entry.entry_id:
                        continue
                    if _suite_kind(other) == "climate" and \
                            {**other.data, **other.options}.get(
                                "climate_entity") == entity_id:
                        connection.send_error(
                            msg["id"], "invalid",
                            "Questo climatizzatore è già seguito.")
                        return
            if _page == "fracarro":
                for other in _suite_entries(_page):
                    if other.entry_id != entry.entry_id and \
                            other.data.get("host") == clean.get("host"):
                        connection.send_error(
                            msg["id"], "invalid",
                            "Un'altra centrale usa già questo indirizzo.")
                        return
            master_wanted = clean.get("master_enabled") \
                if _page == "water" else None
            options, data_updates = suite_merge(
                _page, dict(entry.data), dict(entry.options), clean, kind=kind)
            updates = {"options": options}
            if _page == "fracarro" and data_updates.get("host"):
                updates["unique_id"] = data_updates["host"]
                updates["title"] = \
                    f"Fracarro Defender ({data_updates['host']})"
            if data_updates:
                updates["data"] = {**entry.data, **data_updates}
            if _page == "appliance" and clean.get("name"):
                updates["title"] = clean["name"]
                if kind == "climate" and clean.get("climate_entity"):
                    updates["unique_id"] = f"climate:{clean['climate_entity']}"
            # Generale Water prima del salvataggio: il reload dell'entry
            # renderebbe lo switch momentaneamente non disponibile.
            if _page == "water" and master_wanted is not None and \
                    master_wanted != _water_master_state(entry):
                entity_id = _water_master_entity(entry)
                if entity_id:
                    await hass.services.async_call(
                        "switch",
                        "turn_on" if master_wanted else "turn_off",
                        {"entity_id": entity_id}, blocking=True)
            hass.config_entries.async_update_entry(entry, **updates)
            connection.send_result(
                msg["id"], {**await _suite_payload(_page, entry),
                            "saved": True})

        return ws_get, ws_save

    _suite_ws = []
    for _page in SUITE_PAGES:
        _suite_ws.extend(_suite_handlers(_page))

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/appliance/remove",
        vol.Required("entry_id"): str,
        vol.Required("confirm"): bool,
    })
    @websocket_api.async_response
    async def ws_appliance_remove(hass, connection, msg):
        entry = _suite_entry("appliance", msg.get("entry_id"))
        if entry is None or not msg.get("confirm"):
            connection.send_error(msg["id"], "invalid",
                                  "Rimozione non confermata.")
            return
        await hass.config_entries.async_remove(entry.entry_id)
        remaining = _suite_entry("appliance", None)
        if remaining is None:
            connection.send_result(msg["id"], {"removed": True, "entries": []})
            return
        connection.send_result(
            msg["id"], {**await _suite_payload("appliance", remaining),
                        "removed": True})



    # --- Backup configurazioni + centro aggiornamenti ---
    @websocket_api.require_admin
    @websocket_api.websocket_command({vol.Required("type"): "jarvis_setup/backup/get"})
    @websocket_api.async_response
    async def ws_backup_get(hass, connection, msg):
        from .backup_updates import ENCRYPTED_FORMAT, SECTION_META, _count
        sections = await _collect_sections(hass)
        connection.send_result(msg["id"], {
            "sections": [{
                "key": key, "label": meta["label"],
                "description": meta["description"],
                "available": sections[key]["available"],
                "count": _count(sections[key]["data"]),
                "note": sections[key].get("note") or "",
            } for key, meta in SECTION_META.items()],
            "excluded": ["Key Vault (mai incluso)",
                         "credenziali, token e codici",
                         "carte fedeltà Smart Basket"],
            "encrypted_format": ENCRYPTED_FORMAT,
        })

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/backup/export",
        vol.Optional("sections"): [str],
    })
    @websocket_api.async_response
    async def ws_backup_export(hass, connection, msg):
        from datetime import datetime, timezone
        from .backup_updates import build_backup
        backup = build_backup(
            await _collect_sections(hass),
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ha_version=HA_VERSION)
        wanted = msg.get("sections")
        if wanted:
            backup["sections"] = {k: v for k, v in backup["sections"].items()
                                  if k in wanted}
        connection.send_result(msg["id"], backup)

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/backup/preview",
        vol.Required("payload"): dict,
    })
    @websocket_api.async_response
    async def ws_backup_preview(hass, connection, msg):
        from .backup_updates import preview_backup
        try:
            connection.send_result(msg["id"], preview_backup(
                msg["payload"], await _collect_sections(hass)))
        except ValueError as err:
            connection.send_error(msg["id"], "invalid", str(err))

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/backup/restore",
        vol.Required("payload"): dict,
        vol.Required("sections"): [str],
        vol.Required("confirm"): bool,
    })
    @websocket_api.async_response
    async def ws_backup_restore(hass, connection, msg):
        if not msg["confirm"] or not msg["sections"]:
            connection.send_error(
                msg["id"], "not_confirmed",
                "Ripristino non confermato o nessuna sezione scelta.")
            return
        try:
            connection.send_result(msg["id"], await _restore_sections(
                hass, connection, msg["payload"], msg["sections"]))
        except ValueError as err:
            connection.send_error(msg["id"], "invalid", str(err))

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/updates/get",
        vol.Optional("force_refresh", default=False): bool,
    })
    @websocket_api.async_response
    async def ws_updates_get(hass, connection, msg):
        connection.send_result(msg["id"], await _updates_payload(
            hass, connection, refresh=True,
            force_refresh=bool(msg.get("force_refresh"))))

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/updates/install",
        vol.Required("entity_ids"): [str],
        vol.Required("confirm"): bool,
    })
    @websocket_api.async_response
    async def ws_updates_install(hass, connection, msg):
        # Mai automatico: solo admin, solo conferma esplicita, solo
        # entità update con aggiornamento davvero in attesa. Nessun
        # riavvio qui: è un pulsante separato.
        if not msg["confirm"] or not msg["entity_ids"]:
            connection.send_error(
                msg["id"], "not_confirmed",
                "Installazione non confermata o nessuna voce scelta.")
            return
        payload = await _updates_payload(hass, connection)
        allowed = {r["entity_id"] for r in payload["rows"]
                   if r.get("installable") and r.get("entity_id")}
        results = []
        for entity_id in msg["entity_ids"]:
            state = hass.states.get(entity_id)
            if entity_id not in allowed or state is None \
                    or not entity_id.startswith("update.") \
                    or state.state != "on":
                results.append({"entity_id": entity_id, "ok": False,
                                "detail": "Non è un aggiornamento della "
                                          "suite Habix in attesa: saltata."})
                continue
            try:
                await asyncio.wait_for(hass.services.async_call(
                    "update", "install", {"entity_id": entity_id},
                    blocking=True), timeout=600)
                results.append({"entity_id": entity_id, "ok": True,
                                "detail": "Installazione completata o "
                                          "avviata dall'integrazione."})
            except Exception as err:  # noqa: BLE001 - esito per voce
                _LOGGER.exception("Installazione %s fallita", entity_id)
                results.append({"entity_id": entity_id, "ok": False,
                                "detail": f"Non installata: {err}"})
        connection.send_result(msg["id"], {
            "results": results,
            "updates": await _updates_payload(hass, connection),
        })


    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/updates/install_missing",
        vol.Required("domain"): str,
        vol.Required("confirm"): bool,
    })
    @websocket_api.async_response
    async def ws_updates_install_missing(hass, connection, msg):
        # Solo admin (decoratore), conferma esplicita, solo app suite
        # mancante; nessun riavvio automatico.
        if not msg["confirm"]:
            connection.send_error(msg["id"], "not_confirmed",
                                  "Installazione non confermata.")
            return
        try:
            result = await _install_missing_suite_app(
                hass, connection, msg["domain"])
        except Exception as err:  # noqa: BLE001 - errore visibile in pagina
            _LOGGER.exception("Installazione app suite %s fallita",
                              msg.get("domain"))
            connection.send_error(msg["id"], "install_failed", str(err))
            return
        connection.send_result(msg["id"], {
            "results": [result],
            "updates": await _updates_payload(hass, connection),
        })

    @websocket_api.require_admin
    @websocket_api.websocket_command({
        vol.Required("type"): "jarvis_setup/updates/restart",
        vol.Required("confirm"): bool,
    })
    @websocket_api.async_response
    async def ws_updates_restart(hass, connection, msg):
        if not msg["confirm"]:
            connection.send_error(msg["id"], "not_confirmed",
                                  "Riavvio non confermato.")
            return
        await hass.services.async_call("homeassistant", "restart",
                                       blocking=False)
        connection.send_result(msg["id"], {"restarting": True})

    for handler in (ws_state, ws_plan, ws_apply, ws_export, ws_import, ws_rollback,
                    ws_waste_get, ws_waste_save,
                    ws_home_doctor_get, ws_home_doctor_save,
                    ws_indici_get, ws_indici_save,
                    ws_reminder_get, ws_reminder_save,
                    ws_appliance_remove, ws_backup_get, ws_backup_export,
                    ws_backup_preview, ws_backup_restore,
                    ws_updates_get, ws_updates_install,
                    ws_updates_install_missing, ws_updates_restart, *_suite_ws):
        websocket_api.async_register_command(hass, handler)
