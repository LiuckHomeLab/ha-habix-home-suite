"""Configurazione Indici Energia user-friendly dentro Habix (logica pura).

Legge/scrive le opzioni esistenti di Indici Energia preservando ogni
chiave non mostrata. I campi facoltativi svuotati diventano ``None``
esplicito nelle opzioni: così non risorgono dai dati iniziali.
"""

from __future__ import annotations

import datetime
import re
from typing import Any

INDICI_DOMAIN = "indici_energia"

# chiave -> (massimo, etichetta italiana per gli errori)
NUMBER_KEYS = {
    "prezzo_luce": (2, "Prezzo fisso luce"),
    "quota_luce": (100, "Quota fissa luce"),
    "quota_indicizzata_luce": (100, "Quota fissa indicizzata luce"),
    "consumo_luce_kwh": (10000, "Consumo tipico luce"),
    "spread_luce": (1, "Spread luce"),
    "potenza_avvio_w": (20000, "Potenza media del ciclo"),
    "durata_avvio_minuti": (1440, "Durata del ciclo"),
    "prezzo_gas": (5, "Prezzo fisso gas"),
    "quota_gas": (100, "Quota fissa gas"),
    "quota_indicizzata_gas": (100, "Quota fissa indicizzata gas"),
    "consumo_gas_smc": (5000, "Consumo tipico gas"),
    "spread_gas": (1, "Spread gas"),
    "consumo_annuo_luce_kwh": (100000, "Consumo annuo luce"),
    "consumo_annuo_gas_smc": (50000, "Consumo annuo gas"),
    "soglia_risparmio_proposte_eur": (10000, "Soglia risparmio proposte"),
    "penale_recesso_luce_eur": (10000, "Penale recesso luce"),
    "penale_recesso_gas_eur": (10000, "Penale recesso gas"),
}
DATE_KEYS = ("scadenza_tariffa_luce", "scadenza_tariffa_gas",
             "scadenza_alternativa_luce", "scadenza_alternativa_gas")
ENTITY_KEYS = ("consumo_luce_entity", "consumo_gas_entity")
SHOWN_KEYS = (
    "months", *NUMBER_KEYS, *DATE_KEYS, *ENTITY_KEYS,
    "tipo_tariffa_luce", "tipo_tariffa_gas", "ore_confronto_avvio",
    "anticipo_scadenza_giorni", "notify_service",
    "comune", "cap", "proposte_arera_attive", "tipo_proposte",
)

_DEFAULTS: dict[str, Any] = {
    "months": 24,
    "ore_confronto_avvio": 24,
    "anticipo_scadenza_giorni": 30,
    **{key: None for key in NUMBER_KEYS},
    **{key: None for key in DATE_KEYS},
    **{key: None for key in ENTITY_KEYS},
    "tipo_tariffa_luce": None,
    "tipo_tariffa_gas": None,
    "notify_service": None,
    "comune": None,
    "cap": None,
    "proposte_arera_attive": True,
    "tipo_proposte": "tutte",
}

_ENTITY_RE = re.compile(r"^[a-z][a-z0-9_]*\.[a-z0-9_]+$")


def _effective(options: dict, data: dict, key: str) -> Any:
    if key in (options or {}):
        return options[key]
    if key in (data or {}):
        return data[key]
    return _DEFAULTS.get(key)


def indici_view(options: dict, data: dict) -> dict[str, Any]:
    """Valori effettivi per la pagina, in forma semplice."""
    view: dict[str, Any] = {}
    months = _effective(options, data, "months")
    view["months"] = int(months) if str(months) in ("12", "24", "36") else 24
    for key in NUMBER_KEYS:
        value = _effective(options, data, key)
        view[key] = value if isinstance(value, (int, float)) \
            and not isinstance(value, bool) else None
    for key in DATE_KEYS:
        value = _effective(options, data, key)
        view[key] = value if isinstance(value, str) and value else ""
    for key in ENTITY_KEYS:
        value = _effective(options, data, key)
        view[key] = value if isinstance(value, str) and value else ""
    for key in ("tipo_tariffa_luce", "tipo_tariffa_gas"):
        tipo = _effective(options, data, key)
        view[key] = tipo if tipo in ("fissa", "indicizzata") else ""
    for key in ("comune", "cap"):
        value = _effective(options, data, key)
        view[key] = value if isinstance(value, str) and value else ""
    view["proposte_arera_attive"] = bool(
        _effective(options, data, "proposte_arera_attive"))
    tipo_proposte = _effective(options, data, "tipo_proposte")
    view["tipo_proposte"] = tipo_proposte if tipo_proposte in (
        "tutte", "fisse", "indicizzate") else "tutte"
    for key, low, high in (("ore_confronto_avvio", 1, 48),
                           ("anticipo_scadenza_giorni", 1, 365)):
        try:
            view[key] = max(low, min(high, int(_effective(options, data, key))))
        except (TypeError, ValueError):
            view[key] = _DEFAULTS[key]
    notify = _effective(options, data, "notify_service")
    view["notify_service"] = notify if isinstance(notify, str) and notify else ""
    return view


