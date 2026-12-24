"""Backup configurazioni e centro aggiornamenti Habix (logica pura).

Principi (architettura 23/12/2026):
- ogni integrazione resta proprietaria dei dati; la Suite orchestra e
  dichiara le sezioni non disponibili/non ripristinabili, senza
  dipendenze rigide;
- nessun segreto nel backup: Key Vault escluso per intero, chiavi
  sensibili rimosse ricorsivamente (carte fedeltà Smart Basket
  escluse per intero: contengono numeri carta);
- ripristino sempre con anteprima e conflitti espliciti, per sezione,
  mai sovrascrittura silenziosa; le chiavi nascoste/segrete già
  presenti restano intatte;
- aggiornamenti mai automatici: aggregazione e compatibilità
  dichiarata (nota/ignota), installazione solo su conferma admin.

La cifratura opzionale avviene nel browser (WebCrypto AES-GCM +
PBKDF2-SHA256): il formato cifrato è descritto da
``ENCRYPTED_FORMAT`` e la password non arriva mai al backend.
"""

from __future__ import annotations

import copy
import re
from typing import Any

from .const import VERSION

BACKUP_SCHEMA = "habix-backup/1"
ENCRYPTED_FORMAT = {
    "schema": "habix-backup-encrypted/1",
    "kdf": "PBKDF2-SHA256",
    "iterations": 310000,
    "cipher": "AES-GCM-256",
    "encoding": "base64 (salt 16 byte, iv 12 byte, ciphertext+tag)",
    "note": "Cifratura nel browser: la password non lascia il telefono/PC.",
}

# Domini mai inclusi nel backup, in nessuna forma.
EXCLUDED_DOMAINS = {"key_vault"}

# Chiavi sensibili rimosse ricorsivamente. `pin`/`code` solo come
# parola intera (o segmento _-separato) per non distruggere chiavi
# innocue come `shipping` o i codici a barre prodotto, che la sezione
# Smart Basket conserva esplicitamente con keep_keys.
_SECRET_SUBSTRINGS = (
    "password", "passwd", "token", "secret", "credential", "api_key",
    "apikey", "private_key", "auth_key", "access_key", "session_key",
    "card_number", "loyalty", "codice_allarme", "alarm_code",
)
_SECRET_WORDS = re.compile(
    r"(^|[_\-])(pin|code|codice|otp|psk|seed)($|[_\-])", re.I)


def is_secret_key(key: Any) -> bool:
    text = str(key).lower()
    return any(s in text for s in _SECRET_SUBSTRINGS) or bool(
        _SECRET_WORDS.search(text))


def sanitize_backup(value: Any, keep_keys: frozenset[str] = frozenset()) -> Any:
    """Copia profonda senza chiavi sensibili, a ogni livello."""
    if isinstance(value, dict):
        return {
            k: sanitize_backup(v, keep_keys)
            for k, v in value.items()
            if str(k) in keep_keys or not is_secret_key(k)
        }
    if isinstance(value, list):
        return [sanitize_backup(v, keep_keys) for v in value]
    return copy.deepcopy(value)


# Sezioni del backup: ordine di presentazione nel pannello.
# restorable: True = ripristino automatico possibile (con anteprima);
# False = solo esportata, dichiarata nel pannello.
SECTION_META: dict[str, dict[str, Any]] = {
    "suite": {
        "label": "Habix Home Suite",
        "description": "Configurazioni Habix salvate nella suite.",
        "restorable": True,
    },
    "entry_options": {
        "label": "Opzioni integrazioni Habix",
        "description": "Opzioni delle configurazioni Habix, senza "
                       "credenziali e codici (Key Vault escluso).",
        "restorable": True,
    },
    "shortcuts": {
        "label": "Habix Shortcuts",
        "description": "Shortcut configurati (senza storico esecuzioni).",
        "restorable": True,
    },
    "reminder": {
        "label": "Reminder Hub",
        "description": "Promemoria e visibilità destinatari "
                       "(senza storico e occorrenze).",
        "restorable": True,
    },
    "waste": {
        "label": "Waste Collection Calendar",
        "description": "Opzioni rifiuti (avvisi, bidoni, pannolini, "
                       "ecocentro). Comune/zona/calendario restano "
                       "quelli configurati e non vengono sovrascritti.",
        "restorable": True,
    },
    "smart_basket": {
        "label": "Smart Basket",
        "description": "Associazioni prodotti e codici a barre. "
                       "Carte fedeltà escluse (numeri carta).",
        "restorable": True,
    },
}


