"""Pagine configurazione Habix per le integrazioni restanti (logica pura).

Schema dichiarativo condiviso dal pannello: ogni campo dichiara tipo,
default e limiti; la validazione è lato server e il salvataggio scrive
solo le chiavi mostrate (con le eccezioni documentate per Water, che
salva la copia completa come il suo options flow, Appliance, dove i
facoltativi svuotati diventano None esplicito, e Insights, dove i
facoltativi Energia svuotati diventano None esplicito come in Indici
Energia e le sorgenti Clima svuotate restano "" come nel suo flusso
nativo).

Segreti: codice allarme e password Caleffi non entrano mai in view,
schema o valori salvati da qui.
"""

from __future__ import annotations

import copy
import datetime
import math
import re
from typing import Any

PAGES = {
    "smart_basket": {"domain": "smart_basket", "name": "Smart Basket",
                     "icon": "🛒", "subtitle": "Habix Home Suite · Casa quotidiana"},
    "fracarro": {"domain": "fracarro_defender", "name": "Fracarro Defender",
                 "icon": "🛡️", "subtitle": "Habix Home Suite · Sicurezza"},
    "caleffi": {"domain": "caleffi_code", "name": "Caleffi CODE",
                "icon": "🌡️", "subtitle": "Habix Home Suite · Riscaldamento"},
    "water": {"domain": "giardino", "name": "Water & Garden Control",
              "icon": "🌱", "subtitle": "Habix Home Suite · Giardino e acqua"},
    "appliance": {"domain": "appliance_monitor", "name": "Appliance Monitor",
                  "icon": "🧺", "subtitle": "Habix Home Suite · Elettrodomestici"},
    "insights": {"domain": "habix_insights", "name": "Habix Insights",
                 "icon": "📊", "subtitle": "Habix Home Suite · Energia e clima"},
}

_ENTITY_RE = re.compile(r"^[a-z0-9_]+\.[a-z0-9_]+$")
_NOTIFY_RE = re.compile(r"^notify\.[a-z0-9_]+$")
_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?$")


def _f(key, label, kind="bool", default=None, desc="", **extra):
    field = {"key": key, "label": label, "kind": kind, "desc": desc}
    if default is not None:
        field["default"] = default
    field.update(extra)
    return field


def _num(key, label, default, lo, hi, unit="", step=1, desc="", integer=False,
         optional=False):
    return _f(key, label, "number", default, desc, min=lo, max=hi, unit=unit,
              step=step, integer=integer, optional=optional)


def _ent(key, label, domains, desc="", optional=True, searchable=False):
    if isinstance(domains, str):
        domains = [domains]
    return _f(key, label, "entity", "", desc, domains=domains,
              optional=optional, searchable=searchable)


def _ents(key, label, domains, desc="", searchable=False):
    if isinstance(domains, str):
        domains = [domains]
    return _f(key, label, "entities", [], desc, domains=domains,
              optional=True, searchable=searchable)


def _date(key, label, desc=""):
    return _f(key, label, "date", "", desc, optional=True)


def _sel(key, label, options, default, desc=""):
    return _f(key, label, "select", default, desc,
              options=[{"value": v, "label": l} for v, l in options])


def _notify(key="notify_service", label="Chi avvisare", desc="",
            searchable=False):
    return _f(key, label, "notify", "", desc, optional=True,
              searchable=searchable)


def _section(title, icon, desc, fields):
    return {"title": title, "icon": icon, "desc": desc, "fields": fields}


# ---------------------------------------------------------------- schemi

def _smart_schema():
    return [
        _section("Lista della spesa", "🛒",
                 "La lista che Smart Basket mostra in plancia, con catalogo, ricorrenti e carte fedeltà.", [
                     _ent("entity", "Lista da usare", "todo",
                          "Una sola lista condivisa: Da prendere, Nel carrello e Già presi.",
                          optional=False),
                     _f("title", "Titolo in plancia", "text", "", optional=True),
                     _f("show_completed", "Mostra gli articoli già presi", "bool", True,
                        "Restano visibili in fondo finché non li rimuovi."),
                 ]),
        _section("Ricorrenti e previsione", "🔁",
                 "Suggerimenti dai tuoi acquisti veri: con meno di 3 acquisti nessuna data inventata.", [
                     _f("show_recurring", "Mostra i ricorrenti", "bool", True),
                     _f("show_forecast", "Mostra quando finiscono", "bool", True,
                        "Previsione di esaurimento con confidenza dichiarata."),
                     _num("recurring_limit", "Quanti suggerimenti al massimo", 8, 1, 24,
                          "articoli", integer=True),
                 ]),
        _section("Codice a barre", "📷",
                 "Scansione con la fotocamera dove il telefono la supporta, altrimenti inserimento manuale.", [
                     _f("show_barcode", "Mostra il pulsante codice a barre", "bool", True),
                     _f("barcode_lookup", "Cerca il prodotto online", "bool", False,
                        "Spento di base. Se acceso, invia solo il codice a Open Food Facts per riconoscere il prodotto."),
                 ]),
        _section("Carte fedeltà", "💳",
                 "Ogni carta può essere di famiglia, visibile a tutti in casa, oppure personale. "
                 "Le carte personali le vede solo chi le ha create: nemmeno un amministratore può leggerle da qui.", [
                     _f("show_loyalty", "Mostra le carte fedeltà", "bool", True),
                 ]),
        _section("Notifica «Spesa in corso»", "🔔",
                 "Quando qualcuno preme «Inizia spesa», avvisiamo chi scegli tu. Nessun destinatario di base.", [
                     _f("notify_services", "Chi avvisare", "notify_list", [], optional=True),
                     _f("notify_url", "Plancia da aprire al tocco", "text", "",
                        "La notifica apre direttamente la lista. Vuoto = predefinita.",
                        optional=True),
                 ]),
        _section("Catalogo", "📚",
                 "486 articoli, 13 categorie. Icone pertinenti: al massimo 6 consigliate, "
                 "griglia fissa, niente scorrimento infinito. Tocco = comprato o rimetti in lista; "
                 "pressione lunga = quantità, nota, categoria.", []),
    ]


def _fracarro_schema():
    notify_types = [
        ("notify_triggered", "Allarme scattato"),
        ("notify_tamper", "Manomissione (tamper)"),
        ("notify_low_battery", "Batteria scarica"),
        ("notify_no_mains", "Mancanza di corrente"),
        ("notify_fault", "Guasto"),
        ("notify_overload", "Sovraccarico"),
    ]
    return [
        _section("Chi può comandare l'allarme", "🔒",
                 "Chi non è in elenco non vede nemmeno la card allarme. Per armare, disarmare "
                 "o escludere una linea serve sempre il codice allarme, chiesto al momento del comando. "
                 "Nessuno selezionato = nessuno può comandare da Home Assistant.", [
                     _f("arm_users", "Può armare", "users", []),
                     _f("disarm_users", "Può disarmare", "users", []),
                     _f("exclude_users", "Può escludere linee", "users", []),
                 ]),
        _section("Notifiche critiche", "🚨",
                 "Avvisi importanti della centrale, con pulsante per aprire subito l'allarme "
                 "e il tastierino del codice.", [
                     _notify(),
                     _f("notify_open_path", "Plancia da aprire al tocco", "text", "",
                        "Vuoto = plancia predefinita.", optional=True),
                 ]),
        _section("Quali avvisi ricevere", "🔔", "", [
            _f(key, label, "bool", True) for key, label in notify_types
        ]),
        _section("Storico eventi", "📜",
                 "Gli eventi letti dalla centrale, mostrati nel dettaglio allarme.", [
                     _num("events_max", "Eventi da conservare al massimo", 100, 10, 500,
                          "eventi", integer=True),
                     _num("events_retention_days", "Conservali per", 90, 0, 3650,
                          "giorni", integer=True, desc="0 = senza scadenza."),
                 ]),
        _section("Collegamento alla centrale", "🔌",
                 "Modifica solo se cambia la rete di casa. Il codice allarme non viene mai "
                 "mostrato: per cambiarlo usa la configurazione dell'integrazione.", [
                     _f("host", "Indirizzo della centrale", "text", "", optional=False),
                     _num("port", "Porta", 50080, 1, 65535, integer=True),
                 ]),
        _section("Regole sempre attive", "🛡️",
                 "Invisibile ai non autorizzati · codice sempre richiesto · "
                 "stato ignoto resta ignoto: all'avvio, se la centrale non risponde, "
                 "non fingiamo «disarmato».", []),
    ]