def _optional_number(value: Any, high: float, label: str):
    if value in ("", None):
        return None, None
    if isinstance(value, str):
        value = value.strip().replace(",", ".")
        if not value:
            return None, None
    if isinstance(value, bool):
        return None, f"{label}: scegli un numero tra 0 e {high:g}."
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None, f"{label}: scegli un numero tra 0 e {high:g}."
    if not 0 <= number <= high:
        return None, f"{label}: scegli un numero tra 0 e {high:g}."
    return number, None


def validate_indici(values: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    """Valida i valori della pagina; ritorna (puliti, errore italiano)."""
    if not isinstance(values, dict):
        return {}, "Valori non validi."
    clean: dict[str, Any] = {}
    if str(values.get("months")) not in ("12", "24", "36"):
        return {}, "Mesi di storico: scegli 12, 24 o 36."
    clean["months"] = int(values["months"])
    for key, (high, label) in NUMBER_KEYS.items():
        number, error = _optional_number(values.get(key), high, label)
        if error:
            return {}, error
        clean[key] = number
    for key in DATE_KEYS:
        value = values.get(key)
        if value in ("", None):
            clean[key] = None
            continue
        try:
            clean[key] = datetime.date.fromisoformat(str(value).strip()).isoformat()
        except ValueError:
            return {}, "Data di scadenza non valida."
    for key in ENTITY_KEYS:
        value = values.get(key)
        if value in ("", None):
            clean[key] = None
        elif isinstance(value, str) and value.startswith("sensor.") \
                and _ENTITY_RE.match(value):
            clean[key] = value
        else:
            return {}, "Sensore di consumo non valido."
    for key, label in (("tipo_tariffa_luce", "luce"),
                       ("tipo_tariffa_gas", "gas")):
        tipo = values.get(key)
        if tipo in ("", None):
            clean[key] = None
        elif tipo in ("fissa", "indicizzata"):
            clean[key] = tipo
        else:
            return {}, f"Tipo di tariffa {label} non valido."
    for key, label in (("comune", "Comune"), ("cap", "CAP")):
        value = values.get(key)
        if value in ("", None):
            clean[key] = None
        elif isinstance(value, str) and len(value.strip()) <= 80:
            clean[key] = value.strip()
        else:
            return {}, f"{label} non valido."
    if clean.get("cap") and not re.fullmatch(r"\d{5}", clean["cap"]):
        return {}, "CAP: servono 5 cifre."
    clean["proposte_arera_attive"] = bool(
        values.get("proposte_arera_attive", True))
    tipo_proposte = values.get("tipo_proposte") or "tutte"
    if tipo_proposte not in ("tutte", "fisse", "indicizzate"):
        return {}, "Tipo di proposte non valido."
    clean["tipo_proposte"] = tipo_proposte
    for key, low, high, label in (
            ("ore_confronto_avvio", 1, 48, "Ore di confronto avvio"),
            ("anticipo_scadenza_giorni", 1, 365, "Anticipo scadenza")):
        value = values.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) \
                or int(value) != value or not low <= value <= high:
            return {}, f"{label}: scegli un numero tra {low} e {high}."
        clean[key] = int(value)
    notify = values.get("notify_service")
    if notify in ("", None):
        clean["notify_service"] = None
    elif isinstance(notify, str) and notify.startswith("notify.") \
            and _ENTITY_RE.match(notify):
        clean["notify_service"] = notify
    else:
        return {}, "Destinatario avvisi non valido."
    return clean, None


def merge_indici_options(current_options: dict,
                         clean: dict[str, Any]) -> dict[str, Any]:
    """Nuove opzioni: chiavi mostrate aggiornate, resto preservato."""
    merged = dict(current_options or {})
    for key in SHOWN_KEYS:
        if key in clean:
            merged[key] = clean[key]
    return merged