def _count(data: Any) -> int:
    if isinstance(data, dict):
        for key in ("entries", "shortcuts", "reminders", "associations"):
            if isinstance(data.get(key), (dict, list)):
                extra = len(data.get("barcodes") or {}) \
                    if key == "associations" else 0
                return len(data[key]) + extra
        return len(data)
    if isinstance(data, list):
        return len(data)
    return 0


def build_backup(sections: dict[str, dict[str, Any]], *,
                 created_at: str, ha_version: str | None) -> dict[str, Any]:
    """Assembla il file di backup versionato dalle sezioni raccolte.

    ``sections[key]`` = {"available": bool, "data": ..., "note": str}.
    Ogni sezione viene sanificata qui, qualunque cosa il raccoglitore
    abbia letto: è l'ultima barriera prima del download.
    """
    out: dict[str, Any] = {}
    for key, meta in SECTION_META.items():
        raw = sections.get(key) or {}
        available = bool(raw.get("available"))
        keep = frozenset({"code"}) if key == "smart_basket" else frozenset()
        data = sanitize_backup(raw.get("data") or {}, keep) if available else {}
        if key == "entry_options" and isinstance(data, dict):
            data["entries"] = [e for e in data.get("entries") or []
                               if e.get("domain") not in EXCLUDED_DOMAINS]
        out[key] = {
            "label": meta["label"],
            "description": meta["description"],
            "available": available,
            "restorable": bool(meta["restorable"]) and available,
            "note": raw.get("note") or ("" if available else
                                        "Non disponibile su questa casa."),
            "count": _count(data) if available else 0,
            "data": data,
        }
    return {
        "schema": BACKUP_SCHEMA,
        "suite_version": VERSION,
        "ha_version": ha_version,
        "created_at": created_at,
        "excluded": ["Key Vault (mai incluso)",
                     "credenziali, token e codici",
                     "carte fedeltà Smart Basket"],
        "sections": out,
    }


def validate_backup(payload: Any) -> dict[str, Any]:
    """Valida un file di backup importato; ValueError con motivo chiaro."""
    if not isinstance(payload, dict):
        raise ValueError("File non valido: atteso un backup Habix (JSON).")
    if payload.get("schema") == ENCRYPTED_FORMAT["schema"]:
        raise ValueError("Backup cifrato: serve la password per aprirlo "
                         "(la decifratura avviene nel browser).")
    if payload.get("schema") != BACKUP_SCHEMA:
        raise ValueError(
            f"Formato non riconosciuto: atteso {BACKUP_SCHEMA}.")
    sections = payload.get("sections")
    if not isinstance(sections, dict) or not sections:
        raise ValueError("Backup senza sezioni.")
    unknown = [k for k in sections if k not in SECTION_META]
    clean: dict[str, Any] = {}
    for key, section in sections.items():
        if key not in SECTION_META:
            continue
        if not isinstance(section, dict) or \
                not isinstance(section.get("data"), dict):
            raise ValueError(f"Sezione {key} non valida.")
        keep = frozenset({"code"}) if key == "smart_basket" else frozenset()
        data = sanitize_backup(section["data"], keep)
        if key == "entry_options":
            data["entries"] = [e for e in data.get("entries") or []
                               if isinstance(e, dict)
                               and e.get("domain") not in EXCLUDED_DOMAINS]
        clean[key] = {**section, "data": data,
                      "available": bool(section.get("available", True)),
                      "count": _count(data)}
    if not clean:
        raise ValueError("Backup senza sezioni riconosciute"
                         + (f" (sconosciute: {', '.join(unknown)})"
                            if unknown else "") + ".")
    return {**payload, "sections": clean,
            "unknown_sections": unknown}


def _ids(data: dict[str, Any], key: str) -> set[str]:
    value = data.get(key)
    if isinstance(value, dict):
        return {str(k) for k in value}
    if isinstance(value, list):
        return {str(v.get("id") or v.get("reminder_id") or i)
                for i, v in enumerate(value) if isinstance(v, dict)}
    return set()