def _caleffi_schema():
    return [
        _section("Account Caleffi CODE", "🌡️",
                 "Gateway e zone letti dall'app Caleffi. La password non viene mai mostrata. "
                 "La programmazione settimanale si imposta solo nell'app Caleffi: qui cambi "
                 "modo e temperatura obiettivo.", [
                     _num("scan_interval_min", "Aggiorna le temperature ogni", 5, 1, 120,
                          "minuti", integer=True),
                 ]),
        _section("Batterie e segnale", "🔋",
                 "Avvisiamo prima che un sensore resti senza batteria o senza segnale.", [
                     _num("battery_threshold", "Batteria scarica sotto", 30, 0, 100, "%"),
                     _num("rssi_threshold", "Segnale debole sotto", 70, 0, 150, "punti RSSI"),
                     _notify(),
                     _num("forecast_horizon_days", "Prevedi la sostituzione entro", 30, 1, 365,
                          "giorni", integer=True,
                          desc="Stima dalla scarica osservata, dichiarata come tale."),
                 ]),
        _section("Finestra aperta", "🪟",
                 "Se una zona si raffredda in fretta mentre scalda, segnaliamo la finestra "
                 "aperta. Solo segnalazione: non cambiamo le temperature.", [
                     _f("window_enabled", "Rilevamento attivo", "bool", True),
                     _num("window_drop_c", "Calo di temperatura di almeno", 1.5, 0.5, 5,
                          "°C", step=0.1),
                     _num("window_minutes", "Entro", 15, 5, 60, "minuti", integer=True),
                     _f("window_require_heating", "Solo con zona in riscaldamento", "bool", True),
                 ]),
        _section("Assenza e pre-riscaldamento", "🏠",
                 "Quando nessuno è in casa abbassiamo le zone; prima del rientro le riportiamo "
                 "in temperatura. Spento di base: attivalo solo se vuoi che Habix tocchi le zone da solo.", [
                     _f("preheat_enabled", "Automazione attiva", "bool", False),
                     _ent("presence_entity", "Chi è in casa", ["person", "binary_sensor", "device_tracker", "zone", "input_boolean", "group"],
                          "Persona o sensore di presenza da seguire."),
                     _ent("weather_entity", "Meteo / temperatura esterna", ["weather", "sensor"]),
                     _ent("return_time_entity", "Orario di rientro previsto", ["input_datetime", "sensor", "datetime"],
                          "Facoltativo: senza, niente pre-riscaldamento a orario."),
                     _num("away_delay_min", "Aspetta prima di abbassare", 30, 0, 720,
                          "minuti", integer=True, desc="Dall'uscita di tutti."),
                     _sel("away_preset", "In assenza imposta",
                          [("eco", "Eco"), ("holiday", "Vacanza"), ("off", "Spento")], "eco"),
                     _num("preheat_lead_min", "Inizia a riscaldare prima", 45, 0, 360,
                          "minuti", integer=True),
                     _num("preheat_lead_per_degree", "Minuti extra per grado freddo", 5, 0, 60,
                          "min/°C", step=0.5,
                          desc="Sotto la temperatura esterna di riferimento."),
                     _num("preheat_ref_outdoor_c", "Temperatura esterna di riferimento", 5, -10, 25,
                          "°C", step=0.5),
                     _num("preheat_max_lead_min", "Anticipo massimo", 180, 0, 720,
                          "minuti", integer=True),
                     _num("comfort_temp_c", "Temperatura al rientro", 0, 0, 30, "°C", step=0.5,
                          desc="0 = riprendi la programmazione dell'app."),
                     _num("max_temp_c", "Mai sopra", 23, 10, 30, "°C", step=0.5),
                     _num("frost_temp_c", "Protezione antigelo", 5, 1, 15, "°C", step=0.5),
                 ]),
        _section("Avanzate", "⚙️",
                 "Previsione batterie: valori consigliati già impostati, tocca solo se le "
                 "previsioni risultano inaffidabili.", [
                     _num("trend_min_span_days", "Giorni osservati prima della previsione", 7, 1, 90,
                          "giorni", integer=True),
                     _num("trend_min_samples", "Misure minime prima della previsione", 5, 3, 50,
                          "misure", integer=True),
                     _num("trend_retention_days", "Conserva le misure per", 180, 30, 730,
                          "giorni", integer=True),
                 ]),
    ]


def _water_schema():
    return [
        _section("Moduli", "🧩",
                 "Due parti indipendenti: attiva solo quelle che usi. Almeno una deve restare accesa.", [
                     _f("modules.irrigation", "🌱 Irrigazione", "bool", True,
                        "Zone, orari, salto pioggia e sicurezze."),
                     _f("modules.home_water", "🚰 Acqua casa", "bool", False,
                        "Sale addolcitore, consumi, possibile perdita e pompa."),
                     _f("master_enabled", "Irrigazione automatica (generale)", "bool", True,
                        "Spento: gli orari non partono da soli. L'avvio manuale resta sempre possibile."),
                 ]),
        _section("Zone di irrigazione", "💧",
                 "Nome, valvola e portata se la conosci: serve a stimare i litri. "
                 "Senza portata, nessuna stima inventata.", [
                     _f("zones", "Zone", "zones", []),
                 ]),
        _section("Orari", "🕐",
                 "Ora, giorni, insieme o in sequenza, minuti per zona (0 = zona esclusa).", [
                     _f("schedules", "Orari", "schedules", []),
                 ]),
        _section("Pioggia e terreno bagnato", "🌧️",
                 "Prima di un avvio programmato controlliamo meteo e terreno. "
                 "L'avvio manuale non viene mai bloccato.", [
                     _f("rain_skip_enabled", "Salto pioggia attivo", "bool", False),
                     _ent("weather_entity", "Meteo da controllare", "weather"),
                     _num("rain_forecast_mm", "Pioggia prevista sopra", 2, 0, 100, "mm", step=0.1),
                     _num("rain_forecast_hours", "Nelle prossime", 12, 1, 72, "ore"),
                     _ent("soil_moisture_entity", "Sensore umidità terreno", "sensor",
                          "Se manca, conta solo la pioggia."),
                     _num("soil_threshold_pct", "Terreno bagnato sopra", 60, 0, 100, "%"),
                     _sel("rain_action", "Se è bagnato",
                          [("salta", "Salta l'orario"), ("posticipa", "Posticipa")], "salta"),
                     _num("rain_postpone_hours", "Posticipa di", 24, 1, 168, "ore"),
                 ]),
        _section("Bilancio idrico", "⚖️",
                 "Alternativa alla regola pioggia: stima più fine da pioggia passata, prevista "
                 "e temperatura. Spento di base; se acceso sostituisce la regola semplice.", [
                     _f("water_balance_enabled", "Bilancio idrico attivo", "bool", False),
                     _ent("past_rain_entity", "Pioggia passata", "sensor"),
                     _ent("temperature_entity", "Temperatura esterna", "sensor"),
                     _num("balance_threshold_mm", "Salta sopra", 4, 0, 100, "mm", step=0.1),
                     _num("balance_capacity_mm", "Capacità del terreno", 15, 0, 200, "mm", step=0.5),
                     _num("balance_forecast_weight_pct", "Peso della pioggia prevista", 80, 0, 100, "%"),
                     _num("balance_et_factor", "Fattore evaporazione", 1, 0, 3, "", step=0.1),
                     _num("balance_lookback_days", "Giorni di pioggia passata", 2, 0, 14, "giorni", step=0.5),
                 ]),
        _section("Avvisi e sicurezze", "⏰", "", [
                     _num("pre_start_warning_minutes", "Avvisa prima dell'avvio", 3, 0, 60,
                          "minuti", desc="Notifica con Avvia ora, +10, +30 e Annulla. 0 = nessun avviso."),
                     _notify(),
                     _num("max_minutes_per_zone", "Durata massima per zona", 240, 1, 480,
                          "minuti", desc="Tetto di sicurezza: oltre, la valvola si chiude comunque."),
                     _num("pause_timeout_minutes", "Pausa troppo lunga: annulla dopo", 60, 0, 1440,
                          "minuti", desc="0 = mai."),
                     _ent("battery_entity", "Batteria del timer", "sensor",
                          "Facoltativo: avvisa se il timer si sta scaricando."),
                     _sel("season_reset_month", "Azzera il riepilogo stagione",
                          [(0, "Solo a mano"), (1, "1° gennaio"), (3, "1° marzo"), (4, "1° aprile")], 0,
                          "Litri stimati, minuti e cicli per zona."),
                 ]),
        _section("Anomalia portata / possibile perdita", "🚨",
                 "Solo segnalazione, nessuna chiusura automatica in più. "
                 "Serve un sensore di portata o consumo.", [
                     _f("flow_anomaly_enabled", "Controllo attivo", "bool", False),
                     _ent("flow_sensor_entity", "Sensore acqua", "sensor"),
                     _sel("flow_sensor_type", "Tipo di sensore",
                          [("portata", "Portata giardino"), ("consumo", "Consumo giardino")], "portata"),
                     _f("flow_anomaly_notify", "Avvisa in caso di anomalia", "bool", True),
                     _num("flow_idle_threshold_lpm", "Flusso fuori irrigazione sopra", 0.5, 0, 500,
                          "L/min", step=0.1),
                     _num("flow_idle_minutes", "Per almeno", 5, 0, 1440, "minuti"),
                     _num("flow_deviation_pct", "Scostamento dalla portata attesa", 50, 0, 500, "%"),
                     _num("flow_grace_seconds", "Attesa iniziale", 60, 0, 3600, "secondi"),
                     _num("flow_max_continuous_minutes", "Flusso continuo massimo", 0, 0, 1440,
                          "minuti", desc="0 = usa il tetto di durata per zona."),
                 ]),
        _section("Acqua casa", "🚰",
                 "Sensori facoltativi: compila solo quelli che hai. Senza sensori, nessuna notifica.", [
                     _ent("home_water.salt_entity", "Livello sale addolcitore", "sensor"),
                     _num("home_water.salt_low_threshold_pct", "Sale basso sotto", 20, 0, 100, "%"),
                     _ent("home_water.house_consumption_entity", "Consumo acqua casa", "sensor"),
                     _ent("home_water.garden_consumption_entity", "Consumo acqua giardino", "sensor"),
                     _num("home_water.flow_threshold_lph", "Consumo alto sopra", 100, 0, 10000, "L/h"),
                     _num("home_water.flow_duration_minutes", "Per almeno", 60, 1, 1440, "minuti"),
                     _f("home_water.night_start", "Notte: dalle", "time", "01:00"),
                     _f("home_water.night_end", "Notte: alle", "time", "05:00"),
                     _num("home_water.night_flow_threshold_lph", "Flusso notturno sopra", 5, 0, 1000,
                          "L/h", step=0.5),
                     _num("home_water.night_duration_minutes", "Per almeno (notte)", 30, 1, 720, "minuti"),
                     _ent("home_water.pump_entity", "Pompa", ["switch", "binary_sensor"],
                          "Con la sua potenza, per segnalare marcia lunga o avviamenti frequenti."),
                     _ent("home_water.pump_power_entity", "Potenza pompa", "sensor"),
                     _num("home_water.pump_power_threshold_w", "Pompa accesa sopra", 20, 0, 5000, "W"),
                     _num("home_water.pump_max_run_minutes", "Marcia massima", 30, 1, 1440, "minuti"),
                     _num("home_water.pump_max_starts", "Avviamenti massimi", 6, 1, 100, "", integer=True),
                     _num("home_water.pump_starts_window_minutes", "Nella finestra di", 60, 5, 1440, "minuti"),
                     _notify("home_water.notify_service"),
                 ]),
    ]


APPLIANCE_TYPES = [
    ("washer", "Lavatrice"), ("dryer", "Asciugatrice"), ("dishwasher", "Lavastoviglie"),
    ("oven", "Forno"), ("fridge", "Frigo"), ("freezer", "Congelatore"),
    ("microwave", "Microonde"), ("water_softener", "Addolcitore"),
    ("sewage_pump", "Pompa"), ("generic", "Generico"),
]

APPLIANCE_OPTIONAL = (
    "running_entity", "state_entity", "energy_entity", "finish_entity",
    "progress_entity", "image_url", "door_entity", "temperature_entity",
    "salt_level_entity", "power_entity", "running_values", "start_entity",
    "pause_entity", "stop_entity", "control_entities", "remote_control_entity",
    "info_entities", "notify_service", "product_entities",
    "product_alarm_values", "maintenance_entities", "maintenance_alarm_values",
    "typical_power_w", "offline_delay_minutes", "offline_entities",
    "energy_price_eur_kwh", "program_entity",
) + tuple(f"maintenance_task_{s}_{k}" for s in range(1, 5)
          for k in ("name", "interval_days", "interval_cycles"))
HOME_OPTIONAL = ("home_power_entity", "notify_service",
                 "offline_default_delay_minutes", "energy_price_eur_kwh")
CLIMATE_OPTIONAL = ("power_entity",)