def preview_backup(payload: dict[str, Any],
                   current: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Anteprima import: per sezione conteggi, conflitti, ripristinabilità.

    ``current[key]`` descrive lo stato attuale con la stessa forma dei
    dati di sezione (o {"available": False}); i conflitti sono
    dichiarati in chiaro, mai risolti in silenzio.
    """
    backup = validate_backup(payload)
    rows: list[dict[str, Any]] = []
    for key, meta in SECTION_META.items():
        section = backup["sections"].get(key)
        if section is None:
            continue
        cur = current.get(key) or {}
        cur_available = bool(cur.get("available"))
        cur_data = cur.get("data") or {}
        conflicts: list[str] = []
        restorable = bool(meta["restorable"]) and section["available"]
        if not section["available"]:
            conflicts.append("Sezione vuota nel backup: nulla da ripristinare.")
            restorable = False
        elif not cur_available:
            conflicts.append(
                "Integrazione non presente su questa casa: sezione non "
                "ripristinabile automaticamente.")
            restorable = False
        data = section["data"]
        if restorable and key in ("shortcuts", "reminder"):
            field = "shortcuts" if key == "shortcuts" else "reminders"
            incoming, existing = _ids(data, field), _ids(cur_data, field)
            both = incoming & existing
            if both:
                conflicts.append(
                    f"{len(both)} elementi già presenti verranno aggiornati "
                    "con quelli del backup.")
            if existing - incoming:
                conflicts.append(
                    f"{len(existing - incoming)} elementi presenti solo su "
                    "questa casa restano intatti (il ripristino unisce, "
                    "non elimina).")
        if restorable and key in ("entry_options", "waste"):
            cur_keys = {(e.get("domain"), e.get("title"))
                        for e in cur_data.get("entries") or []}
            cur_domains = [e.get("domain")
                           for e in cur_data.get("entries") or []]
            for entry in data.get("entries") or []:
                if (entry.get("domain"), entry.get("title")) in cur_keys:
                    conflicts.append(
                        f"{entry.get('name') or entry.get('domain')}: "
                        "opzioni esistenti aggiornate (chiavi nascoste e "
                        "segreti attuali preservati).")
                elif cur_domains.count(entry.get("domain")) == 1:
                    conflicts.append(
                        f"{entry.get('name') or entry.get('domain')}: nome "
                        "diverso, applicata all'unica configurazione presente.")
                else:
                    conflicts.append(
                        f"{entry.get('name') or entry.get('domain')}: nessuna "
                        "configurazione corrispondente, sezione saltata "
                        "per questa voce.")
        if restorable and key == "smart_basket":
            for field, label in (("associations", "associazioni"),
                                 ("barcodes", "codici a barre")):
                incoming = set((data.get(field) or {}).keys())
                existing = set((cur_data.get(field) or {}).keys())
                if incoming & existing:
                    conflicts.append(
                        f"{len(incoming & existing)} {label} già presenti "
                        "verranno aggiornate.")
            conflicts.append("Carte fedeltà non incluse: da reinserire a mano.")
        if restorable and key == "suite":
            conflicts.append("Moduli e risposte del setup sostituiscono "
                             "quelli salvati (nessuna integrazione viene "
                             "installata o rimossa).")
        rows.append({
            "key": key, "label": meta["label"],
            "description": meta["description"],
            "in_backup": section["count"],
            "current": _count(cur_data) if cur_available else 0,
            "available_here": cur_available,
            "restorable": restorable,
            "selected": restorable,
            "note": section.get("note") or "",
            "conflicts": conflicts,
        })
    return {
        "schema": backup["schema"],
        "suite_version": backup.get("suite_version"),
        "ha_version": backup.get("ha_version"),
        "created_at": backup.get("created_at"),
        "unknown_sections": backup.get("unknown_sections") or [],
        "sections": rows,
    }


def merge_entry_options(existing: dict[str, Any],
                        imported: dict[str, Any]) -> dict[str, Any]:
    """Opzioni ripristinate preservando chiavi nascoste/segrete attuali.

    Le chiavi importate (già sanificate) vincono; tutto il resto
    dell'esistente — segreti, chiavi tecniche non mostrate — resta.
    Un segreto presente nel file importato viene ignorato comunque.
    """
    merged = copy.deepcopy(existing or {})
    for key, value in sanitize_backup(imported or {}).items():
        merged[key] = value
    return merged


def merge_by_id(current: dict[str, Any],
                imported: dict[str, Any]) -> tuple[dict[str, Any], int, int]:
    """Unione per id (Shortcut/promemoria): ritorna (unito, nuovi, aggiornati)."""
    merged = copy.deepcopy(current or {})
    new = updated = 0
    for key, value in (imported or {}).items():
        if key in merged:
            updated += 1
        else:
            new += 1
        merged[key] = copy.deepcopy(value)
    return merged, new, updated


# --------------------------------------------------------------------------
# Centro aggiornamenti
# --------------------------------------------------------------------------

def parse_version(value: Any) -> tuple[int, ...] | None:
    if value is None:
        return None
    parts = re.findall(r"\d+", str(value))
    return tuple(int(p) for p in parts[:4]) if parts else None


def version_newer(latest: Any, installed: Any) -> bool | None:
    """True/False se confrontabili, None se una versione è ignota."""
    a, b = parse_version(latest), parse_version(installed)
    if a is None or b is None:
        return None
    width = max(len(a), len(b))
    return a + (0,) * (width - len(a)) > b + (0,) * (width - len(b))


_MIN_HA = re.compile(
    r"(?:home\s*assistant|ha)\s*(?:>=|≥|minim[ao]|richiede|requires|"
    r"versione minima)\s*:?\s*(\d{4}\.\d+(?:\.\d+)?)", re.I)


def compatibility(release_summary: Any, ha_version: Any) -> dict[str, Any]:
    """Compatibilità dichiarata: nota solo se la release la dichiara."""
    match = _MIN_HA.search(str(release_summary or ""))
    if not match:
        return {"status": "ignota",
                "note": "Compatibilità non dichiarata nella release."}
    required = match.group(1)
    newer = version_newer(required, ha_version)
    if newer:
        return {"status": "attenzione", "required_ha": required,
                "note": f"Richiede Home Assistant {required} o superiore: "
                        f"qui c'è {ha_version or 'versione ignota'}."}
    return {"status": "ok", "required_ha": required,
            "note": f"Compatibile con Home Assistant {required}+."}


def _norm(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def find_marketplace_repository(repositories: Any,
                                full_name: str) -> dict[str, Any] | None:
    """Unico repository Marketplace owner/repo, o None; duplicati = errore."""
    wanted = str(full_name or "").strip().lower()
    matches = [repo for repo in repositories or []
               if isinstance(repo, dict)
               and str(repo.get("full_name") or "").lower() == wanted
               and repo.get("id") is not None]
    if len(matches) > 1:
        raise ValueError(
            f"Più voci Marketplace per {full_name}: installala dal "
            "Marketplace per scegliere quella giusta.")
    return matches[0] if matches else None


def marketplace_refresh_targets(
        repositories: Any,
        catalog: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Repository Marketplace della suite da ricontrollare.

    Il Centro aggiornamenti non deve fidarsi solo della cache delle
    entità ``update``: una release appena pubblicata compare solo
    dopo il refresh del repository. Qui si selezionano esclusivamente
    i repository del catalogo Habix, una volta sola e in ordine di
    catalogo; duplicati Marketplace restano un errore dichiarato.
    """
    targets: list[dict[str, str]] = []
    seen: set[str] = set()
    for meta in catalog or []:
        repo_name = str(meta.get("repo") or "").strip()
        if not repo_name or repo_name.lower() in seen:
            continue
        seen.add(repo_name.lower())
        repo = find_marketplace_repository(repositories, repo_name)
        if repo is not None:
            targets.append({"domain": str(meta.get("domain") or ""),
                            "name": str(meta.get("name") or repo_name),
                            "repo": repo_name,
                            "repository_id": str(repo["id"])})
    return targets


def _app_device_label(device: dict[str, Any]) -> str:
    """Etichetta telefono leggibile, senza modello grezzo né «?»."""
    name = str(device.get("name") or "").strip()
    # Molti telefoni si abbinano col solo codice modello Android
    # (es. 23090RA98G): in quel caso il proprietario è più chiaro.
    if not name or re.fullmatch(r"[A-Za-z0-9]{6,}", name):
        owner = str(device.get("user_name") or "").strip()
        name = f"Telefono di {owner}" if owner else "Telefono"
    version = str(device.get("app_version") or "").strip()
    return f"{name} · v{version}" if version else \
        f"{name} · versione non nota"


def aggregate_updates(update_states: list[dict[str, Any]],
                      habix_catalog: list[dict[str, Any]],
                      detection: dict[str, Any],
                      app_info: dict[str, Any] | None,
                      ha_version: Any) -> dict[str, Any]:
    """Aggrega solo integrazioni della suite Habix + app Habix Home.

    ``update_states``: [{entity_id, state, platform, device_id,
    attributes}]. ``detection``: dominio -> {installed, version}.
    ``app_info``: {available_version, devices:[{name, app_version}]}
    da Habix Confirm, o None se non leggibile (dichiarato).
    """
    catalog_by_domain = {c["domain"]: c for c in habix_catalog}
    rows: list[dict[str, Any]] = []
    matched_domains: set[str] = set()
    for state in update_states or []:
        attrs = state.get("attributes") or {}
        entity_id = state.get("entity_id") or ""
        platform = state.get("platform") or ""
        name = attrs.get("friendly_name") or attrs.get("title") or entity_id
        title = attrs.get("title") or ""
        installed = attrs.get("installed_version")
        latest = attrs.get("latest_version")
        domain = platform if platform in catalog_by_domain else None
        if domain is None:
            for cand, meta in catalog_by_domain.items():
                if _norm(cand) in _norm(entity_id) or \
                        _norm(meta["name"]) in {_norm(name), _norm(title)}:
                    domain = cand
                    break
        if not domain:
            # Centro aggiornamenti Habix: HA/sistema, dispositivi e altre
            # integrazioni restano fuori, anche se espongono update entity.
            continue
        matched_domains.add(domain)
        kind = "habix"
        is_installed = bool(((detection or {}).get(domain) or {})
                            .get("installed"))
        available = state.get("state") == "on" and \
            version_newer(latest, installed) is not False and \
            latest is not None and str(latest) != str(installed)
        rows.append({
            "id": entity_id, "kind": kind, "domain": domain,
            "name": catalog_by_domain[domain]["name"] if domain else name,
            "entity_id": entity_id,
            "installed_version": installed, "latest_version": latest,
            "update_available": bool(available),
            "in_progress": bool(attrs.get("in_progress")),
            "release_summary": (attrs.get("release_summary") or "")[:2000],
            "release_url": attrs.get("release_url"),
            "skipped_version": attrs.get("skipped_version"),
            "compatibility": compatibility(attrs.get("release_summary"),
                                           ha_version),
            "installed": is_installed,
            "status": "installed" if is_installed else "missing",
            "repo": catalog_by_domain[domain].get("repo"),
            "installable": bool(available and is_installed),
            "install_missing": bool(not is_installed
                                    and catalog_by_domain[domain].get("repo")),
            "note": "",
        })
    # Catalogo Habix senza update entity: installate con sola versione;
    # mancanti dichiarate e installabili dal Marketplace su conferma.
    for meta in habix_catalog:
        domain = meta["domain"]
        if domain in matched_domains:
            continue
        info = (detection or {}).get(domain) or {}
        is_installed = bool(info.get("installed"))
        rows.append({
            "id": f"habix:{domain}", "kind": "habix", "domain": domain,
            "name": meta["name"], "entity_id": None,
            "installed_version": info.get("version") if is_installed else None,
            "latest_version": None, "update_available": False,
            "in_progress": False, "release_summary": "",
            "release_url": None, "skipped_version": None,
            "compatibility": {"status": "ignota", "note": ""},
            "installed": is_installed,
            "status": "installed" if is_installed else "missing",
            "repo": meta.get("repo"),
            "installable": False,
            "install_missing": bool(not is_installed and meta.get("repo")),
            "note": "",
        })
    # App Habix Home: versione disponibile da Confirm, telefoni abbinati.
    if app_info and app_info.get("available_version"):
        devices = app_info.get("devices") or []
        outdated = [d for d in devices
                    if version_newer(app_info["available_version"],
                                     d.get("app_version"))]
        rows.append({
            "id": "habix_home_app", "kind": "app", "domain": "habix_confirm",
            "name": "App Habix Home", "entity_id": None,
            "installed_version": ", ".join(
                _app_device_label(d) for d in devices) or None,
            "latest_version": app_info["available_version"],
            "update_available": bool(outdated),
            "in_progress": False, "release_summary": "",
            "release_url": app_info.get("apk_url"),
            "skipped_version": None,
            "compatibility": {"status": "ignota",
                              "note": "L'app si aggiorna dal telefono, "
                                      "non da qui."},
            "installed": True, "status": "installed", "repo": None,
            "installable": False, "install_missing": False,
            "note": ("Aggiornamento disponibile sul telefono: apri l'app "
                     "Habix Home." if outdated else
                     "Telefoni abbinati aggiornati o versione non nota."),
        })
    else:
        rows.append({
            "id": "habix_home_app", "kind": "app", "domain": "habix_confirm",
            "name": "App Habix Home", "entity_id": None,
            "installed_version": None, "latest_version": None,
            "update_available": False, "in_progress": False,
            "release_summary": "", "release_url": None,
            "skipped_version": None,
            "compatibility": {"status": "ignota",
                              "note": "Versione app non leggibile: "
                                      "Habix Confirm non risponde."},
            "installed": False, "status": "unknown", "repo": None,
            "installable": False, "install_missing": False,
            "note": "Versione non nota.",
        })
    order = {"habix": 0, "app": 1}
    rows.sort(key=lambda r: (order.get(r["kind"], 9),
                             not r["update_available"],
                             not r.get("install_missing"),
                             str(r["name"]).lower()))
    return {
        "ha_version": ha_version,
        "rows": rows,
        "counts": {
            "available": sum(1 for r in rows if r["update_available"]),
            "installable": sum(1 for r in rows if r["installable"]),
            "missing": sum(1 for r in rows if r.get("install_missing")),
            "total": len(rows),
        },
    }