def _appliance_schema(kind):
    if kind == "home":
        return [
            _section("Gestione carichi Casa", "⚡",
                     "Se la casa consuma troppo, mettiamo in pausa — non spegniamo — "
                     "chi può aspettare, poi riprendiamo da soli.", [
                         _f("name", "Nome", "text", "Casa", optional=False),
                         _ent("home_power_entity", "Consumo totale casa", "sensor",
                              "Senza sensore la gestione carichi resta ferma."),
                         _num("max_power_w", "Potenza massima del contatore", 4500, 500, 30000, "W"),
                         _num("threshold_pct", "Intervieni sopra", 90, 10, 100, "%",
                              desc="Della potenza massima."),
                         _num("over_minutes", "Dopo", 2, 0, 120, "minuti",
                              desc="Sopra soglia prima di mettere in pausa."),
                         _num("under_minutes", "Riprendi dopo", 5, 0, 120, "minuti",
                              desc="Sotto soglia prima di riprendere."),
                         _notify(),
                         _num("load_log_size", "Storico decisioni", 50, 10, 500, "eventi",
                              integer=True, desc="Pause e riprese recenti, per capire cosa è successo."),
                     ]),
            _section("Costi e allarmi generali", "💶", "", [
                         _num("energy_price_eur_kwh", "Tariffa energia", None, 0, 10, "€/kWh",
                              step=0.0001, optional=True,
                              desc="Per il costo di ogni ciclo. Vuota = costo non mostrato. "
                                   "Ogni elettrodomestico può avere la sua."),
                         _num("offline_default_delay_minutes", "Sensore offline: avvisa dopo",
                              None, 0, 1440, "minuti", optional=True,
                              desc="Vale per tutti; il singolo elettrodomestico può cambiarlo."),
                     ]),
        ]
    if kind == "climate":
        return [
            _section("Climatizzatore", "❄️",
                     "Pausa, non arresto, dove possibile: il climatizzatore viene "
                     "messo in pausa e ripreso da solo.", [
                         _f("name", "Nome", "text", "", optional=False),
                         _ent("climate_entity", "Climatizzatore", "climate", optional=False),
                         _ent("power_entity", "Consumo istantaneo", "sensor"),
                         _f("load_pausable", "Può essere messo in pausa", "bool", True),
                         _num("load_priority", "Priorità", 30, 1, 999, "", integer=True,
                              desc="1 = più importante, si pausa per ultimo."),
                         _num("typical_power_w", "Potenza tipica", 1200, 0, 10000, "W"),
                     ]),
        ]
    maintenance = []
    for slot in range(1, 5):
        maintenance += [
            _f(f"maintenance_task_{slot}_name", f"Manutenzione {slot}: nome", "text", "",
               optional=True),
            _num(f"maintenance_task_{slot}_interval_days", f"Manutenzione {slot}: ogni",
                 None, 1, 3650, "giorni", integer=True, optional=True),
            _num(f"maintenance_task_{slot}_interval_cycles", f"Manutenzione {slot}: oppure ogni",
                 None, 1, 100000, "cicli", integer=True, optional=True),
        ]
    return [
        _section("Elettrodomestico", "🧺",
                 "Sensori, comandi, notifiche e manutenzione di questa macchina. "
                 "Le sezioni che non servono restano chiuse.", [
                     _f("name", "Nome", "text", "", optional=False),
                     _sel("appliance_type", "Tipo", APPLIANCE_TYPES, "washer"),
                     _f("image_url", "Immagine (indirizzo)", "text", "", optional=True),
                 ]),
        _section("Come capiamo che sta lavorando", "🔎",
                 "Almeno una sorgente; le altre sono facoltative e migliorano stime e card.", [
                     _ent("running_entity", "Sensore in funzione", "binary_sensor"),
                     _ent("state_entity", "Stato macchina", "sensor"),
                     _ent("power_entity", "Consumo istantaneo", "sensor"),
                     _ent("energy_entity", "Energia totale", "sensor"),
                     _ent("finish_entity", "Fine stimata", "sensor"),
                     _ent("progress_entity", "Avanzamento", "sensor"),
                     _ent("program_entity", "Programma attivo", ["sensor", "select"],
                          "Per imparare durata ed energia abituali di ogni programma."),
                     _f("running_values", "Stati che significano «in funzione»", "text", "",
                        "Separati da virgola. Vuoto = valori predefiniti.", optional=True),
                 ]),
        _section("Comandi dalla card", "🎛️",
                 "Se il controllo remoto è spento sulla macchina, la card mostra solo il monitoraggio.", [
                     _ent("start_entity", "Avvio", ["button", "switch"]),
                     _ent("pause_entity", "Pausa", ["button", "switch"]),
                     _ent("stop_entity", "Arresto", ["button", "switch"]),
                     _ent("remote_control_entity", "Controllo remoto attivo",
                          ["binary_sensor", "switch"]),
                     _ents("control_entities", "Altri comandi",
                           ["select", "switch", "number", "button", "input_select",
                            "input_boolean", "input_number"]),
                     _ents("info_entities", "Informazioni in card",
                           ["sensor", "binary_sensor", "switch", "select", "number"]),
                 ]),
        _section("Notifiche", "🔔", "", [
                     _f("notify_start", "Notifica avvio ciclo", "bool", False),
                     _f("notify_finish", "Notifica fine ciclo", "bool", False),
                     _notify(),
                 ]),
        _section("Prodotti e manutenzione", "🧴", "", [
                     _ents("product_entities", "Manca qualcosa", ["binary_sensor", "sensor"],
                           "Sensori di mancanza prodotti, se la macchina li espone "
                           "(detersivo, ammorbidente, sale, brillantante)."),
                     _f("product_alarm_values", "Stati di mancanza", "text", "",
                        "Separati da virgola. Vuoto = predefiniti.", optional=True),
                     _f("product_reminder_24h", "Ricorda ogni 24 ore", "bool", False,
                        "Se l'allarme prodotti o manutenzione persiste."),
                     _ents("maintenance_entities", "Sensori manutenzione",
                           ["binary_sensor", "sensor"]),
                     _num("maintenance_threshold", "Manutenzione sopra", 0, 0, 100, "cicli"),
                     _f("maintenance_alarm_values", "Stati manutenzione dovuta", "text", "",
                        "Separati da virgola. Vuoto = predefiniti.", optional=True),
                     _f("maintenance_reminder_notify", "Avvisa per manutenzione a intervallo",
                        "bool", True),
                 ] + maintenance),
        _section("Cicli abituali e anomalie", "📈", "", [
                     _f("learning_enabled", "Impara i cicli abituali", "bool", True,
                        "Durata ed energia tipiche, per programma."),
                     _f("anomaly_notify", "Avvisa se un ciclo è anomalo", "bool", True,
                        "Solo dopo abbastanza cicli osservati: niente allarmi a caso."),
                     _num("anomaly_min_samples", "Cicli minimi osservati", 5, 1, 100, "",
                          integer=True),
                     _num("anomaly_duration_tolerance_pct", "Tolleranza durata", 30, 0, 500, "%"),
                     _num("anomaly_energy_tolerance_pct", "Tolleranza energia", 40, 0, 500, "%"),
                 ]),
        _section("Gestione carichi per questa macchina", "⚡", "", [
                     _f("load_pausable", "Può essere messa in pausa", "bool", False,
                        "Pausa, non arresto, dove possibile."),
                     _num("load_priority", "Priorità", 100, 1, 999, "", integer=True,
                          desc="1 = più importante, si pausa per ultima."),
                     _num("typical_power_w", "Potenza tipica", None, 0, 10000, "W", optional=True),
                 ]),
        _section("Frigo, congelatore, addolcitore e pompa", "🧊",
                 "Sezioni che contano solo per quei tipi.", [
                     _ent("temperature_entity", "Temperatura", "sensor"),
                     _num("temp_alarm_c", "Temperatura troppo alta sopra", -12, -30, 30, "°C", step=0.5),
                     _num("temp_alarm_delay_minutes", "Per almeno", 30, 0, 1440, "minuti"),
                     _ent("door_entity", "Porta aperta", "binary_sensor"),
                     _num("door_alarm_delay_minutes", "Porta aperta troppo a lungo dopo", 5, 0, 240, "minuti"),
                     _f("notify_cold_alarm", "Avvisa per temperatura/porta", "bool", True),
                     _ent("salt_level_entity", "Livello sale addolcitore", "sensor"),
                     _num("salt_alarm_pct", "Sale sotto", 20, 0, 100, "%"),
                     _num("pump_long_run_minutes", "Pompa in marcia troppo a lungo dopo", 10, 0, 1440, "minuti"),
                     _num("pump_max_starts_hour", "Avviamenti pompa massimi all'ora", 6, 0, 120, ""),
                     _f("notify_utility_alarm", "Avvisa per sale/pompa", "bool", True),
                 ]),
        _section("Sensore offline e costi", "📴", "", [
                     _f("offline_alarm_enabled", "Avvisa se un sensore tace", "bool", False),
                     _num("offline_delay_minutes", "Avvisa dopo", None, 0, 1440, "minuti",
                          optional=True, desc="Vuoto = valore Casa."),
                     _ents("offline_entities", "Sensori da sorvegliare",
                           ["sensor", "binary_sensor", "switch", "climate"]),
                     _num("energy_price_eur_kwh", "Tariffa energia di questa macchina", None,
                          0, 10, "€/kWh", step=0.0001, optional=True,
                          desc="Vuota = tariffa Casa."),
                 ]),
        _section("Avanzate: rilevamento ciclo dal consumo", "⚙️", "", [
                     _num("power_start_w", "Ciclo iniziato sopra", 10, 0, 5000, "W"),
                     _num("power_end_w", "Ciclo finito sotto", 3, 0, 5000, "W"),
                     _num("finish_delay_minutes", "Conferma fine dopo", 2, 0, 120, "minuti"),
                     _num("min_cycle_minutes", "Durata minima di un ciclo", 1, 0, 120, "minuti"),
                 ]),
    ]


# Chiavi opzioni Habix Insights: modulo Clima (contratto integrazione)
# e modulo Energia/Prezzi (nomi Indici Energia verbatim, migrazione
# 0.2.0). La pagina mostra tutte queste chiavi; il salvataggio
# preserva ogni altra chiave presente nelle opzioni.
INSIGHTS_CLIMATE_KEYS = (
    "climate_zones", "boiler_sensor", "heat_pumps", "outdoor_entity",
    "pump_power_w", "pump_power_sensor", "pump_energy_sensor",
    "electricity_price_eur_kwh", "gas_price_eur_smc",
    "electricity_price_entity", "gas_price_entity", "sample_interval_min",
    "stove_zone_entity", "stove_rise_c_30min",
)
INSIGHTS_ENERGY_KEYS = (
    "prezzo_luce", "quota_luce", "quota_indicizzata_luce",
    "consumo_luce_kwh", "spread_luce", "prezzo_gas", "quota_gas",
    "quota_indicizzata_gas", "consumo_gas_smc", "spread_gas",
    "scadenza_tariffa_luce", "scadenza_tariffa_gas",
    "consumo_luce_entity", "consumo_gas_entity",
    "anticipo_scadenza_giorni", "notify_service", "tipo_tariffa_luce",
    "tipo_tariffa_gas", "scadenza_alternativa_luce",
    "scadenza_alternativa_gas", "comune", "cap",
    "consumo_annuo_luce_kwh", "consumo_annuo_gas_smc",
    "proposte_arera_attive", "tipo_proposte",
    "soglia_risparmio_proposte_eur", "penale_recesso_luce_eur",
    "penale_recesso_gas_eur", "potenza_avvio_w", "durata_avvio_minuti",
    "ore_confronto_avvio", "billy_entity", "months",
    "consumo_giornaliero_luce_entity", "consumo_giornaliero_gas_entity",
)
# Facoltativi Energia svuotati = None esplicito nelle opzioni (contratto
# Indici: così non risorgono dai dati iniziali). Le sorgenti Clima
# svuotate restano "" come nel flusso nativo Insights.
INSIGHTS_NONE_KEYS = frozenset({
    "tipo_tariffa_luce", "tipo_tariffa_gas", "scadenza_tariffa_luce",
    "scadenza_tariffa_gas", "scadenza_alternativa_luce",
    "scadenza_alternativa_gas", "consumo_luce_entity",
    "consumo_gas_entity", "notify_service", "comune", "cap",
    "consumo_giornaliero_luce_entity",
    "consumo_giornaliero_gas_entity",
    "billy_entity",
})


def _insights_tariffa(p):
    luce = p == "luce"
    unit = "€/kWh" if luce else "€/Smc"
    index = "PUN" if luce else "PSV"
    return [
        _sel(f"tipo_tariffa_{p}", "Tipo di tariffa attuale",
             [("", "Automatico"), ("fissa", "Fissa"),
              ("indicizzata", "Indicizzata")], "",
             "«Automatico» lo deduce solo se è inequivocabile dai dati qui sotto."),
        _num(f"prezzo_{p}", "Prezzo fisso", None, 0, 2 if luce else 5,
             unit, step=0.0001, optional=True,
             desc="Attuale se la tua tariffa è fissa; offerta da valutare "
                  "se sei indicizzato. Vuoto = confronto non disponibile."),
        _num(f"quota_{p}", "Quota fissa della tariffa fissa", None, 0, 100,
             "€/mese", step=0.01, optional=True,
             desc="La parte che paghi ogni mese, consumi o no."),
        _num(f"spread_{p}", "Spread indicizzato", None, 0, 1, unit,
             step=0.0001, optional=True,
             desc=f"Quanto si aggiunge al {index}: attuale se sei "
                  "indicizzato, alternativo se sei fisso."),
        _num(f"quota_indicizzata_{p}",
             "Quota fissa della tariffa indicizzata", None, 0, 100,
             "€/mese", step=0.01, optional=True,
             desc="Vuoto = uguale alla quota della fissa."),
        _date(f"scadenza_tariffa_{p}", "Scadenza tariffa attuale",
              "Vuoto = nessun promemoria di scadenza."),
        _date(f"scadenza_alternativa_{p}", "Scadenza alternativa da valutare",
              "Facoltativa: fine validità dell'offerta alternativa."),
        _ent(f"consumo_{p}_entity", "Sensore del consumo mensile", "sensor",
             f"Se hai un sensore con i {'kWh' if luce else 'Smc'} del mese, "
             "usiamo quello vero.", searchable=True),
        _ent(f"consumo_giornaliero_{p}_entity",
             "Sensore consumo giornaliero reale", "sensor",
             f"{'kWh' if luce else 'Smc'} di un giorno da qualsiasi "
             "fornitore o integrazione, anche pubblicato retrodatato: "
             "conta la data del periodo se il sensore la dichiara. "
             "Usato per consumo reale, media e confronto.",
             searchable=True),
        _num(f"consumo_{p}_{'kwh' if luce else 'smc'}",
             "Oppure consumo tipico mensile", None, 0,
             10000 if luce else 5000,
             "kWh/mese" if luce else "Smc/mese", step=1, optional=True,
             desc="Usato se non c'è il sensore. Vuoto = solo differenza "
                  "di prezzo, senza stima in euro."),
        _num(f"consumo_annuo_{p}_{'kwh' if luce else 'smc'}",
             "Consumo annuo per le proposte", None, 0,
             100000 if luce else 50000,
             "kWh/anno" if luce else "Smc/anno", step=1, optional=True,
             desc="Vuoto = consumo mensile × 12."),
    ]


def _insights_schema():
    return [
        _section("Sorgenti Clima", "🌡️",
                 "Le sorgenti che l'analisi segue: scegli tu zone, caldaia, "
                 "pompe di calore e meteo. Niente viene assunto in silenzio: "
                 "senza una sorgente, quel dato resta dichiarato mancante.", [
                     _ents("climate_zones", "Zone riscaldamento", "climate",
                           "Le zone con termosifoni da seguire.",
                           searchable=True),
                     _ent("boiler_sensor", "Sensore richiesta caldaia",
                          "binary_sensor",
                          "Dice quando la casa chiede calore alla caldaia. "
                          "Le ore caldaia sono ore di richiesta stimata, "
                          "non fiamma reale.", searchable=True),
                     _ents("heat_pumps", "Pompe di calore / climatizzatori",
                           "climate", searchable=True),
                     _ent("outdoor_entity", "Meteo / temperatura esterna",
                          ["weather", "sensor"], searchable=True),
                     _ent("pump_power_sensor", "Potenza pompe (sensore)",
                          "sensor",
                          "Facoltativo: con il sensore reale il consumo "
                          "pompe non è più una stima.", searchable=True),
                     _ent("pump_energy_sensor", "Energia pompe (sensore)",
                          "sensor", "Facoltativo.", searchable=True),
                     _num("pump_power_w", "Potenza tipica pompe", 1200, 0,
                          10000, "W", step=10,
                          desc="Usata per stimare il consumo finché non "
                               "c'è un sensore energia reale."),
                     _ent("stove_zone_entity", "Zona della stufa a legna",
                          "climate",
                          "Facoltativo: senza sonda, la stufa è stimata "
                          "dalla salita di temperatura di questa zona "
                          "mentre caldaia e pompe sono ferme. Vuoto = "
                          "nessuna stima stufa.", searchable=True),
                     _num("stove_rise_c_30min", "Salita minima stufa",
                          0.5, 0.2, 2, "°C/30 min", step=0.1,
                          desc="Soglia prudente: sotto, stato incerto."),
                     _num("sample_interval_min", "Campiona ogni", 1, 1, 30,
                          "minuti", integer=True),
                 ]),
        _section("Energia e prezzi", "💶",
                 "Prezzi per stimare i costi dell'analisi. Puoi indicarli "
                 "a mano oppure farli leggere da un sensore: il sensore, "
                 "se c'è, vince sul valore a mano.", [
                     _num("electricity_price_eur_kwh", "Prezzo luce",
                          None, 0, 5, "€/kWh", step=0.001, optional=True),
                     _ent("electricity_price_entity",
                          "Sensore prezzo luce", "sensor", searchable=True),
                     _num("gas_price_eur_smc", "Prezzo gas", None, 0, 10,
                          "€/Smc", step=0.001, optional=True),
                     _ent("gas_price_entity", "Sensore prezzo gas", "sensor",
                          searchable=True),
                 ]),
        _section("Luce — la tua tariffa", "💡",
                 "Dichiara la tariffa attuale e l'alternativa dell'altro "
                 "tipo da valutare. I dati li trovi in bolletta, nella "
                 "parte «spesa per la materia energia». Tutti i campi "
                 "sono facoltativi: vuoto = quel confronto non viene "
                 "mostrato.", _insights_tariffa("luce")),
        _section("Gas — la tua tariffa", "🔥",
                 "Come per la luce, con i dati della bolletta gas "
                 "(«spesa per la materia gas»).", _insights_tariffa("gas")),
        _section("Proposte cambio offerta", "🔀",
                 "Migliori alternative dagli Open Data del Portale Offerte "
                 "ARERA, ordinate per costo totale annuo, non per prezzo "
                 "unitario.", [
                     _f("proposte_arera_attive", "Proposte attive", "bool",
                        True),
                     _f("comune", "Comune della fornitura", "text", "",
                        "Serve per escludere offerte non attivabili da te. "
                        "Vuoto = proposte non disponibili.", optional=True),
                     _f("cap", "CAP", "text", "",
                        "Facoltativo, aiuta il filtro territoriale.",
                        optional=True),
                     _sel("tipo_proposte", "Tipi di proposta",
                          [("tutte", "Tutte"), ("fisse", "Solo fisse"),
                           ("indicizzate", "Solo indicizzate")], "tutte"),
                     _num("soglia_risparmio_proposte_eur",
                          "Avvisa solo se risparmi almeno", None, 0, 10000,
                          "€/anno", step=1, optional=True,
                          desc="Risparmio primo anno stimato, penale "
                               "attuale inclusa se inserita."),
                     _num("penale_recesso_luce_eur",
                          "Penale recesso contratto luce attuale", None, 0,
                          10000, "€", step=1, optional=True,
                          desc="Vuoto = non inclusa; 0 = nessuna penale."),
                     _num("penale_recesso_gas_eur",
                          "Penale recesso contratto gas attuale", None, 0,
                          10000, "€", step=1, optional=True,
                          desc="Di regola nessuna per il gas. Vuoto = non "
                               "inclusa; 0 = nessuna penale."),
                 ]),
        _section("Avvisi e scadenze", "🔔",
                 "Avvisi senza ripetizioni: quando l'alternativa o una "
                 "proposta inizia a convenire, e quando una tariffa sta "
                 "per scadere.", [
                     _notify(desc="«Nessuno» = nessun avviso, i dati "
                                  "restano solo da consultare.",
                             searchable=True),
                     _num("anticipo_scadenza_giorni",
                          "Avvisa della scadenza con questo anticipo", 30,
                          1, 365, "giorni", integer=True,
                          desc="Vale per luce e gas. L'avviso parte una "
                               "sola volta."),
                 ]),
        _section("Costo di avvio elettrodomestico", "🧺",
                 "Quanto costa far partire ora un elettrodomestico "
                 "rispetto alle ore successive. Con tariffa fissa il "
                 "risparmio è zero, perché il prezzo non cambia con "
                 "l'ora.", [
                     _num("potenza_avvio_w", "Potenza media del ciclo",
                          None, 0, 20000, "W", step=10, optional=True,
                          desc="Vuoto = costo di avvio non disponibile."),
                     _num("durata_avvio_minuti", "Durata del ciclo", None,
                          0, 1440, "minuti", step=1, optional=True,
                          desc="Vuoto = costo di avvio non disponibile."),
                     _num("ore_confronto_avvio",
                          "Confronta l'avvio nelle prossime", 24, 1, 48,
                          "ore", integer=True),
                 ]),
        _section("Storico e bollette", "📈",
                 "Quanti mesi di andamento tenere in vista. I prezzi di "
                 "mercato arrivano dalle fonti ufficiali: PUN dal GME "
                 "per la luce, PSV da ARERA per il gas.", [
                     _sel("months", "Mesi di storico",
                          [(12, "12 mesi"), (24, "24 mesi"),
                           (36, "36 mesi")], 24),
                     _ent("billy_entity", "Sensore bollette (Billy)",
                          "sensor",
                          "Facoltativo: collega i costi veri delle "
                          "bollette, se lo hai.", searchable=True),
                 ]),
    ]


def schema_for(page, kind=None):
    if page == "smart_basket":
        return _smart_schema()
    if page == "fracarro":
        return _fracarro_schema()
    if page == "caleffi":
        return _caleffi_schema()
    if page == "water":
        return _water_schema()
    if page == "appliance":
        return _appliance_schema(kind or "appliance")
    if page == "insights":
        return _insights_schema()
    raise KeyError(page)


def _fields(schema):
    return [f for section in schema for f in section["fields"]]


def _get(config, key):
    cur = config
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None, False
        cur = cur[part]
    return cur, True


def _set(config, key, value):
    parts = key.split(".")
    cur = config
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def effective(page, data, options, seed=None, kind=None):
    """Configurazione effettiva per la pagina (mai segreti)."""
    data = copy.deepcopy(data or {})
    options = copy.deepcopy(options or {})
    if page == "water":
        cfg = {**data, **options}
    elif page == "fracarro":
        cfg = {**options, "host": data.get("host", ""), "port": data.get("port", 50080)}
    elif page == "smart_basket":
        cfg = {**(seed or {}), **options}
        # notify_service singolo legacy -> lista
        if not cfg.get("notify_services") and cfg.get("notify_service"):
            raw = cfg["notify_service"]
            cfg["notify_services"] = raw if isinstance(raw, list) else [raw]
    else:
        cfg = {**data, **options}
    # Mai segreti nella view, qualunque chiave arrivi.
    for secret in ("code", "password", "token", "api_key"):
        cfg.pop(secret, None)
    return cfg


def view(page, data, options, seed=None, kind=None, admin_ids=None):
    cfg = effective(page, data, options, seed, kind)
    if page == "fracarro":
        for key in ("arm_users", "disarm_users"):
            if key not in cfg:
                cfg[key] = list(admin_ids or [])
        if "exclude_users" not in cfg:
            cfg["exclude_users"] = list(cfg.get("disarm_users") or [])
    out = {}
    for field in _fields(schema_for(page, kind)):
        value, present = _get(cfg, field["key"])
        if not present or value is None:
            value = copy.deepcopy(field.get("default"))
            if value is None:
                value = "" if field["kind"] in (
                    "text", "entity", "notify", "time", "date") else None
        _set(out, field["key"], copy.deepcopy(value))
    if page == "insights":
        # Normalizza valori ereditati (dati iniziali Indici/Insights)
        # così la pagina mostra sempre valori salvabili.
        if str(out.get("months")) not in ("12", "24", "36"):
            out["months"] = 24
        else:
            out["months"] = int(out["months"])
        for key in ("tipo_tariffa_luce", "tipo_tariffa_gas"):
            if out.get(key) not in ("fissa", "indicizzata"):
                out[key] = ""
        if out.get("tipo_proposte") not in ("tutte", "fisse", "indicizzate"):
            out["tipo_proposte"] = "tutte"
        out["proposte_arera_attive"] = bool(out.get("proposte_arera_attive"))
        for key, low, high, default in (
                ("ore_confronto_avvio", 1, 48, 24),
                ("anticipo_scadenza_giorni", 1, 365, 30),
                ("sample_interval_min", 1, 30, 1)):
            try:
                out[key] = max(low, min(high, int(out[key])))
            except (TypeError, ValueError):
                out[key] = default
        for key in ("climate_zones", "heat_pumps"):
            value = out.get(key)
            out[key] = [v for v in value if isinstance(v, str)] \
                if isinstance(value, list) else []
        for key in INSIGHTS_NONE_KEYS | {
                "boiler_sensor", "outdoor_entity", "pump_power_sensor",
                "pump_energy_sensor", "electricity_price_entity",
                "gas_price_entity"}:
            if not isinstance(out.get(key), str):
                out[key] = ""
    if page == "water":
        modules = out.get("modules") or {}
        if not modules.get("irrigation") and not modules.get("home_water"):
            modules["irrigation"] = True
        out["modules"] = modules
        out["zones"] = out.get("zones") or []
        out["schedules"] = out.get("schedules") or []
    return out


# ------------------------------------------------------------- validazione

def _clean_field(field, value, ctx):
    kind = field["kind"]
    label = field["label"]
    if kind == "bool":
        if not isinstance(value, bool):
            return None, f"«{label}» non valido."
        return value, None
    if kind == "number":
        if value in (None, ""):
            if field.get("optional"):
                return None, None
            return None, f"«{label}» è obbligatorio."
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None, f"«{label}» deve essere un numero."
        if not math.isfinite(value) or value < field["min"] or value > field["max"]:
            return None, f"«{label}» deve stare tra {field['min']} e {field['max']}."
        if field.get("integer"):
            if int(value) != value:
                return None, f"«{label}» deve essere un numero intero."
            return int(value), None
        return float(value), None
    if kind == "text":
        if value is None:
            value = ""
        if not isinstance(value, str) or len(value) > 500:
            return None, f"«{label}» non valido."
        value = value.strip()
        if not value and not field.get("optional"):
            return None, f"«{label}» è obbligatorio."
        return value, None
    if kind == "time":
        if not isinstance(value, str) or not _TIME_RE.match(value.strip()):
            return None, f"«{label}» deve essere un orario."
        return value.strip()[:5], None
    if kind == "date":
        if value in (None, ""):
            if field.get("optional"):
                return "", None
            return None, f"«{label}» è obbligatoria."
        try:
            return datetime.date.fromisoformat(str(value).strip()).isoformat(), None
        except ValueError:
            return None, f"«{label}» non è una data valida."
    if kind == "select":
        allowed = [o["value"] for o in field["options"]]
        if value not in allowed:
            return None, f"«{label}» non valido."
        return value, None
    if kind == "entity":
        if value in (None, ""):
            if field.get("optional"):
                return "", None
            return None, f"Scegli «{label}»."
        if not isinstance(value, str) or not _ENTITY_RE.match(value) \
                or value.split(".")[0] not in field["domains"]:
            return None, f"«{label}» non è un'entità valida."
        return value, None
    if kind == "entities":
        if not isinstance(value, list):
            return None, f"«{label}» non valido."
        out = []
        for item in value:
            if not isinstance(item, str) or not _ENTITY_RE.match(item) \
                    or item.split(".")[0] not in field["domains"]:
                return None, f"«{label}» contiene un'entità non valida."
            if item not in out:
                out.append(item)
        return out, None
    if kind == "notify":
        if value in (None, ""):
            return "", None
        if not isinstance(value, str):
            return None, f"«{label}» non valido."
        name = value.strip()
        if not name.startswith("notify."):
            name = f"notify.{name}"
        if not _NOTIFY_RE.match(name):
            return None, f"«{label}» non valido."
        return name, None
    if kind == "notify_list":
        if not isinstance(value, list):
            return None, f"«{label}» non valido."
        out = []
        for item in value:
            clean, error = _clean_field({"label": label, "kind": "notify"}, item, ctx)
            if error or not clean:
                return None, f"«{label}» contiene un destinatario non valido."
            if clean not in out:
                out.append(clean)
        return out, None
    if kind == "users":
        if not isinstance(value, list) or any(not isinstance(u, str) for u in value):
            return None, f"«{label}» non valido."
        known = set(ctx.get("user_ids") or [])
        out = []
        for user in value:
            if known and user not in known:
                return None, f"«{label}» contiene un utente sconosciuto."
            if user not in out:
                out.append(user)
        return out, None
    if kind == "zones":
        return _clean_zones(value)
    if kind == "schedules":
        return _clean_schedules(value, ctx)
    return None, f"«{label}» non valido."


def _slug(text):
    slug = re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_")
    return slug or "zona"


def _clean_zones(value):
    if not isinstance(value, list) or len(value) > 32:
        return None, "Zone non valide."
    out, ids = [], set()
    for zone in value:
        if not isinstance(zone, dict):
            return None, "Zona non valida."
        name = str(zone.get("name") or "").strip()
        valve = zone.get("valve") or ""
        if not name:
            return None, "Ogni zona deve avere un nome."
        if not _ENTITY_RE.match(str(valve)) or str(valve).split(".")[0] not in ("valve", "switch"):
            return None, f"Scegli la valvola della zona «{name}»."
        zone_id = str(zone.get("id") or _slug(name))
        if not re.fullmatch(r"[a-z0-9_]+", zone_id) or zone_id in ids:
            return None, "Zone duplicate o con identificativo non valido."
        ids.add(zone_id)
        clean = {"id": zone_id, "name": name, "valve": valve}
        flow = zone.get("flow_lpm")
        if flow not in (None, "", 0):
            if isinstance(flow, bool) or not isinstance(flow, (int, float)) \
                    or not 0 < flow <= 500:
                return None, f"Portata della zona «{name}» non valida."
            clean["flow_lpm"] = float(flow)
        out.append(clean)
    return out, None


def _clean_schedules(value, ctx):
    if not isinstance(value, list) or len(value) > 64:
        return None, "Orari non validi."
    zone_ids = set(ctx.get("zone_ids") or [])
    out, ids = [], set()
    for schedule in value:
        if not isinstance(schedule, dict):
            return None, "Orario non valido."
        time = str(schedule.get("time") or "")
        if not _TIME_RE.match(time):
            return None, "Ogni orario deve avere un'ora valida."
        weekdays = schedule.get("weekdays") or []
        if not isinstance(weekdays, list) or any(
                isinstance(d, bool) or not isinstance(d, int) or d < 0 or d > 6
                for d in weekdays):
            return None, "Giorni dell'orario non validi."
        mode = schedule.get("mode") or "sequenza"
        if mode not in ("sequenza", "insieme"):
            return None, "Modo orario non valido."
        zones = schedule.get("zones") or {}
        if not isinstance(zones, dict):
            return None, "Minuti per zona non validi."
        clean_zones = {}
        for zone_id, minutes in zones.items():
            if zone_ids and zone_id not in zone_ids:
                return None, "Un orario usa una zona rimossa: aggiorna i minuti."
            if isinstance(minutes, bool) or not isinstance(minutes, (int, float)) \
                    or minutes < 0 or minutes > 1440:
                return None, "Minuti per zona non validi."
            if minutes > 0:
                clean_zones[zone_id] = float(minutes)
        if not clean_zones:
            return None, "Ogni orario deve irrigare almeno una zona."
        schedule_id = str(schedule.get("id") or "")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", schedule_id) or schedule_id in ids:
            return None, "Orari duplicati o senza identificativo."
        ids.add(schedule_id)
        out.append({"id": schedule_id, "time": time[:5],
                    "weekdays": sorted(set(weekdays)), "mode": mode,
                    "enabled": bool(schedule.get("enabled", True)),
                    "zones": clean_zones})
    return out, None


def validate(page, values, kind=None, ctx=None):
    """(valori puliti, errore italiano)."""
    ctx = ctx or {}
    if not isinstance(values, dict):
        return {}, "Valori non validi."
    clean = {}
    # Le zone vanno validate prima degli orari (controllo incrociato).
    fields = _fields(schema_for(page, kind))
    fields.sort(key=lambda f: 0 if f["kind"] == "zones" else 1)
    for field in fields:
        value, _present = _get(values, field["key"])
        cleaned, error = _clean_field(field, value, ctx)
        if error:
            return {}, error
        _set(clean, field["key"], cleaned)
        if field["kind"] == "zones":
            ctx = {**ctx, "zone_ids": [z["id"] for z in cleaned]}
    error = _cross_validate(page, clean, kind)
    if error:
        return {}, error
    return clean, None


def _cross_validate(page, clean, kind):
    if page == "smart_basket":
        url = clean.get("notify_url") or ""
        if url and (not url.startswith("/") or url.startswith("//") or " " in url):
            return "La plancia da aprire deve essere un percorso interno, es. /lista-spesa/spesa."
    if page == "fracarro":
        path = clean.get("notify_open_path") or ""
        if path and (not path.startswith("/") or path.startswith("//") or " " in path):
            return "La plancia da aprire deve essere un percorso interno, es. /dashboard-home-ui."
    if page == "caleffi":
        if clean["max_temp_c"] <= clean["frost_temp_c"]:
            return "«Mai sopra» deve stare sopra la protezione antigelo."
        if clean.get("preheat_enabled") and not clean.get("presence_entity"):
            return "Per assenza e pre-riscaldamento scegli chi è in casa."
    if page == "water":
        modules = clean.get("modules") or {}
        if not modules.get("irrigation") and not modules.get("home_water"):
            return "Almeno un modulo deve restare acceso."
        if modules.get("irrigation") and not clean.get("zones"):
            return "Aggiungi almeno una zona di irrigazione."
    if page == "insights":
        cap = (clean.get("cap") or "").strip()
        if cap and not re.fullmatch(r"\d{5}", cap):
            return "CAP: servono 5 cifre."
        if len((clean.get("comune") or "").strip()) > 80:
            return "Comune non valido."
    if page == "appliance" and kind in (None, "appliance"):
        sources = ("running_entity", "state_entity", "power_entity",
                   "temperature_entity", "door_entity", "salt_level_entity")
        if not any(clean.get(key) for key in sources):
            return "Scegli almeno una sorgente: in funzione, stato, consumo, temperatura, porta o sale."
    return None


def merge(page, data, options, clean, kind=None):
    """Ritorna (nuove_options, aggiornamenti_data).

    Solo le chiavi mostrate vengono riscritte; il resto è preservato.
    """
    options = copy.deepcopy(options or {})
    data = copy.deepcopy(data or {})
    if page == "water":
        # Come l'options flow nativo: copia completa effettiva in options,
        # così un campo svuotato resta svuotato.
        merged = {**data, **options}
        for key, value in clean.items():
            if isinstance(value, dict) and isinstance(merged.get(key), dict):
                merged[key] = {**merged[key], **copy.deepcopy(value)}
            else:
                merged[key] = copy.deepcopy(value)
        # home_water: le chiavi svuotate spariscono (contratto nativo).
        hw = merged.get("home_water") or {}
        merged["home_water"] = {k: v for k, v in hw.items()
                                if v not in (None, "")}
        return merged, {}
    if page == "fracarro":
        data_updates = {"host": clean.pop("host"), "port": clean.pop("port")}
        options.update(copy.deepcopy(clean))
        return options, data_updates
    if page == "appliance":
        optional = {"home": HOME_OPTIONAL, "climate": CLIMATE_OPTIONAL}.get(
            kind, APPLIANCE_OPTIONAL)
        for key, value in clean.items():
            if value in (None, "", []) and key in optional:
                options[key] = None
            else:
                options[key] = copy.deepcopy(value)
        return options, {}
    if page == "insights":
        # Chiavi mostrate in options, resto preservato. Facoltativi
        # Energia svuotati = None esplicito (contratto Indici), così
        # non risorgono dai dati iniziali; sorgenti Clima svuotate
        # restano "" come nel flusso nativo Insights.
        for key, value in clean.items():
            if value == "" and key in INSIGHTS_NONE_KEYS:
                options[key] = None
            else:
                options[key] = copy.deepcopy(value)
        return options, {}
    # smart_basket / caleffi: chiavi mostrate in options, resto preservato.
    for key, value in clean.items():
        options[key] = copy.deepcopy(value)
    return options, {}
