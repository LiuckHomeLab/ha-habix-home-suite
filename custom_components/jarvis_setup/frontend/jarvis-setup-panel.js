// Habix Home Suite v0.6.1 — configurazione raggruppata (solo amministratori).
// Contatore per gli id gradiente SVG dei loghi: lo stesso logo può
// comparire più volte nello stesso rendering (es. card «da configurare»
// duplicata nella sezione nascosta su desktop) e id duplicati fanno
// renderizzare il logo incompleto. Ogni istanza ha il suo id.
let habixLogoSeq = 0;
// Setup guidato nascosto al momento (Luca, 23/12/2026): codice e dati
// restano, basta rimettere true per riattivarlo in UI.
const GUIDED_SETUP_VISIBLE = false;
class HabixHomeSuitePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._step = 0;
    this._modules = new Set(["base"]);
    this._answers = { notify_recipients: [], notify_group_name: "famiglia", todo_entity: "" };
    this._data = null;
    this._plan = null;
    this._result = null;
    this._force = false;
    this._view = "habix";
    this._cat = "tutte";
    this._filter = "tutte";
    this._query = "";
  }
  connectedCallback() { this._render(); }
  set hass(hass) {
    this._hass = hass;
    this._syncMenu();
    if (!this._loaded) { this._loaded = true; this._load(); }
  }
  set narrow(narrow) { this._narrow = narrow; this._syncMenu(); }
  _isNarrow() {
    if (this._narrow !== undefined && this._narrow !== null) return Boolean(this._narrow);
    return window.matchMedia("(max-width: 870px)").matches;
  }
  _menuButton() {
    return `<ha-menu-button></ha-menu-button>
      <button class="menu-fallback" id="menuBtn" aria-label="Apri barra laterale Home Assistant">☰</button>`;
  }
  _syncMenu() {
    const btn = this.shadowRoot?.querySelector("ha-menu-button");
    if (btn) { btn.hass = this._hass; btn.narrow = this._isNarrow(); btn.style.flex = "none"; }
    const bar = this.shadowRoot?.querySelector(".topbar");
    if (bar) bar.classList.toggle("visibile", this._isNarrow());
    const fallback = this.shadowRoot?.querySelector(".menu-fallback");
    if (fallback) {
      fallback.style.display = customElements.get("ha-menu-button") ? "none" : "grid";
      fallback.onclick = () => this.dispatchEvent(
        new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
    }
  }
  async _ws(type, extra = {}) {
    return this._hass.callWS({ type, ...extra });
  }
  async _load() {
    this._render();
    try {
      this._data = await Promise.race([
        this._ws("jarvis_setup/state"),
        new Promise((_, reject) => setTimeout(
          () => reject(new Error("Timeout caricamento pannello (15 s)")), 15000)),
      ]);
      if (this._data.saved.modules.length) this._modules = new Set(this._data.saved.modules);
      Object.assign(this._answers, this._data.saved.answers || {});
    } catch (e) { this._error = String(e.message || e); }
    this._render();
  }
  _esc(s) { return String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
  // Loghi Habix v4 (SVG inline, stessi tracciati dei PNG brand):
  // gradiente #0091c9 -> #673ab7, accento ambra #f5b301, tratto tondo.
  _logo(domain) {
    const L = {
      habix: [["g", 10, "M18 46 L50 18 L82 46"], ["a", 9, "M20 68 Q35 55 50 68 T80 68"], ["f", 9, "M20 84 Q35 71 50 84 T80 84"]],
      smart_basket: [["g", 9.5, "M34 43 C34 22 66 22 66 43"], ["a", 9, "M18 45 H82"], ["g", 9.5, "M25 51 L31 81 H69 L75 51"], ["f", 7.5, "M38 66 Q44 60 50 66 T62 66"]],
      reminder_hub: [["g", 9.5, "M50 27 V19"], ["g", 9.5, "M31 74 V51 C31 34 39 27 50 27 C61 27 69 34 69 51 V74"], ["a", 9, "M23 74 H77"], ["f", 7.5, "M42 83 Q50 90 58 83"]],
      serit_rifiuti: [["g", 9.5, "M40 35 Q50 24 60 35"], ["a", 9, "M19 37 H81"], ["g", 9.5, "M28 47 L33 84 H67 L72 47"], ["f", 8, "M42 58 V72"], ["f", 8, "M58 58 V72"]],
      fracarro_defender: [["g", 9.5, "M50 14 L78 24 V48 C78 68 66 79 50 87 C34 79 22 68 22 48 V24 Z"], ["a", 8.5, "M42.5 43 a7.5 7.5 0 1 0 15 0 a7.5 7.5 0 1 0 -15 0"], ["a", 8.5, "M50 51 V66"]],
      key_vault: [["g", 9.5, "M34 16 a18 18 0 1 0 0.1 0"], ["g", 9.5, "M47 47 L79 79"], ["a", 8.5, "M62 62 V77"], ["a", 8.5, "M74 74 V87"]],
      caleffi_code: [["a", 7.5, "M40 29 Q35 21 40 14"], ["a", 7.5, "M60 29 Q55 21 60 14"], ["g", 9.5, "M31 38 H69 A8 8 0 0 1 77 46 V66 A8 8 0 0 1 69 74 H31 A8 8 0 0 1 23 66 V46 A8 8 0 0 1 31 38 Z"], ["f", 7.5, "M38 47 V65"], ["f", 7.5, "M50 47 V65"], ["f", 7.5, "M62 47 V65"], ["g", 9, "M32 74 V84"], ["g", 9, "M68 74 V84"]],
      indici_energia: [["g", 9.5, "M20 64 L37 48 L51 56 L76 30"], ["a", 9, "M62 29 H77 V44"], ["f", 9, "M18 84 H82"]],
      habix_insights: [["g", 13, "M27 66 V54"], ["g", 13, "M50 66 V40"], ["g", 13, "M73 66 V26"], ["a", 8.5, "M16 83 Q33 71 50 83 T84 83"]],
      appliance_monitor: [["g", 9.5, "M32 18 H68 A10 10 0 0 1 78 28 V72 A10 10 0 0 1 68 82 H32 A10 10 0 0 1 22 72 V28 A10 10 0 0 1 32 18 Z"], ["a", 8, "M61 27 H69"], ["f", 8.5, "M33 57 a17 17 0 1 0 34 0 a17 17 0 1 0 -34 0"], ["a", 7.5, "M39 57 Q44.5 51 50 57 T61 57"]],
      giardino: [["g", 9.5, "M50 13 C63 31 75 44 75 59 C75 74 64 85 50 85 C36 85 25 74 25 59 C25 44 37 31 50 13 Z"], ["a", 8, "M50 75 V57"], ["a", 7.5, "M50 60 Q50 43 66 42 Q65 58 50 60"]],
      home_doctor: [["g", 9.5, "M50 85 C29 69 19 56 19 41 C19 27 29 20 39 22 C45 23 49 28 50 33 C51 28 55 23 61 22 C71 20 81 27 81 41 C81 56 71 69 50 85 Z"], ["a", 8, "M28 52 H40 L45 41 L52 63 L56 52 H72"]],
      habix_shortcuts: [["g", 9.5, "M15 38 A38 38 0 0 1 72 22"], ["g", 9.5, "M43 32 a23 23 0 1 0 .1 0"], ["g", 9, "M48 60 L68 76 H84"], ["c", 0, "M33.5 55 a9.5 9.5 0 1 0 19 0 a9.5 9.5 0 1 0 -19 0"], ["c", 0, "M59.5 76 a8.5 8.5 0 1 0 17 0 a8.5 8.5 0 1 0 -17 0"], ["g", 7, "M86 69 a7 7 0 1 0 .1 0"]],
      jarvis_cards: [["f", 9, "M45 18 H73 A9 9 0 0 1 82 27 V51 A9 9 0 0 1 73 60 H45 A9 9 0 0 1 36 51 V27 A9 9 0 0 1 45 18 Z"], ["b", 0, "M27 40 H55 A9 9 0 0 1 64 49 V73 A9 9 0 0 1 55 82 H27 A9 9 0 0 1 18 73 V49 A9 9 0 0 1 27 40 Z"], ["g", 9.5, "M27 40 H55 A9 9 0 0 1 64 49 V73 A9 9 0 0 1 55 82 H27 A9 9 0 0 1 18 73 V49 A9 9 0 0 1 27 40 Z"], ["a", 8, "M30 56 H52"], ["f", 8, "M30 68 H44"]],
    }[domain];
    if (!L) return "";
    const gid = `habix-grad-${domain}-${++habixLogoSeq}`;
    const paths = L.map(([k, w, d]) => k === "b"
      ? `<path d="${d}" fill="#f4f6f8" stroke="none"/>`
      : k === "c"
      ? `<path d="${d}" fill="#f5b301" stroke="none"/>`
      : `<path d="${d}" fill="none" stroke="${k === "a" ? "#f5b301" : `url(#${gid})`}" stroke-width="${w}"${k === "f" ? ' opacity=".55"' : ""} stroke-linecap="round" stroke-linejoin="round"/>`).join("");
    return `<svg viewBox="0 0 100 100" aria-hidden="true"><defs><linearGradient id="${gid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0091c9"/><stop offset="1" stop-color="#673ab7"/></linearGradient></defs>${paths}</svg>`;
  }

  async _makePlan() {
    const res = await this._ws("jarvis_setup/plan", { modules: [...this._modules], answers: this._answers });
    this._plan = res.plan; this._health = res.health; this._step = 3; this._render();
  }
  async _apply() {
    this._busy = true; this._render();
    try {
      this._result = await this._ws("jarvis_setup/apply",
        { modules: [...this._modules], answers: this._answers, confirm: true, force: this._force });
      this._step = 5;
    } catch (e) { this._error = String(e.message || e); }
    this._busy = false; this._render();
  }
  async _export() {
    const data = await this._ws("jarvis_setup/export", { modules: [...this._modules], answers: this._answers });
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "habix-home-suite.json"; a.click();
  }
  async _import(file) {
    const payload = JSON.parse(await file.text());
    const res = await this._ws("jarvis_setup/import", { payload });
    this._modules = new Set(res.modules); Object.assign(this._answers, res.answers);
    this._step = 1; this._render();
  }
  async _rollback() {
    this._result = await this._ws("jarvis_setup/rollback");
    this._step = 5; this._render();
  }
  _navigate(path) {
    window.history.pushState(null, "", path);
    window.dispatchEvent(new CustomEvent("location-changed"));
  }

  async _openWaste(entryId) {
    this._view = "waste"; this._wasteError = ""; this._wasteSaved = false;
    if (!this._waste || entryId) {
      this._waste = null; this._render();
      try { this._waste = await this._ws("jarvis_setup/waste/get", entryId ? { entry_id: entryId } : {}); }
      catch (e) { this._wasteError = String(e.message || e); }
    }
    this._render();
  }
  async _saveWaste() {
    const c = this._waste.config;
    this._wasteBusy = true; this._wasteError = ""; this._wasteSaved = false; this._render();
    try {
      this._waste = await this._ws("jarvis_setup/waste/save",
        { entry_id: this._waste.entry_id, values: c });
      this._wasteSaved = true;
    } catch (e) { this._wasteError = String(e.message || e); }
    this._wasteBusy = false; this._render();
  }
  _renderWaste() {
    const w = this._waste, c = w?.config || {};
    const sw = (key) => `<button class="wswitch ${c[key] ? "on" : ""}" data-wtoggle="${key}" role="switch" aria-checked="${!!c[key]}"><span></span></button>`;
    const chips = (key) => (c.types || []).map(t =>
      `<button class="wchip ${c[key].includes(t.value) ? "on" : ""}" data-wchip="${key}:${t.value}">${t.label}</button>`).join("");
    const targets = (key) => (w.notify_options || []).map(n =>
      `<label class="wrow"><span>${this._esc(n.name)}</span><input type="checkbox" data-wtarget="${key}:${this._esc(n.entity_id)}" ${c[key].includes(n.entity_id) ? "checked" : ""}></label>`).join("")
      || `<p class="wdesc">Nessun destinatario disponibile.</p>`;
    const body = !w ? `<div class="wcard">Caricamento configurazione…</div>` : `
      <div class="wsummary"><span class="wpill">✓ Calendario attivo</span>
        <span class="wpill">${this._esc(c.comune)}${c.zona ? " · Zona " + this._esc(c.zona) : ""}</span>
        ${c.prossima ? `<span class="wpill">Prossima: ${this._esc(c.prossima)}</span>` : ""}</div>
      ${w.entries.length > 1 ? `<label class="wrow">Calendario <select id="wEntry">${w.entries.map(e => `<option value="${e.entry_id}" ${e.entry_id === w.entry_id ? "selected" : ""}>${this._esc(e.title)}</option>`).join("")}</select></label>` : ""}
      <section class="wgrid">
      <div class="wcard"><h2>Avviso la sera prima</h2><p class="wdesc">Ti ricordiamo cosa portare fuori per domani.</p>
        <div class="wrow"><span>Avviso attivo</span>${sw("notify_enabled")}</div>
        <div class="wrow"><span>Orario</span><input type="time" data-wtime="notify_time" value="${c.notify_time}"></div>
        <div class="wrow"><span>Avvisa anche se domani non c'è raccolta</span>${sw("notify_when_empty")}</div>
        <h3>Chi avvisare</h3>${targets("notify_targets")}</div>
      <div class="wcard"><h2>Conferma bidoni</h2><p class="wdesc">Scegli per quali rifiuti vuoi confermare di averli messi fuori.</p>
        <div class="wchips">${chips("bin_out_types")}</div>
        <div class="wrow"><span>Ricordami se non ho confermato</span>${sw("bin_reminder_enabled")}</div>
        <div class="wrow"><span>Orario promemoria</span><input type="time" data-wtime="bin_reminder_time" value="${c.bin_reminder_time}"></div>
        <h3>Chi avvisare</h3>${targets("bin_reminder_targets")}</div>
      <div class="wcard"><h2>Il giorno dopo</h2><p class="wdesc">Per quali bidoni vuoi il promemoria di ritirarli?</p>
        <div class="wchips">${chips("bin_return_types")}</div>
        <div class="wrow"><span>Promemoria ritiro</span>${sw("bin_return_reminder_enabled")}</div>
        <div class="wrow"><span>Orario promemoria</span><input type="time" data-wtime="bin_return_reminder_time" value="${c.bin_return_reminder_time}"></div></div>
      <div class="wcard"><h2>👶 Pannolini</h2><p class="wdesc">Promemoria extra per il sacco dei pannolini, nei giorni in cui il tuo comune lo ritira.</p>
        <div class="wrow"><span>Promemoria pannolini</span>${sw("diapers_enabled")}</div>
        ${c.diapers_enabled ? `
        <h3>Puoi metterli fuori con…</h3>
        <div class="wchips">${chips("diapers_types")}</div>
        <div class="wrow"><span>Nota sul sacco <small class="dsmall">(facoltativa, mostrata in card e notifica)</small></span></div>
        <input type="text" class="wtext" data-wtext="diapers_note" maxlength="120" placeholder="Es. Sacco dedicato accanto al bidone" value="${this._esc(c.diapers_note || "")}">
        <div class="wrow"><span>Conferma «fuori» separata</span>${sw("diapers_confirm_enabled")}</div>
        <p class="wdesc">⚠️ Le regole cambiano da comune a comune: verifica sul calendario ufficiale quali raccolte accettano i pannolini e se serve un sacco dedicato.</p>` : `<p class="wdesc">Spento: nessuna traccia in card e notifiche.</p>`}</div>

      <div class="wcard"><h2>🏭 Ecocentro</h2><p class="wdesc">Orari dal calendario del tuo comune, quando leggibili. Solo nella modale delle prossime raccolte, in una sezione collassabile chiusa di default: mai nella card di tutti i giorni.</p>
        <h3>Origine orari</h3>
        <div class="wseg">
          <button type="button" class="${c.ecocentro_mode !== "manual" ? "on" : ""}" data-wmode="auto">Automatico</button>
          <button type="button" class="${c.ecocentro_mode === "manual" ? "on" : ""}" data-wmode="manual">Manuale</button>
        </div>
        <p class="wdesc">${c.ecocentro_mode === "manual"
          ? "Inserisci tu giorni e orari: restano finché non li cambi, anche se esce un nuovo calendario. Il manuale vince sempre."
          : "Letti dall’ultima pagina del PDF già usato per le raccolte. Se il formato cambia, restano gli ultimi validi e compare un avviso in Repairs."}</p>
        ${c.ecocentro_mode === "manual" ? `
        <div class="wrow"><span>Nome centro</span></div>
        <input type="text" class="wtext" data-wtext="ecocentro_manual_name" maxlength="120" placeholder="Es. Ecocentro Mozzecane" value="${this._esc(c.ecocentro_manual_name || "")}">
        <div class="wrow"><span>Indirizzo <small class="dsmall">(facoltativo)</small></span></div>
        <input type="text" class="wtext" data-wtext="ecocentro_manual_address" maxlength="200" placeholder="Es. Via I Maggio" value="${this._esc(c.ecocentro_manual_address || "")}">
        <div class="wrow"><span>Orari <small class="dsmall">(una riga per fascia, separata da ;)</small></span></div>
        <input type="text" class="wtext" data-wtext="ecocentro_manual_schedule" maxlength="500" placeholder="Mar, Gio 14:00-17:00; Sab 09:00-12:00, 14:00-17:00" value="${this._esc(c.ecocentro_manual_schedule || "")}">
        <div class="wrow"><span>Nota <small class="dsmall">(facoltativa)</small></span></div>
        <input type="text" class="wtext" data-wtext="ecocentro_manual_note" maxlength="200" placeholder="Es. Documento di identità richiesto" value="${this._esc(c.ecocentro_manual_note || "")}">` : `
        <div class="wrow"><span>Centro principale <small class="dsmall">(solo se il calendario ne contiene più d’uno; nome esatto, facoltativo)</small></span></div>
        <input type="text" class="wtext" data-wtext="ecocentro_primary" maxlength="120" placeholder="Nessuna scelta = primo centro riconosciuto" value="${this._esc(c.ecocentro_primary || "")}">`}
        <div class="wrow"><span>Mostra nella modale raccolte</span>${sw("ecocentro_show")}</div>
        <div class="wrow"><span>Avvisa se gli orari cambiano</span>${sw("ecocentro_change_notify_enabled")}</div>
        <p class="wdesc">Senza orari riconosciuti né manuali, la sezione ecocentro non compare nella modale.</p></div>
      <div class="wcard"><h2>Calendario</h2><p class="wdesc">Se il comune cambia le date, te lo segnaliamo con le differenze.</p>
        <div class="wrow"><span>Avvisa se cambia il calendario</span>${sw("calendar_change_notify_enabled")}</div>
        <div class="wrow"><span>Comune e zona</span><button class="wlink" id="wComune">${this._esc(c.comune)}${c.zona ? " · " + this._esc(c.zona) : ""} ›</button></div></div>
      </section>
      ${this._wasteSaved ? `<div class="wok">✓ Modifiche salvate</div>` : ""}
      <button class="wsave" id="wSave" ${this._wasteBusy ? "disabled" : ""}>${this._wasteBusy ? "Salvo…" : "Salva modifiche"}</button>
      <p class="wnote">Le modifiche valgono subito. Comune e zona si cambiano solo se ti trasferisci.</p>`;
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;font-family:system-ui,sans-serif;background:#101112;color:#F5F5F5;min-height:100%}*{box-sizing:border-box}input:focus,select:focus,textarea:focus{outline:none;border-color:#4A7D8F}
      .wwrap{max-width:980px;margin:auto;padding:20px}.wtop{display:flex;align-items:center;gap:10px;flex-wrap:nowrap}.wtop .menu-fallback{width:44px;height:44px;padding:0;display:none;place-items:center;border:0;background:transparent;color:inherit;font-size:24px;cursor:pointer;flex:none}.headTitle{min-width:0;flex:1}
      .wback{border:0;background:transparent;color:inherit;font-size:30px;cursor:pointer;padding:4px 2px;flex:none}
      .wicon{width:48px;height:48px;border-radius:15px;background:#f4f6f8;display:grid;place-items:center;font-size:28px;flex:none}.wicon svg{width:42px;height:42px;display:block}
      h1{margin:0;font-size:25px;line-height:1.15;overflow-wrap:anywhere}.wsub{opacity:.65}.wsummary{display:flex;gap:10px;flex-wrap:wrap;margin:14px 0}
      .wpill{background:rgba(52,211,153,.14);color:#34D399;padding:8px 11px;border-radius:99px;font-size:14px}
      .wgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.wcard{min-width:0}.wrow>span,.wrow>label{min-width:0;overflow-wrap:anywhere}.wrow input[type=time]{flex:none;max-width:46%}.wcard{background:#1B1C1E;border:1px solid rgba(255,255,255,.09);border-radius:18px;padding:18px}
      .wcard h2{margin:0 0 6px;font-size:19px}.wcard h3{margin:16px 0 4px;font-size:15px}
      .wdesc{opacity:.7;line-height:1.4}.wrow{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:12px 0;border-top:1px solid rgba(255,255,255,.09)}
      .wswitch{width:52px;height:30px;border-radius:99px;border:0;background:#3A3D40;position:relative;flex:none;cursor:pointer}
      .wswitch span{position:absolute;left:4px;top:4px;width:22px;height:22px;border-radius:50%;background:#D4D4D8;transition:.15s}
      .wswitch.on{background:#2F5F73}.wswitch.on span{left:26px;background:#fff}
      .wtext{width:100%;box-sizing:border-box;background:#141516;color:inherit;border:1px solid rgba(255,255,255,.09);border-radius:12px;padding:11px;font-size:15px;margin:4px 0 8px}
      .dsmall{display:block;opacity:.65;font-size:12.5px;margin-top:2px}
      input[type=time],select{background:#141516;color:inherit;border:1px solid rgba(255,255,255,.09);border-radius:12px;padding:10px;font-size:16px}
      input[type=checkbox]{width:22px;height:22px;accent-color:#2F5F73}
      .wseg{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:10px 0}
      .wseg button{border:1px solid rgba(255,255,255,.09);background:transparent;color:inherit;border-radius:14px;padding:11px;font:inherit;font-weight:700;cursor:pointer}
      .wseg button.on{background:#F5F5F5;border-color:#F5F5F5;color:#111}
      .wchips{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.wchip{padding:9px 12px;border:0;border-radius:99px;background:#232527;color:inherit;cursor:pointer;font-size:14px}
      .wchip.on{background:#F5F5F5;color:#111;font-weight:700}.wlink{border:0;background:transparent;color:inherit;font-weight:700;cursor:pointer;font-size:15px}
      .wsave{position:sticky;bottom:14px;margin-top:16px;background:linear-gradient(120deg,#1F4E5F,#2F4F74 55%,#4B3F6E);color:#fff;border:0;width:100%;padding:16px;border-radius:14px;font-size:17px;font-weight:800;cursor:pointer}
      .wsave:disabled{opacity:.5}.wnote{opacity:.6;font-size:14px;text-align:center}
      .wok{background:rgba(52,211,153,.14);color:#34D399;border-radius:14px;padding:13px;margin-top:14px;font-weight:700}
      .werr{background:rgba(248,113,113,.14);color:#F87171;border-radius:14px;padding:13px;margin:12px 0}
      @media(max-width:700px){.wgrid{grid-template-columns:minmax(0,1fr)}.wwrap{padding:14px}h1{font-size:21px}.wrow{gap:10px}}
    </style><main class="wwrap">
      <div class="wtop">${this._menuButton()}<button class="wback" id="wBack" aria-label="Torna a Habix">‹</button>
      <div class="wicon">${this._logo("serit_rifiuti")}</div><div class="headTitle"><h1>Raccolta rifiuti</h1><div class="wsub">Habix Home Suite · Casa quotidiana</div></div></div>
      ${this._wasteError ? `<div class="werr">⚠️ ${this._esc(this._wasteError)}</div>` : ""}${body}</main>`;
    const q = s => this.shadowRoot.querySelector(s);
    q("#wBack").onclick = () => { this._view = "habix"; this._render(); };
    if (!w) return;
    if (q("#wEntry")) q("#wEntry").onchange = e => this._openWaste(e.target.value);
    if (q("#wComune")) q("#wComune").onclick = () => this._navigate("/config/integrations/integration/serit_rifiuti");
    if (q("#wSave")) q("#wSave").onclick = () => this._saveWaste();
    this.shadowRoot.querySelectorAll("[data-wtoggle]").forEach(b => b.onclick = () => {
      const k = b.dataset.wtoggle; c[k] = !c[k]; this._wasteSaved = false; this._render();
    });
    this.shadowRoot.querySelectorAll("[data-wmode]").forEach(b => b.onclick = () => {
      c.ecocentro_mode = b.dataset.wmode; this._wasteSaved = false; this._render();
    });
    this.shadowRoot.querySelectorAll("[data-wchip]").forEach(b => b.onclick = () => {
      const [k, v] = b.dataset.wchip.split(":");
      c[k] = c[k].includes(v) ? c[k].filter(x => x !== v) : [...c[k], v];
      this._wasteSaved = false; this._render();
    });
    this.shadowRoot.querySelectorAll("[data-wtime]").forEach(i => i.onchange = () => { c[i.dataset.wtime] = i.value; this._wasteSaved = false; });
    this.shadowRoot.querySelectorAll("[data-wtext]").forEach(i => i.oninput = () => { c[i.dataset.wtext] = i.value; this._wasteSaved = false; });
    this.shadowRoot.querySelectorAll("[data-wtarget]").forEach(i => i.onchange = () => {
      const [k, v] = i.dataset.wtarget.split(/:(.+)/);
      c[k] = i.checked ? [...new Set([...c[k], v])] : c[k].filter(x => x !== v);
      this._wasteSaved = false;
    });
  }
  async _openDoctor() {
    this._view = "doctor"; this._doctorError = ""; this._doctorSaved = false;
    if (!this._doctor) {
      this._render();
      try { this._doctor = await this._ws("jarvis_setup/home_doctor/get"); }
      catch (e) { this._doctorError = String(e.message || e); }
    }
    this._render();
  }
  async _saveDoctor() {
    this._doctorBusy = true; this._doctorError = ""; this._doctorSaved = false; this._render();
    try {
      this._doctor = await this._ws("jarvis_setup/home_doctor/save",
        { entry_id: this._doctor.entry_id, values: this._doctor.config });
      this._doctorSaved = true;
    } catch (e) { this._doctorError = String(e.message || e); }
    this._doctorBusy = false; this._render();
  }
  _renderDoctor() {
    const d = this._doctor, c = d?.config || {};
    const sw = (key) => `<button class="wswitch dswitch ${c[key] ? "on" : ""}" data-dtoggle="${key}" role="switch" aria-checked="${!!c[key]}"><span></span></button>`;
    const num = (key, unit, min, max) => `<span class="dnum"><input type="number" data-dnum="${key}" value="${c[key] ?? ""}" min="${min}" max="${max}" step="1"><span>${unit}</span></span>`;
    const targets = (d?.notify_options || []).map(n =>
      `<label class="wrow"><span>${this._esc(n.name)}</span><input type="checkbox" data-dtarget="${this._esc(n.entity_id)}" ${(c.notify_targets || []).includes(n.entity_id) ? "checked" : ""}></label>`).join("")
      || `<p class="wdesc">Nessun destinatario disponibile.</p>`;
    const sensorSelect = (key) => `<select data-dentity="${key}"><option value="">Automatico</option>${(d?.sensor_options || []).map(n =>
      `<option value="${this._esc(n.entity_id)}" ${c[key] === n.entity_id ? "selected" : ""}>${this._esc(n.name)}</option>`).join("")}</select>`;
    const dq = (this._doctorQuery || "").trim().toLowerCase();
    const excluded = c.excluded_entities || [];
    const entityMatches = (d?.entity_options || [])
      .filter(n => excluded.includes(n.entity_id) || !dq ||
        `${n.name} ${n.entity_id}`.toLowerCase().includes(dq))
      .slice(0, 80);
    const links = [["⚠️", "Problemi", "Cosa non va, in ordine di importanza. Puoi anche ignorare un problema."],
      ["🧭", "Setup", "Configurazioni rimaste a metà, da completare."],
      ["💚", "Salute", "Punteggio della casa e come è cambiato nel tempo."],
      ["🖥️", "Sistema", "Processore, memoria, disco e temperatura, con lo storico."]]
      .map(([e, t, s]) => `<button class="dlink" data-dpanel="1"><span class="de">${e}</span><b>${t}</b><span>${s}</span><span class="dgo">Apri ›</span></button>`).join("");
    const body = !d ? `<div class="wcard">Caricamento configurazione…</div>` : `
      <div class="wsummary"><span class="wpill">✓ Controlli attivi</span>
        <span class="wpill">Avvisi solo per problemi nuovi</span>
        ${c.backup_emergency_kit_confirmed ? `<span class="wpill">✓ Emergency kit confermato</span>`
          : `<span class="wpill dwarn">⚠️ Emergency kit da confermare</span>`}</div>
      <section class="wgrid">
      <div class="wcard dwide"><h2>Vai al pannello Home Doctor</h2>
        <p class="wdesc">Qui imposti come controllare la casa. Problemi, andamento e dettagli li vedi nel pannello.</p>
        <div class="dlinks">${links}</div></div>
      <div class="wcard"><h2>Avvisi</h2><p class="wdesc">Ti avvisiamo solo quando compare un problema nuovo, senza ripetere quelli già noti.</p>
        <div class="wrow"><span>Avvisa per i nuovi problemi</span>${sw("notify_enabled")}</div>
        <h3>Chi avvisare</h3>${targets}
        <div class="wrow"><span>Riepilogo settimanale<small class="dsmall">Punteggio di salute e problemi aperti, una volta a settimana.</small></span>${sw("weekly_report_enabled")}</div>
        <div class="wrow"><span>Giorno e ora del riepilogo</span><span class="dinline">
          <select data-dday>${["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"].map((n, i) =>
            `<option value="${i}" ${String(c.weekly_report_day) === String(i) ? "selected" : ""}>${n}</option>`).join("")}</select>
          <input type="time" data-dtime value="${c.weekly_report_time}"></span></div>
        <p class="wdesc">Se gli avvisi sono attivi serve almeno un destinatario.</p></div>
      <div class="wcard"><h2>Backup</h2><p class="wdesc">Controlliamo che ci sia sempre una copia recente della casa, anche fuori dal sistema.</p>
        <div class="wrow"><span>Controlla i backup</span>${sw("backup_enabled")}</div>
        <div class="wrow"><span>Avvisa se l'ultimo backup è più vecchio di</span>${num("backup_max_age_days", "giorni", 0, 365)}</div>
        <div class="wrow"><span>Richiedi una copia fuori dal sistema<small class="dsmall">Per esempio su Google Drive o su un NAS.</small></span>${sw("backup_offsite_required")}</div>
        <div class="wrow"><span>Copie minime da conservare<small class="dsmall">0 = nessun minimo richiesto.</small></span>${num("backup_min_retention_copies", "copie", 0, 365)}</div>
        <div class="wrow"><span>Ho scaricato l'emergency kit<small class="dsmall">E lo conservo fuori dal sistema, per ripristinare i backup cifrati.</small></span>${sw("backup_emergency_kit_confirmed")}</div></div>
      <div class="wcard"><h2>Quando segnalare un problema</h2><p class="wdesc">Dopo quanto tempo una cosa che non risponde, o che resta ferma, diventa un problema.</p>
        <div class="wrow"><span>Dispositivo non raggiungibile da</span>${num("unavailable_hours", "ore", 1, 720)}</div>
        <div class="wrow"><span>Batteria scarica sotto il</span>${num("battery_threshold", "%", 1, 100)}</div>
        <div class="wrow"><span>Automazione ferma da<small class="dsmall">0 = non segnalarla.</small></span>${num("stale_automation_days", "giorni", 0, 3650)}</div>
        <div class="wrow"><span>Aggiornamento in attesa da<small class="dsmall">0 = non segnalarlo.</small></span>${num("update_days", "giorni", 0, 365)}</div>
        <div class="wrow"><span>Segnala integrazioni morte o inutilizzate</span>${sw("unused_integrations_enabled")}</div>
        <div class="wrow"><span>Segnala installato ma non usato<small class="dsmall">Dal Marketplace.</small></span>${sw("marketplace_unused_enabled")}</div>
        <details class="ddetails"><summary>Dispositivi da ignorare (${excluded.length})</summary>
          <p class="wdesc">Non verranno mai segnalati. Cerca e seleziona.</p>
          <input class="dsearch" id="dExcludedSearch" type="search" placeholder="🔍 Cerca dispositivo…" value="${this._esc(this._doctorQuery || "")}">
          ${entityMatches.map(n => `<label class="wrow"><span>${this._esc(n.name)}<small class="dsmall">${this._esc(n.entity_id)}</small></span><input type="checkbox" data-dexcluded="${this._esc(n.entity_id)}" ${excluded.includes(n.entity_id) ? "checked" : ""}></label>`).join("")
            || `<p class="wdesc">Nessun dispositivo corrisponde alla ricerca.</p>`}
        </details></div>
      <div class="wcard"><h2>Sistema</h2><p class="wdesc">Avvisa se il sistema resta sotto sforzo troppo a lungo, o se il disco si riempie.</p>
        <div class="wrow"><span>Monitora le risorse di sistema</span>${sw("system_resources_enabled")}</div>
        <div class="wrow"><span>Processore sopra il</span>${num("system_cpu_threshold", "%", 50, 100)}</div>
        <div class="wrow"><span>Memoria sopra il</span>${num("system_ram_threshold", "%", 50, 100)}</div>
        <div class="wrow"><span>…per almeno<small class="dsmall">Vale per processore e memoria: i picchi brevi non contano.</small></span>${num("system_sustain_minutes", "min", 0, 120)}</div>
        <div class="wrow"><span>Disco pieno sopra il</span>${num("system_disk_threshold", "%", 50, 100)}</div>
        <div class="wrow"><span>Disco critico sopra il<small class="dsmall">Segnalato come urgente.</small></span>${num("system_disk_critical", "%", 50, 100)}</div>
        <div class="wrow"><span>Temperatura processore sopra</span>${num("system_temperature_threshold", "°C", 40, 120)}</div>
        <details class="ddetails"><summary>Sensori di sistema</summary>
          <p class="wdesc">Automatici, salvo scelta diversa.</p>
          <div class="wrow"><span>Processore</span>${sensorSelect("system_cpu_entity")}</div>
          <div class="wrow"><span>Memoria</span>${sensorSelect("system_ram_entity")}</div>
          <div class="wrow"><span>Disco</span>${sensorSelect("system_disk_entity")}</div>
          <div class="wrow"><span>Temperatura</span>${sensorSelect("system_temperature_entity")}</div>
        </details></div>
      <div class="wcard dwide"><h2>Controlli aggiuntivi</h2><p class="wdesc">Due controlli che aiutano a non lasciare cose a metà, soprattutto dopo un aggiornamento.</p>
        <div class="wrow"><span>Controllo configurazioni<small class="dsmall">Segnala le configurazioni incomplete delle integrazioni.</small></span>${sw("setup_check_enabled")}</div>
        <div class="wrow"><span>Controllo dopo gli aggiornamenti<small class="dsmall">Verifica che dispositivi importanti, plance e card siano ancora a posto.</small></span>${sw("health_check_enabled")}</div>
        <details class="ddetails"><summary>Tempi diversi per tipo di dispositivo</summary>
          <p class="wdesc">Facoltativo: 0 significa «usa il tempo generale» impostato sopra.</p>
          ${(c.domain_hours || []).map(x => `<div class="wrow"><span>${x.label}</span>${num(x.key, "ore", 0, 720)}</div>`).join("")}
        </details></div>
      </section>
      ${this._doctorSaved ? `<div class="wok">✓ Modifiche salvate</div>` : ""}
      <button class="wsave dsave" id="dSave" ${this._doctorBusy ? "disabled" : ""}>${this._doctorBusy ? "Salvo…" : "Salva modifiche"}</button>
      <p class="wnote">Le modifiche valgono subito, senza riavviare. I problemi già noti non vengono riavvisati.</p>`;
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;font-family:system-ui,sans-serif;background:#101112;color:#F5F5F5;min-height:100%}*{box-sizing:border-box}input:focus,select:focus,textarea:focus{outline:none;border-color:#4A7D8F}
      .wwrap{max-width:980px;margin:auto;padding:20px}.wtop{display:flex;align-items:center;gap:10px;flex-wrap:nowrap}.wtop .menu-fallback{width:44px;height:44px;padding:0;display:none;place-items:center;border:0;background:transparent;color:inherit;font-size:24px;cursor:pointer;flex:none}.headTitle{min-width:0;flex:1}
      .wback{border:0;background:transparent;color:inherit;font-size:30px;cursor:pointer;padding:4px 2px;flex:none}
      .wicon{width:48px;height:48px;border-radius:15px;background:#f4f6f8;display:grid;place-items:center;font-size:28px;flex:none}.wicon svg{width:42px;height:42px;display:block}
      h1{margin:0;font-size:25px;line-height:1.15;overflow-wrap:anywhere}.wsub{opacity:.65}.wsummary{display:flex;gap:10px;flex-wrap:wrap;margin:14px 0}
      .wpill{background:rgba(52,211,153,.14);color:#34D399;padding:8px 11px;border-radius:99px;font-size:14px}.wpill.dwarn{background:rgba(251,191,36,.14);color:#FBBF24}
      .admin{margin-left:auto;opacity:.65;font-size:13px;border:1px solid rgba(255,255,255,.09);border-radius:99px;padding:7px 12px;white-space:nowrap}
      .wgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.wcard{min-width:0}.wrow>span,.wrow>label{min-width:0;overflow-wrap:anywhere}.wrow input[type=time]{flex:none;max-width:46%}.wcard{background:#1B1C1E;border:1px solid rgba(255,255,255,.09);border-radius:18px;padding:18px;min-width:0}
      .dwide{grid-column:1/-1}.wcard h2{margin:0 0 6px;font-size:19px}.wcard h3{margin:16px 0 4px;font-size:15px}
      .wdesc{opacity:.7;line-height:1.4}.wrow{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:12px 0;border-top:1px solid rgba(255,255,255,.09)}
      .dsmall{display:block;opacity:.65;margin-top:3px;line-height:1.35}
      .wswitch{width:52px;height:30px;border-radius:99px;border:0;background:#3A3D40;position:relative;flex:none;cursor:pointer}
      .wswitch span{position:absolute;left:4px;top:4px;width:22px;height:22px;border-radius:50%;background:#D4D4D8;transition:.15s}
      .dswitch.on{background:#2F5F73}.dswitch.on span{left:26px;background:#fff}
      input[type=time],input[type=number],select{background:#141516;color:inherit;border:1px solid rgba(255,255,255,.09);border-radius:12px;padding:10px;font-size:16px;max-width:190px}
      input[type=checkbox]{width:22px;height:22px;accent-color:#2F5F73;flex:none}
      .dnum{display:flex;align-items:center;gap:8px;flex:none}.dnum input{width:74px;text-align:center;padding:10px 6px}.dnum span{opacity:.7;min-width:34px}
      .dinline{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}
      .dlinks{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}
      .dlink{background:#232527;border:1px solid rgba(255,255,255,.09);border-radius:16px;padding:14px;color:inherit;text-align:left;cursor:pointer;font:inherit}
      .dlink .de{font-size:24px}.dlink b{display:block;margin:7px 0 3px;font-size:16px}.dlink span{opacity:.7;font-size:13px;line-height:1.4;display:block}.dlink .dgo{color:#F5F5F5;font-weight:700;margin-top:9px;opacity:1}
      .ddetails{border-top:1px solid rgba(255,255,255,.09)}.ddetails summary{cursor:pointer;padding:12px 0;font-weight:700}
      .dsearch{width:100%;background:#141516;color:inherit;border:1px solid rgba(255,255,255,.09);border-radius:12px;padding:11px;font-size:16px}
      .wsave{position:sticky;bottom:14px;margin-top:16px;border:0;width:100%;padding:16px;border-radius:14px;font-size:17px;font-weight:800;cursor:pointer}
      .dsave{background:linear-gradient(120deg,#1F4E5F,#2F4F74 55%,#4B3F6E);color:#fff;box-shadow:0 10px 28px rgba(0,0,0,.4)}
      .wsave:disabled{opacity:.5}.wnote{opacity:.6;font-size:14px;text-align:center}
      .wok{background:rgba(52,211,153,.14);color:#34D399;border-radius:14px;padding:13px;margin-top:14px;font-weight:700}
      .werr{background:rgba(248,113,113,.14);color:#F87171;border-radius:14px;padding:13px;margin:12px 0}
      @media(max-width:700px){.wgrid{grid-template-columns:1fr}.dlinks{grid-template-columns:1fr 1fr}.wwrap{padding:14px}h1{font-size:21px}.admin{display:none}input,select{max-width:160px}}
    </style><main class="wwrap">
      <div class="wtop">${this._menuButton()}<button class="wback" id="dBack" aria-label="Torna a Habix">‹</button>
      <div class="wicon">${this._logo("home_doctor")}</div><div class="headTitle"><h1>Home Doctor</h1><div class="wsub">Habix Home Suite · Sistema</div></div>
      <span class="admin">Solo amministratori</span></div>
      ${this._doctorError ? `<div class="werr">⚠️ ${this._esc(this._doctorError)}</div>` : ""}${body}</main>`;
    const q = s => this.shadowRoot.querySelector(s);
    q("#dBack").onclick = () => { this._view = "habix"; this._render(); };
    if (!d) return;
    this.shadowRoot.querySelectorAll("[data-dpanel]").forEach(b => b.onclick = () => this._navigate("/home-doctor"));
    if (q("#dSave")) q("#dSave").onclick = () => this._saveDoctor();
    this.shadowRoot.querySelectorAll("[data-dtoggle]").forEach(b => b.onclick = () => {
      const k = b.dataset.dtoggle; c[k] = !c[k]; this._doctorSaved = false; this._render();
    });
    this.shadowRoot.querySelectorAll("[data-dnum]").forEach(i => i.onchange = () => {
      c[i.dataset.dnum] = i.value === "" ? null : Number(i.value); this._doctorSaved = false;
    });
    this.shadowRoot.querySelectorAll("[data-dtarget]").forEach(i => i.onchange = () => {
      const v = i.dataset.dtarget;
      c.notify_targets = i.checked ? [...new Set([...c.notify_targets, v])]
        : c.notify_targets.filter(x => x !== v);
      this._doctorSaved = false;
    });
    this.shadowRoot.querySelectorAll("[data-dexcluded]").forEach(i => i.onchange = () => {
      const v = i.dataset.dexcluded;
      c.excluded_entities = i.checked ? [...new Set([...c.excluded_entities, v])]
        : c.excluded_entities.filter(x => x !== v);
      this._doctorSaved = false; this._render();
      const det = this.shadowRoot.querySelectorAll(".ddetails")[0];
      if (det) det.open = true;
    });
    this.shadowRoot.querySelectorAll("[data-dentity]").forEach(i => i.onchange = () => {
      c[i.dataset.dentity] = i.value; this._doctorSaved = false;
    });
    if (q("[data-dday]")) q("[data-dday]").onchange = e => { c.weekly_report_day = e.target.value; this._doctorSaved = false; };
    if (q("[data-dtime]")) q("[data-dtime]").onchange = e => { c.weekly_report_time = e.target.value; this._doctorSaved = false; };
    const search = q("#dExcludedSearch");
    if (search) search.oninput = () => {
      this._doctorQuery = search.value;
      const pos = search.selectionStart;
      this._render();
      const det = this.shadowRoot.querySelectorAll(".ddetails")[0];
      if (det) det.open = true;
      const again = this.shadowRoot.querySelector("#dExcludedSearch");
      if (again) { again.focus(); again.setSelectionRange(pos, pos); }
    };
  }
  async _openIndici() {
    this._view = "indici"; this._indiciError = ""; this._indiciSaved = false;
    if (!this._indici) {
      this._render();
      try { this._indici = await this._ws("jarvis_setup/indici/get"); }
      catch (e) { this._indiciError = String(e.message || e); }
    }
    this._render();
  }
  async _saveIndici() {
    this._indiciBusy = true; this._indiciError = ""; this._indiciSaved = false; this._render();
    try {
      this._indici = await this._ws("jarvis_setup/indici/save",
        { entry_id: this._indici.entry_id, values: this._indici.config });
      this._indiciSaved = true;
    } catch (e) { this._indiciError = String(e.message || e); }
    this._indiciBusy = false; this._render();
  }
  _renderIndici() {
    const d = this._indici, c = d?.config || {};
    const fmt = v => v === null || v === undefined ? "" : String(v).replace(".", ",");
    const num = (key, unit, ph) => `<span class="inum"><input inputmode="decimal" data-inum="${key}" value="${fmt(c[key])}" placeholder="es. ${ph}"><span>${unit}</span></span>`;
    const int = (key, unit, min, max) => `<span class="inum"><input type="number" data-iint="${key}" value="${c[key] ?? ""}" min="${min}" max="${max}" step="1"><span>${unit}</span></span>`;
    const row = (label, small, control) => `<div class="irow"><span>${label}<small>${small}</small></span>${control}</div>`;
    const sensor = key => `<select data-ientity="${key}"><option value="">Nessun sensore</option>${(d?.sensor_options || []).map(n =>
      `<option value="${this._esc(n.entity_id)}" ${c[key] === n.entity_id ? "selected" : ""}>${this._esc(n.name)}</option>`).join("")}</select>`;
    const seg = (key, options) => `<span class="iseg">${options.map(([v, l]) =>
      `<button data-iseg="${key}" data-value="${v}" class="${String(c[key] ?? "") === String(v) ? "on" : ""}">${l}</button>`).join("")}</span>`;
    const tariffa = (titolo, icona, p) => `<div class="icard"><h2>${icona} ${titolo} — la tua tariffa</h2>
      <p class="idesc">Confronto bidirezionale: dichiara la tariffa attuale e l'alternativa dell'altro tipo da valutare. I dati li trovi in bolletta, nella parte «spesa per la materia ${p === "luce" ? "energia" : "gas"}».</p>
      <div class="irow stack"><span>Tipo di tariffa attuale<small>«Automatico» lo deduce solo se è inequivocabile dai dati qui sotto.${p === "luce" ? " Serve anche per il costo di avvio." : ""}</small></span>${seg(`tipo_tariffa_${p}`, [["fissa", "Fissa"], ["indicizzata", "Indicizzata"], ["", "Automatico"]])}</div>
      ${row("Prezzo fisso", "Attuale se la tua tariffa è fissa; offerta da valutare se sei indicizzato. Vuoto = confronto manuale non disponibile.", num(`prezzo_${p}`, p === "luce" ? "€/kWh" : "€/Smc", p === "luce" ? "0,1500" : "0,6500"))}
      ${row("Quota fissa della tariffa fissa", "La parte che paghi ogni mese, consumi o no.", num(`quota_${p}`, "€/mese", "6,00"))}
      ${row("Spread indicizzato", `Quanto si aggiunge al ${p === "luce" ? "PUN" : "PSV"}: attuale se sei indicizzato, alternativo se sei fisso.`, num(`spread_${p}`, p === "luce" ? "€/kWh" : "€/Smc", p === "luce" ? "0,0200" : "0,0500"))}
      ${row("Quota fissa della tariffa indicizzata", "Vuoto = uguale alla quota della fissa.", num(`quota_indicizzata_${p}`, "€/mese", "6,00"))}
      ${row("Scadenza tariffa attuale", "Vuoto = nessun promemoria di scadenza.", `<input type="date" data-idate="scadenza_tariffa_${p}" value="${this._esc(c[`scadenza_tariffa_${p}`] || "")}">`)}
      ${row("Scadenza alternativa da valutare", "Facoltativa: fine validità dell'offerta alternativa.", `<input type="date" data-idate="scadenza_alternativa_${p}" value="${this._esc(c[`scadenza_alternativa_${p}`] || "")}">`)}
      <details open><summary>Quanto consumi</summary>
      ${row("Sensore del consumo mensile", `Se hai un sensore con i ${p === "luce" ? "kWh" : "Smc"} del mese, usiamo quello vero.`, sensor(`consumo_${p}_entity`))}
      ${row("Oppure consumo tipico mensile", "Usato se non c'è il sensore. Vuoto = solo differenza di prezzo, senza stima in euro.", num(`consumo_${p}_${p === "luce" ? "kwh" : "smc"}`, p === "luce" ? "kWh/mese" : "Smc/mese", p === "luce" ? "250" : "80"))}
      ${row("Consumo annuo per le proposte", "Vuoto = consumo mensile × 12. Le proposte sono ordinate per costo totale annuo: consumo × prezzo + quota fissa × 12.", num(`consumo_annuo_${p}_${p === "luce" ? "kwh" : "smc"}`, p === "luce" ? "kWh/anno" : "Smc/anno", p === "luce" ? "3000" : "960"))}</details></div>`;
    const body = !d ? `<div class="icard">Caricamento configurazione…</div>` : `
      <div class="isummary"><span class="ipill">✓ Prezzi di mercato aggiornati</span><span class="ipill info">Nessun account necessario</span><span class="ipill info">Confronto con la tua bolletta: facoltativo</span></div>
      <section class="igrid">
      <div class="icard wide"><h2>A cosa serve</h2><p class="idesc">Seguiamo i prezzi all'ingrosso di luce e gas e li confrontiamo con la tariffa che paghi tu, così capisci se conviene valutare un cambio offerta. Tutti i dati della tua bolletta sono facoltativi: se lasci un campo vuoto, quel confronto semplicemente non viene mostrato.</p>
      <div class="ilinks">${[["💡", "Luce · PUN", "Il prezzo all'ingrosso dell'elettricità, mese per mese."], ["🔥", "Gas · PSV", "Il prezzo all'ingrosso del gas, mese per mese."], ["🧾", "La tua bolletta", "Prezzo, quota fissa e consumi: servono solo per il confronto."]].map(([e, t, s]) => `<div class="ilink"><span class="ie">${e}</span><b>${t}</b><span>${s}</span></div>`).join("")}</div></div>
      ${tariffa("Luce", "💡", "luce")}${tariffa("Gas", "🔥", "gas")}
      <div class="icard"><h2>🔀 Proposte cambio offerta ARERA</h2><p class="idesc">Migliori alternative dagli Open Data del Portale Offerte, ordinate per <b>costo totale annuo</b> (consumo × prezzo + quota fissa × 12), non per prezzo unitario. Penale del contratto attuale inclusa solo se inserita qui sotto; onere della nuova offerta mostrato quando presente negli Open Data.</p>
      <div class="irow stack"><span>Proposte attive</span>${seg("proposte_arera_attive", [[true, "Sì"], [false, "No"]])}</div>
      ${row("Comune della fornitura", "Serve per escludere offerte non attivabili da te. Vuoto = proposte non disponibili.", `<input data-itext="comune" value="${this._esc(c.comune || "")}" placeholder="es. Mozzecane">`)}
      ${row("CAP", "Facoltativo, aiuta il filtro territoriale.", `<input data-itext="cap" inputmode="numeric" value="${this._esc(c.cap || "")}" placeholder="37060">`)}
      <div class="irow stack"><span>Tipi di proposta</span>${seg("tipo_proposte", [["tutte", "Tutte"], ["fisse", "Solo fisse"], ["indicizzate", "Solo indicizzate"]])}</div>
      ${row("Avvisa solo se risparmi almeno", "Risparmio primo anno stimato, penale attuale inclusa se inserita.", num("soglia_risparmio_proposte_eur", "€/anno", "30"))}
      ${row("Penale recesso contratto luce attuale", "Importo massimo dal contratto/scheda sintetica. Vuoto = non inclusa; 0 = nessuna penale.", num("penale_recesso_luce_eur", "€", "90"))}
      ${row("Penale recesso contratto gas attuale", "Di regola nessuna per il gas. Vuoto = non inclusa; 0 = nessuna penale.", num("penale_recesso_gas_eur", "€", "0"))}</div>
      <div class="icard"><h2>🔔 Avvisi e scadenze</h2><p class="idesc">Avvisi senza ripetizioni: quando l'alternativa o una proposta ARERA inizia a convenire a costo totale, e quando una tariffa sta per scadere.</p>
      ${row("Chi avvisare", "«Nessuno» = nessun avviso, i dati restano solo da consultare.", `<select data-inotify="1"><option value="">Nessuno</option>${(d.notify_options || []).map(n => `<option value="${this._esc(n.entity_id)}" ${c.notify_service === n.entity_id ? "selected" : ""}>${this._esc(n.name)}</option>`).join("")}</select>`)}
      ${row("Avvisa della scadenza con questo anticipo", "Vale per luce e gas. L'avviso parte una sola volta.", int("anticipo_scadenza_giorni", "giorni", 1, 365))}
      <p class="ihint">Per l'avviso servono tariffa attuale, alternativa e consumo compilati, oppure comune e consumo per le proposte ARERA.</p></div>
      <div class="icard"><h2>🧺 Costo di avvio elettrodomestico</h2><p class="idesc">Quanto costa far partire ora un elettrodomestico rispetto alle ore successive. Conta solo la materia prima; con tariffa fissa il risparmio è zero, perché il prezzo non cambia con l'ora.</p>
      ${row("Potenza media del ciclo", "Vuoto = costo di avvio non disponibile.", num("potenza_avvio_w", "W", "2000"))}
      ${row("Durata del ciclo", "Vuoto = costo di avvio non disponibile.", num("durata_avvio_minuti", "minuti", "120"))}
      ${row("Confronta l'avvio nelle prossime", "Da 1 a 48 ore.", int("ore_confronto_avvio", "ore", 1, 48))}
      <p class="ihint">Usa il tipo di tariffa luce impostato sopra: fissa, oppure indicizzata con il suo spread.</p></div>
      <div class="icard wide"><h2>📈 Storico e fonti</h2><p class="idesc">Quanti mesi di andamento tenere in vista. I prezzi arrivano dalle fonti ufficiali: PUN dal GME per la luce, PSV da ARERA per il gas.</p>
      <div class="irow stack"><span>Mesi di storico</span>${seg("months", [[12, "12 mesi"], [24, "24 mesi"], [36, "36 mesi"]])}</div></div>
      </section>
      ${this._indiciSaved ? `<div class="iok">✓ Modifiche salvate</div>` : ""}
      <button class="isave" id="iSave" ${this._indiciBusy ? "disabled" : ""}>${this._indiciBusy ? "Salvo…" : "Salva modifiche"}</button>
      <p class="inote">Le modifiche valgono subito, senza riavviare. I campi con «es.» sono esempi, non valori salvati: svuotare un campo lo cancella davvero.</p>`;
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;font-family:system-ui,sans-serif;background:#101112;color:#F5F5F5;min-height:100%}*{box-sizing:border-box}input:focus,select:focus,textarea:focus{outline:none;border-color:#4A7D8F}
      .iwrap{max-width:980px;margin:auto;padding:20px 20px 28px}.itop{display:flex;align-items:center;gap:10px;flex-wrap:nowrap}.itop .menu-fallback{width:44px;height:44px;padding:0;display:none;place-items:center;border:0;background:transparent;color:inherit;font-size:24px;cursor:pointer;flex:none}.headTitle{min-width:0;flex:1}
      .iback{font-size:30px;line-height:1;background:transparent;border:0;color:inherit;cursor:pointer;padding:4px 8px}
      .iicon{width:48px;height:48px;border-radius:15px;background:#f4f6f8;border:1px solid rgba(255,255,255,.09);display:grid;place-items:center;font-size:28px;flex:none}.iicon svg{width:42px;height:42px;display:block}
      h1{margin:0;font-size:25px;line-height:1.15;overflow-wrap:anywhere}.isub{opacity:.65;margin-top:2px}.admin{margin-left:auto;opacity:.65;font-size:13px;border:1px solid rgba(255,255,255,.09);border-radius:99px;padding:7px 12px;white-space:nowrap}
      .isummary{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}.ipill{background:rgba(52,211,153,.14);color:#34D399;padding:8px 11px;border-radius:99px;font-size:14px}.ipill.info{background:rgba(111,168,187,.14);color:#6FA8BB}
      .igrid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:18px}.icard{background:#1B1C1E;border:1px solid rgba(255,255,255,.09);border-radius:18px;padding:18px}.wide{grid-column:1/-1}
      h2{margin:0 0 6px;font-size:19px}.idesc{opacity:.75;line-height:1.45;margin:0 0 6px}.ihint{opacity:.6;font-size:13px;line-height:1.45}
      .irow{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:13px 0;border-top:1px solid rgba(255,255,255,.09)}
      .irow small{display:block;opacity:.6;margin-top:3px;line-height:1.35}
      input,select{background:#141516;color:inherit;border:1px solid rgba(255,255,255,.09);border-radius:12px;padding:11px;font-size:16px;max-width:210px}
      .inum{display:flex;align-items:center;gap:8px;flex:none}.inum input{width:96px;text-align:center;padding:10px 6px}.inum span{opacity:.7;min-width:52px;font-size:14px}
      .iseg{display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end}.iseg button{background:#232527;color:inherit;border:1px solid rgba(255,255,255,.09);border-radius:99px;padding:9px 13px;font-size:14px;cursor:pointer}
      .iseg button.on{background:#F5F5F5;color:#111;font-weight:700;border-color:#F5F5F5}
      .ilinks{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}.ilink{border:1px solid rgba(255,255,255,.09);border-radius:16px;padding:14px}.ie{font-size:24px}.ilink b{display:block;margin:7px 0 3px}.ilink span{opacity:.7;font-size:13px;line-height:1.45;display:block}.ilink .ie{opacity:1}
      details{border-top:1px solid rgba(255,255,255,.09)}summary{cursor:pointer;padding:12px 0;font-weight:700}
      .isave{position:sticky;bottom:14px;margin-top:16px;background:linear-gradient(120deg,#1F4E5F,#2F4F74 55%,#4B3F6E);color:#fff;border:0;width:100%;padding:16px;border-radius:14px;font-size:17px;font-weight:800;cursor:pointer;box-shadow:0 10px 28px rgba(0,0,0,.4)}
      .isave:disabled{opacity:.5}.inote{opacity:.6;font-size:14px;text-align:center;line-height:1.5}
      .iok{background:rgba(52,211,153,.14);color:#34D399;border-radius:14px;padding:13px;margin-top:14px;font-weight:700}
      .ierr{background:rgba(248,113,113,.14);color:#F87171;border-radius:14px;padding:13px;margin:12px 0}
      @media(max-width:700px){.igrid{grid-template-columns:1fr}.ilinks{grid-template-columns:1fr}.iwrap{padding:14px}h1{font-size:21px}.admin{display:none}input,select{max-width:170px}.inum input{width:82px}.inum span{min-width:46px}.irow{gap:10px}.iseg{justify-content:flex-start}.irow.stack{flex-direction:column;align-items:stretch}}
    </style><main class="iwrap">
      <div class="itop">${this._menuButton()}<button class="iback" id="iBack" aria-label="Torna a Habix">‹</button>
      <div class="iicon">${this._logo("indici_energia")}</div><div class="headTitle"><h1>Indici Energia</h1><div class="isub">Habix Home Suite · Energia</div></div>
      <span class="admin">Solo amministratori</span></div>
      ${this._indiciError ? `<div class="ierr">⚠️ ${this._esc(this._indiciError)}</div>` : ""}${body}</main>`;
    const q = s => this.shadowRoot.querySelector(s);
    q("#iBack").onclick = () => { this._view = "habix"; this._render(); };
    if (!d) return;
    if (q("#iSave")) q("#iSave").onclick = () => this._saveIndici();
    this.shadowRoot.querySelectorAll("[data-inum]").forEach(i => i.onchange = () => {
      const v = i.value.trim().replace(",", ".");
      c[i.dataset.inum] = v === "" ? null : Number(v); this._indiciSaved = false;
    });
    this.shadowRoot.querySelectorAll("[data-iint]").forEach(i => i.onchange = () => {
      c[i.dataset.iint] = i.value === "" ? null : Number(i.value); this._indiciSaved = false;
    });
    this.shadowRoot.querySelectorAll("[data-idate]").forEach(i => i.onchange = () => {
      c[i.dataset.idate] = i.value; this._indiciSaved = false;
    });
    this.shadowRoot.querySelectorAll("[data-ientity]").forEach(i => i.onchange = () => {
      c[i.dataset.ientity] = i.value; this._indiciSaved = false;
    });
    this.shadowRoot.querySelectorAll("[data-itext]").forEach(i => i.onchange = () => {
      c[i.dataset.itext] = i.value.trim(); this._indiciSaved = false;
    });
    if (q("[data-inotify]")) q("[data-inotify]").onchange = e => { c.notify_service = e.target.value; this._indiciSaved = false; };
    this.shadowRoot.querySelectorAll("[data-iseg]").forEach(b => b.onclick = () => {
      const k = b.dataset.iseg;
      c[k] = k === "months" ? Number(b.dataset.value)
        : b.dataset.value === "true" ? true
        : b.dataset.value === "false" ? false : b.dataset.value;
      this._indiciSaved = false; this._render();
    });
  }
  async _openReminder() {
    this._view = "reminder"; this._reminderError = ""; this._reminderSaved = false;
    if (!this._reminder) {
      this._render();
      try { this._reminder = await this._ws("jarvis_setup/reminder/get"); }
      catch (e) { this._reminderError = String(e.message || e); }
    }
    this._render();
  }
  async _saveReminder() {
    this._reminderBusy = true; this._reminderError = ""; this._reminderSaved = false; this._render();
    try {
      const visibility = {};
      for (const r of this._reminder.recipients || [])
        if (!r.advanced) visibility[r.id] = !!r.visible_in_creation;
      this._reminder = await this._ws("jarvis_setup/reminder/save",
        { entry_id: this._reminder.entry_id,
          values: { catch_up_hours: this._reminder.config.catch_up_hours,
                    recipient_visibility: visibility } });
      this._reminderSaved = true;
    } catch (e) { this._reminderError = String(e.message || e); }
    this._reminderBusy = false; this._render();
  }
  _renderReminder() {
    const d = this._reminder, c = d?.config || {};
    const main = (d?.recipients || []).filter(r => !r.advanced);
    const advanced = (d?.recipients || []).filter(r => r.advanced);
    const recipientRow = (r) => {
      const icon = r.kind === "phone" ? "📱" : r.kind === "group" ? "👨‍👩‍👧" : "🔔";
      const people = (r.people || []).filter(Boolean).join(" e ");
      const small = r.member_source === "configured"
        ? `Gruppo letto automaticamente${people ? ": " + people : ""}.`
        : r.kind === "phone" ? "Telefono riconosciuto automaticamente."
        : people ? `Persone associate: ${people}.` : "Destinatario di casa.";
      return `<div class="rrow"><span>${icon} ${this._esc(r.name)}<small>${this._esc(small)}${r.available ? "" : " Ora non raggiungibile."}</small></span>
        <span class="rseg"><button data-rvis="${this._esc(r.id)}:1" class="${r.visible_in_creation ? "on" : ""}">Visibile</button><button data-rvis="${this._esc(r.id)}:0" class="${r.visible_in_creation ? "" : "on"}">Nascosto</button></span></div>`;
    };
    const links = [["📅", "Oggi", "I tuoi promemoria di oggi, con Fatto, Rimanda e Salta."],
      ["🔜", "Prossimi", "Le prossime occorrenze e le pause programmate."],
      ["⚙️", "Gestione", "Promemoria e destinatari, separati dalla vista personale."]]
      .map(([e, t, s]) => `<button class="rlink" data-rpanel="1"><span class="re">${e}</span><b>${t}</b><span>${s}</span><span class="rgo">Apri ›</span></button>`).join("");
    const body = !d ? `<div class="rcard">Caricamento configurazione…</div>` : `
      <div class="rsummary"><span class="rpill">✓ Promemoria attivi</span><span class="rpill info">Oggi solo per i destinatari</span><span class="rpill info">Privato oppure Tutti</span></div>
      <section class="rgrid">
      <div class="rcard wide"><h2>Vai al pannello Reminder Hub</h2>
        <p class="rdesc">Qui imposti il comportamento generale. I promemoria si creano e si gestiscono nel pannello.</p>
        <div class="rlinks">${links}</div></div>
      <div class="rcard"><h2>🔄 Dopo un riavvio</h2>
        <p class="rdesc">Se Home Assistant era spento all'orario di un promemoria, al riavvio lo recuperiamo solo se non è troppo vecchio. Oltre la finestra scelta finisce nello storico senza notifica.</p>
        <div class="rrow stack"><span>Recupera i promemoria persi fino a<small>12 ore è il valore consigliato: copre una notte senza svegliarti con promemoria vecchi.</small></span>
        <span class="rseg">${[[0, "Non recuperare"], [6, "6 ore"], [12, "12 ore"], [24, "24 ore"], [48, "48 ore"], [72, "72 ore"]]
          .map(([v, l]) => `<button data-rcatch="${v}" class="${Number(c.catch_up_hours) === v ? "on" : ""}">${l}</button>`).join("")}</span></div>
        <p class="rhint">Il recupero aspetta che i telefoni siano pronti a ricevere, così le notifiche non si perdono durante l'avvio.</p></div>
      <div class="rcard"><h2>👥 Destinatari in creazione</h2>
        <p class="rdesc">Scegli chi compare nell'elenco quando crei un promemoria. Nascondere un destinatario non cancella i promemoria già creati per lui.</p>
        ${main.map(recipientRow).join("") || `<p class="rdesc">Nessun destinatario disponibile.</p>`}
        <p class="rhint">Citofono e servizi tecnici${advanced.length ? ` (${advanced.length})` : ""} restano fuori dall'elenco principale: si vedono solo nella sezione avanzata di Gestione → Destinatari.</p></div>
      <div class="rcard wide"><h2>🔒 Chi vede cosa</h2>
        <p class="rdesc">Regole sempre attive, uguali per tutti.</p>
        <div class="rlinks">${[["🙋", "Oggi, Prossimi e Fatti", "Solo i promemoria di cui sei destinatario, anche se li ha creati un altro."],
          ["✅", "Fatto, Rimanda, Salta", "Solo il destinatario può premere. Nessuna eccezione per chi ha creato il promemoria."],
          ["🌐", "Privato oppure Tutti", "In Gestione: Privato lo vede solo chi l'ha creato, Tutti lo vedono tutti gli utenti di casa."]]
          .map(([e, t, s]) => `<div class="rlink static"><span class="re">${e}</span><b>${t}</b><span>${s}</span></div>`).join("")}</div></div>
      </section>
      ${this._reminderSaved ? `<div class="rok">✓ Modifiche salvate</div>` : ""}
      <button class="rsave" id="rSave" ${this._reminderBusy ? "disabled" : ""}>${this._reminderBusy ? "Salvo…" : "Salva modifiche"}</button>
      <p class="rnote">Le modifiche valgono subito, senza riavviare.</p>`;
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;font-family:system-ui,sans-serif;background:#101112;color:#F5F5F5;min-height:100%}*{box-sizing:border-box}input:focus,select:focus,textarea:focus{outline:none;border-color:#4A7D8F}
      .rwrap{max-width:980px;margin:auto;padding:20px 20px 28px}.rtop{display:flex;align-items:center;gap:10px;flex-wrap:nowrap}.rtop .menu-fallback{width:44px;height:44px;padding:0;display:none;place-items:center;border:0;background:transparent;color:inherit;font-size:24px;cursor:pointer;flex:none}.headTitle{min-width:0;flex:1}
      .rback{font-size:30px;line-height:1;background:transparent;border:0;color:inherit;cursor:pointer;padding:4px 8px}
      .ricon{width:48px;height:48px;border-radius:15px;background:#f4f6f8;border:1px solid rgba(255,255,255,.09);display:grid;place-items:center;font-size:28px;flex:none}.ricon svg{width:42px;height:42px;display:block}
      h1{margin:0;font-size:25px;line-height:1.15;overflow-wrap:anywhere}.rsub{opacity:.65;margin-top:2px}.admin{margin-left:auto;opacity:.65;font-size:13px;border:1px solid rgba(255,255,255,.09);border-radius:99px;padding:7px 12px;white-space:nowrap}
      .rsummary{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}.rpill{background:rgba(52,211,153,.14);color:#34D399;padding:8px 11px;border-radius:99px;font-size:14px}.rpill.info{background:rgba(111,168,187,.14);color:#6FA8BB}
      .rgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:18px}.rcard{background:#1B1C1E;border:1px solid rgba(255,255,255,.09);border-radius:18px;padding:18px;min-width:0}.wide{grid-column:1/-1}
      h2{margin:0 0 6px;font-size:19px}.rdesc{opacity:.75;line-height:1.45;margin:0 0 6px}.rhint{opacity:.6;font-size:13px;line-height:1.45}
      .rrow{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:13px 0;border-top:1px solid rgba(255,255,255,.09)}
      .rrow small{display:block;opacity:.6;margin-top:3px;line-height:1.35}
      .rseg{display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end}.rseg button{background:#232527;color:inherit;border:1px solid rgba(255,255,255,.09);border-radius:99px;padding:9px 13px;font-size:14px;cursor:pointer}
      .rseg button.on{background:#F5F5F5;color:#111;font-weight:700;border-color:#F5F5F5}
      .rlinks{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}
      .rlink{background:#232527;border:1px solid rgba(255,255,255,.09);border-radius:16px;padding:14px;color:inherit;text-align:left;cursor:pointer;font:inherit}
      .rlink.static{cursor:default}.re{font-size:24px}.rlink b{display:block;margin:7px 0 3px;font-size:16px}.rlink span{opacity:.7;font-size:13px;line-height:1.45;display:block}.rlink .re{opacity:1}.rlink .rgo{color:#F5F5F5;font-weight:700;margin-top:9px;opacity:1}
      .rsave{position:sticky;bottom:14px;margin-top:16px;background:linear-gradient(120deg,#1F4E5F,#2F4F74 55%,#4B3F6E);color:#fff;border:0;width:100%;padding:16px;border-radius:14px;font-size:17px;font-weight:800;cursor:pointer;box-shadow:0 10px 28px rgba(0,0,0,.4)}
      .rsave:disabled{opacity:.5}.rnote{opacity:.6;font-size:14px;text-align:center;line-height:1.5}
      .rok{background:rgba(52,211,153,.14);color:#34D399;border-radius:14px;padding:13px;margin-top:14px;font-weight:700}
      .rerr{background:rgba(248,113,113,.14);color:#F87171;border-radius:14px;padding:13px;margin:12px 0}
      @media(max-width:700px){.rgrid{grid-template-columns:1fr}.rlinks{grid-template-columns:1fr}.rwrap{padding:14px}h1{font-size:21px}.admin{display:none}.rrow{gap:10px}.rseg{justify-content:flex-start}.rrow.stack{flex-direction:column;align-items:stretch}}
    </style><main class="rwrap">
      <div class="rtop">${this._menuButton()}<button class="rback" id="rBack" aria-label="Torna a Habix">‹</button>
      <div class="ricon">${this._logo("reminder_hub")}</div><div class="headTitle"><h1>Reminder Hub</h1><div class="rsub">Habix Home Suite · Casa quotidiana</div></div>
      <span class="admin">Solo amministratori</span></div>
      ${this._reminderError ? `<div class="rerr">⚠️ ${this._esc(this._reminderError)}</div>` : ""}${body}</main>`;
    const q = s => this.shadowRoot.querySelector(s);
    q("#rBack").onclick = () => { this._view = "habix"; this._render(); };
    if (!d) return;
    this.shadowRoot.querySelectorAll("[data-rpanel]").forEach(b => b.onclick = () => this._navigate("/reminder-hub"));
    if (q("#rSave")) q("#rSave").onclick = () => this._saveReminder();
    this.shadowRoot.querySelectorAll("[data-rcatch]").forEach(b => b.onclick = () => {
      c.catch_up_hours = Number(b.dataset.rcatch); this._reminderSaved = false; this._render();
    });
    this.shadowRoot.querySelectorAll("[data-rvis]").forEach(b => b.onclick = () => {
      const [id, v] = b.dataset.rvis.split(/:(.+)/).filter(Boolean);
      const item = (d.recipients || []).find(r => r.id === id);
      if (item) item.visible_in_creation = v === "1";
      this._reminderSaved = false; this._render();
    });
  }
  async _openSuite(page, entryId) {
    this._view = "suite"; this._suitePage = page;
    this._suiteError = ""; this._suiteSaved = false;
    if (!this._suite || this._suite.page !== page || entryId) {
      this._suite = null; this._render();
      try {
        this._suite = await this._ws(`jarvis_setup/${page}/get`,
          entryId ? { entry_id: entryId } : {});
      } catch (e) { this._suiteError = String(e.message || e); }
    }
    this._render();
  }
  // Snapshot di ogni campo prima di qualunque re-render (salvataggio,
  // interruttori, aggiunte/rimozioni): un errore di validazione o un
  // re-render non deve mai cancellare ciò che l'utente ha scritto.
  _suiteSnapshot() {
    const d = this._suite;
    if (!d || d.missing || !this.shadowRoot) return;
    const fields = (d.schema || []).flatMap(s => s.fields);
    const fieldOf = key => fields.find(f => f.key === key);
    this.shadowRoot.querySelectorAll("[data-snum]").forEach(i =>
      this._suiteSet(i.dataset.snum, i.value === "" ? null : Number(i.value)));
    this.shadowRoot.querySelectorAll("[data-stext]").forEach(i =>
      this._suiteSet(i.dataset.stext, i.value));
    this.shadowRoot.querySelectorAll("[data-sselect]").forEach(i => {
      const field = fieldOf(i.dataset.sselect);
      let value = i.value;
      if (field?.kind === "select") {
        const option = field.options.find(o => String(o.value) === value);
        if (option) value = option.value;
      }
      this._suiteSet(i.dataset.sselect, value);
    });
    this.shadowRoot.querySelectorAll("[data-szone]").forEach(i => {
      const [index, key] = i.dataset.szone.split(":");
      const zone = (this._suiteGet("zones") || [])[Number(index)];
      if (zone) zone[key] = key === "flow_lpm"
        ? (i.value === "" ? null : Number(i.value)) : i.value;
    });
    this.shadowRoot.querySelectorAll("[data-ssched]").forEach(i => {
      const [index, key] = i.dataset.ssched.split(":");
      const sched = (this._suiteGet("schedules") || [])[Number(index)];
      if (sched) sched[key] = i.value;
    });
    this.shadowRoot.querySelectorAll("[data-sschedmin]").forEach(i => {
      const [index, zoneId] = i.dataset.sschedmin.split(/:(.+)/).filter(Boolean);
      const sched = (this._suiteGet("schedules") || [])[Number(index)];
      if (sched) { sched.zones ??= {}; sched.zones[zoneId] = Number(i.value || 0); }
    });
  }
  async _saveSuite() {
    const d = this._suite;
    this._suiteSnapshot();
    this._suiteBusy = true; this._suiteError = ""; this._suiteSaved = false;
    this._render();
    try {
      this._suite = await this._ws(`jarvis_setup/${d.page}/save`,
        { entry_id: d.entry_id, values: d.config });
      this._suiteSaved = true;
    } catch (e) { this._suiteError = String(e.message || e); }
    this._suiteBusy = false; this._render();
  }
  _suiteGet(key) {
    return key.split(".").reduce((o, p) => (o == null ? o : o[p]),
      this._suite.config);
  }
  _suiteSet(key, value) {
    const parts = key.split(".");
    let cur = this._suite.config;
    for (const p of parts.slice(0, -1)) cur = cur[p] ??= {};
    cur[parts[parts.length - 1]] = value;
    this._suiteSaved = false;
  }
  _renderSuite() {
    const d = this._suite;
    const meta = d?.meta || { name: "Configurazione", icon: "⚙️", subtitle: "Habix Home Suite" };
    const esc = s => this._esc(s);
    const entityOptions = (domains, current) => {
      const items = [];
      for (const dom of domains || [])
        for (const n of (d.entity_options?.[dom] || [])) items.push(n);
      if (current && !items.some(n => n.entity_id === current))
        items.unshift({ entity_id: current, name: current });
      return items;
    };
    const fieldHtml = (f) => {
      const v = this._suiteGet(f.key);
      const label = `<span class="slabel">${esc(f.label)}${f.desc ? `<small>${esc(f.desc)}</small>` : ""}</span>`;
      if (f.kind === "bool")
        return `<div class="srow">${label}<button class="sswitch ${v ? "on" : ""}" data-stoggle="${f.key}" role="switch" aria-checked="${!!v}"><span></span></button></div>`;
      if (f.kind === "number")
        return `<div class="srow">${label}<span class="snum"><input type="number" data-snum="${f.key}" value="${v ?? ""}" min="${f.min}" max="${f.max}" step="${f.step || 1}"><span>${esc(f.unit || "")}</span></span></div>`;
      if (f.kind === "text")
        return `<div class="srow">${label}<input class="stext" type="text" data-stext="${f.key}" value="${esc(v ?? "")}"></div>`;
      if (f.kind === "time")
        return `<div class="srow">${label}<input type="time" data-stext="${f.key}" value="${esc(v ?? "")}"></div>`;
      if (f.kind === "date")
        return `<div class="srow">${label}<input type="date" data-stext="${f.key}" value="${esc(v ?? "")}"></div>`;
      // Selettore cercabile: niente select nativo enorme. Mostra la
      // scelta attuale e filtra per nome/entità mentre scrivi
      // (max 30 risultati, solo domini del campo).
      if (f.searchable && (f.kind === "entity" || f.kind === "notify")) {
        const items = f.kind === "notify" ? [...(d.notify_options || [])]
          : entityOptions(f.domains, v);
        const current = items.find(n => n.entity_id === v);
        return `<div class="smulti"><div class="slabel">${esc(f.label)}${f.desc ? `<small>${esc(f.desc)}</small>` : ""}</div>
          <div class="schips">${v
            ? `<span class="schip">${esc(current?.name || v)}<button data-sclear="${f.key}" aria-label="Rimuovi">×</button></span>`
            : `<span class="snone">Nessuno</span>`}</div>
          <input class="ssearch" type="search" data-ssearch="${f.key}" placeholder="🔍 Cerca e scegli…" autocomplete="off">
          <div class="sresults" data-sresults="${f.key}"></div></div>`;
      }
      if (f.kind === "select")
        return `<div class="srow">${label}<select data-sselect="${f.key}">${f.options.map(o =>
          `<option value="${esc(o.value)}" ${String(o.value) === String(v) ? "selected" : ""}>${esc(o.label)}</option>`).join("")}</select></div>`;
      if (f.kind === "entity") {
        const items = entityOptions(f.domains, v);
        return `<div class="srow">${label}<select data-sselect="${f.key}"><option value="">— nessuno —</option>${items.map(n =>
          `<option value="${esc(n.entity_id)}" ${n.entity_id === v ? "selected" : ""}>${esc(n.name)}</option>`).join("")}</select></div>`;
      }
      if (f.kind === "notify") {
        const items = [...(d.notify_options || [])];
        if (v && !items.some(n => n.entity_id === v))
          items.unshift({ entity_id: v, name: v });
        return `<div class="srow">${label}<select data-sselect="${f.key}"><option value="">Nessuno</option>${items.map(n =>
          `<option value="${esc(n.entity_id)}" ${n.entity_id === v ? "selected" : ""}>${esc(n.name)}</option>`).join("")}</select></div>`;
      }
      if (f.kind === "notify_list" || f.kind === "entities" || f.kind === "users") {
        const selected = v || [];
        const all = f.kind === "users"
          ? (d.users || []).map(u => ({ entity_id: u.id, name: u.name }))
          : f.kind === "notify_list" ? (d.notify_options || [])
          : entityOptions(f.domains, null);
        const nameOf = id => all.find(n => n.entity_id === id)?.name || id;
        const available = all.filter(n => !selected.includes(n.entity_id));
        return `<div class="smulti"><div class="slabel">${esc(f.label)}${f.desc ? `<small>${esc(f.desc)}</small>` : ""}</div>
          <div class="schips">${selected.map(id =>
            `<span class="schip">${esc(nameOf(id))}<button data-sremove="${f.key}:${esc(id)}" aria-label="Rimuovi">×</button></span>`).join("") || `<span class="snone">Nessuno</span>`}</div>
          ${f.searchable
            ? `<input class="ssearch" type="search" data-ssearch="${f.key}" placeholder="🔍 Cerca e aggiungi…" autocomplete="off">
               <div class="sresults" data-sresults="${f.key}"></div>`
            : `<select data-sadd="${f.key}"><option value="">+ Aggiungi…</option>${available.map(n =>
            `<option value="${esc(n.entity_id)}">${esc(n.name)}</option>`).join("")}</select>`}</div>`;
      }
      if (f.kind === "zones") {
        const zones = v || [];
        return `<div class="slist">${zones.map((z, i) => `
          <div class="sitem"><b>💧 ${esc(z.name || "Zona")}</b>
            <div class="srow"><span class="slabel">Nome</span>
              <input class="stext" type="text" data-szone="${i}:name" value="${esc(z.name || "")}"></div>
            <div class="srow"><span class="slabel">Valvola</span>
              <select data-szone="${i}:valve"><option value="">— scegli —</option>${entityOptions(["valve", "switch"], z.valve).map(n =>
                `<option value="${esc(n.entity_id)}" ${n.entity_id === z.valve ? "selected" : ""}>${esc(n.name)}</option>`).join("")}</select></div>
            <div class="srow"><span class="slabel">Portata<small>Vuota = portata ignota, nessuna stima litri.</small></span>
              <span class="snum"><input type="number" data-szone="${i}:flow_lpm" value="${z.flow_lpm ?? ""}" min="0" max="500" step="0.1"><span>L/min</span></span></div>
            <button class="sdel" data-sdelzone="${i}">Rimuovi zona</button></div>`).join("")}
          <button class="sadd" id="sAddZone">+ Zona</button></div>`;
      }
      if (f.kind === "schedules") {
        const schedules = v || [];
        const zones = this._suiteGet("zones") || [];
        const days = ["Lun", "Mar", "Mer", "Gio", "Ven", "Sab", "Dom"];
        return `<div class="slist">${schedules.map((s, i) => `
          <div class="sitem"><b>🕐 ${esc(s.time || "")}</b>
            <div class="srow"><span class="slabel">Ora</span>
              <input type="time" data-ssched="${i}:time" value="${esc(s.time || "")}"></div>
            <div class="srow"><span class="slabel">Attivo</span>
              <button class="sswitch ${s.enabled !== false ? "on" : ""}" data-sschedenabled="${i}" role="switch"><span></span></button></div>
            <div class="schips">${days.map((day, di) =>
              `<button class="sday ${(s.weekdays || []).includes(di) ? "on" : ""}" data-sday="${i}:${di}">${day}</button>`).join("")}</div>
            <div class="srow"><span class="slabel">Modo</span>
              <select data-ssched="${i}:mode">
                <option value="sequenza" ${s.mode !== "insieme" ? "selected" : ""}>In sequenza</option>
                <option value="insieme" ${s.mode === "insieme" ? "selected" : ""}>Insieme</option>
              </select></div>
            ${zones.map(z => `<div class="srow"><span class="slabel">${esc(z.name)}</span>
              <span class="snum"><input type="number" data-sschedmin="${i}:${esc(z.id)}" value="${s.zones?.[z.id] ?? 0}" min="0" max="1440" step="1"><span>min</span></span></div>`).join("")}
            <button class="sdel" data-sdelsched="${i}">Rimuovi orario</button></div>`).join("")}
          <button class="sadd" id="sAddSched">+ Orario</button></div>`;
      }
      return "";
    };
    let body = "";
    if (!d) body = `<div class="scard">Caricamento configurazione…</div>`;
    else if (d.missing) body = `
      <div class="scard"><h2>⚠ Non installata o non ancora configurata</h2>
      <p class="sdesc">${esc(meta.name)} non risulta configurata su questa casa,
      quindi qui non c'è ancora nulla da modificare.</p>
      <p class="sdesc">Se non è installata, installala dal Centro aggiornamenti
      (riavvio separato, mai automatico). Se è installata ma non configurata,
      configurala da Home Assistant e poi torna qui: la pagina comparirà da sola.</p>
      <div class="sactions">
        <button class="sadd" id="sMissingUpdates">⬆ Centro aggiornamenti</button>
        <button class="sadd" data-slink="/config/integrations/integration/${esc(meta.domain || "")}">Configura in Home Assistant</button>
      </div></div>`;
    else {
      const entrySelect = d.entries.length > 1 || d.page === "appliance"
        ? `<div class="scard"><h2>${d.page === "appliance" ? "🏠 Elettrodomestici seguiti" : "Configurazioni"}</h2>
           <p class="sdesc">${d.page === "appliance"
             ? "Ogni elettrodomestico ha la sua scheda: sensori, comandi, notifiche e manutenzione. Qui li apri uno per uno."
             : "Scegli quale configurazione modificare."}</p>
           <div class="sentries">${d.entries.map(e =>
             `<button class="sentry ${e.entry_id === d.entry_id ? "on" : ""}" data-sentry="${e.entry_id}">${esc(e.name || e.title)}${e.kind === "home" ? " · Casa" : e.kind === "climate" ? " · Climatizzatore" : ""}</button>`).join("")}</div>
           ${d.page === "appliance" ? `<div class="sactions">
             <button class="sadd" data-slink="/config/integrations/integration/appliance_monitor">+ Elettrodomestico / Climatizzatore</button>
             <button class="sdel" id="sRemoveAppliance">Rimuovi questa scheda</button></div>` : ""}
           </div>` : "";
      const actions = {
        smart_basket: "",
        fracarro: `<button class="sadd" data-slink="/config/integrations/integration/fracarro_defender">Cambia codice…</button>`,
        caleffi: `<button class="sadd" data-slink="/config/integrations/integration/caleffi_code">Cambia account…</button>`,
        water: "", appliance: "",
      }[d.page] || "";
      body = `
        <div class="ssummary">${(d.summary || []).map(s =>
          `<span class="spill">${esc(s)}</span>`).join("")}</div>
        ${entrySelect}
        <section class="sgrid">${d.schema.map(section => `
          <div class="scard"><h2>${section.icon} ${esc(section.title)}</h2>
          ${section.desc ? `<p class="sdesc">${esc(section.desc)}</p>` : ""}
          ${section.fields.map(fieldHtml).join("")}</div>`).join("")}
        </section>
        ${actions ? `<div class="sactions">${actions}</div>` : ""}
        ${this._suiteSaved ? `<div class="sok">✓ Modifiche salvate</div>` : ""}
        <button class="ssave" id="sSave" ${this._suiteBusy ? "disabled" : ""}>${this._suiteBusy ? "Salvo…" : "Salva modifiche"}</button>
        <p class="snote">Le modifiche valgono subito, senza riavviare.</p>`;
    }
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;font-family:system-ui,sans-serif;background:#101112;color:#F5F5F5;min-height:100%}*{box-sizing:border-box}input:focus,select:focus,textarea:focus{outline:none;border-color:#4A7D8F}
      .swrap{max-width:980px;margin:auto;padding:20px}.stop{display:flex;align-items:center;gap:10px;flex-wrap:nowrap}.stop .menu-fallback{width:44px;height:44px;padding:0;display:none;place-items:center;border:0;background:transparent;color:inherit;font-size:24px;cursor:pointer;flex:none}.headTitle{min-width:0;flex:1}
      .sback{border:0;background:transparent;color:inherit;font-size:30px;cursor:pointer;padding:4px 2px;flex:none}
      .sicon{width:48px;height:48px;border-radius:15px;background:#f4f6f8;display:grid;place-items:center;font-size:28px;flex:none}.sicon svg{width:42px;height:42px;display:block}
      h1{margin:0;font-size:25px;line-height:1.15;overflow-wrap:anywhere}.ssub{opacity:.65}.sadmin{margin-left:auto;opacity:.65;font-size:13px;border:1px solid rgba(255,255,255,.09);border-radius:999px;padding:6px 12px}
      .ssummary{display:flex;gap:10px;flex-wrap:wrap;margin:14px 0}
      .spill{background:rgba(52,211,153,.14);color:#34D399;padding:8px 11px;border-radius:99px;font-size:14px}
      .sgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}.scard{min-width:0}.slabel{min-width:0;overflow-wrap:anywhere}
      .scard{background:#1B1C1E;border:1px solid rgba(255,255,255,.09);border-radius:18px;padding:18px;margin-top:14px}
      .sgrid .scard{margin-top:0}
      .scard h2{margin:0 0 6px;font-size:19px}.sdesc{opacity:.7;line-height:1.45}
      .srow{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:11px 0;border-top:1px solid rgba(255,255,255,.09)}
      .slabel{display:block}.slabel small{display:block;opacity:.65;margin-top:3px;line-height:1.35}
      .sswitch{width:52px;height:30px;border-radius:99px;border:0;background:#3A3D40;position:relative;flex:none;cursor:pointer}
      .sswitch span{position:absolute;left:4px;top:4px;width:22px;height:22px;border-radius:50%;background:#D4D4D8;transition:.15s}
      .sswitch.on{background:#2F5F73}.sswitch.on span{left:26px;background:#fff}
      input,select{background:#141516;color:inherit;border:1px solid rgba(255,255,255,.09);border-radius:12px;padding:10px;font-size:16px;max-width:55%}
      .stext{min-width:180px}.snum{display:flex;align-items:center;gap:7px}.snum input{width:110px;max-width:none}
      .smulti{padding:11px 0;border-top:1px solid rgba(255,255,255,.09)}
      .smulti select{margin-top:10px;max-width:100%;width:100%}
      .ssearch{width:100%;max-width:100%;margin-top:4px}
      .sresults{display:flex;flex-direction:column;gap:6px;margin-top:8px}
      .spick{text-align:left;background:#232527;color:#F5F5F5;border:1px solid rgba(255,255,255,.09);border-radius:12px;padding:10px 12px;cursor:pointer;font-size:15px}
      .spick small{display:block;opacity:.6;font-size:12px;margin-top:2px}
      .snomatch{opacity:.65;font-size:14px;padding:6px 2px}
      .schips{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}
      .schip{display:inline-flex;gap:6px;align-items:center;background:#232527;border:1px solid rgba(255,255,255,.09);border-radius:99px;padding:7px 8px 7px 12px;font-size:14px}
      .schip button{border:0;background:#232527;color:inherit;border-radius:50%;width:22px;height:22px;cursor:pointer}
      .snone{opacity:.6}.sday{border:0;border-radius:99px;padding:8px 12px;background:#232527;color:inherit;cursor:pointer}
      .sday.on{background:#F5F5F5;color:#111;font-weight:700}
      .sitem{border:1px solid rgba(255,255,255,.09);border-radius:16px;padding:14px;margin:12px 0}
      .sadd,.sdel{border:0;border-radius:12px;padding:11px 16px;font-weight:700;cursor:pointer;margin-top:10px}
      .sadd{background:#232527;color:#F5F5F5;border:1px solid rgba(255,255,255,.09)}.sdel{background:rgba(248,113,113,.14);color:#F87171}
      .sentries{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
      .sentry{border:1px solid rgba(255,255,255,.09);background:transparent;color:inherit;border-radius:99px;padding:9px 14px;cursor:pointer;font-size:14px}
      .sentry.on{background:#F5F5F5;color:#111;font-weight:700;border-color:#F5F5F5}
      .sactions{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}
      .ssave{position:sticky;bottom:14px;margin-top:16px;background:linear-gradient(120deg,#1F4E5F,#2F4F74 55%,#4B3F6E);color:#fff;border:0;width:100%;padding:16px;border-radius:14px;font-size:17px;font-weight:800;cursor:pointer}
      .ssave:disabled{opacity:.5}.snote{opacity:.6;font-size:14px;text-align:center}
      .sok{background:rgba(52,211,153,.14);color:#34D399;border-radius:14px;padding:13px;margin-top:14px;font-weight:700}
      .serr{background:rgba(248,113,113,.14);color:#F87171;border-radius:14px;padding:13px;margin:12px 0}
      @media(max-width:700px){.sgrid{grid-template-columns:minmax(0,1fr)}.swrap{padding:14px}h1{font-size:21px}.sadmin{display:none}input,select{max-width:52%}}
    </style><main class="swrap">
      <div class="stop">${this._menuButton()}<button class="sback" id="sBack" aria-label="Torna a Habix">‹</button>
      <div class="sicon">${this._logo(meta.domain) || meta.icon}</div>
      <div class="headTitle"><h1>${esc(meta.name)}</h1><div class="ssub">${esc(meta.subtitle)}</div></div>
      <span class="sadmin">Solo amministratori</span></div>
      ${this._suiteError ? `<div class="serr">⚠️ ${esc(this._suiteError)}</div>` : ""}${body}</main>`;
    const q = s => this.shadowRoot.querySelector(s);
    q("#sBack").onclick = () => { this._view = "habix"; this._render(); };
    if (!d) return;
    if (q("#sMissingUpdates")) q("#sMissingUpdates").onclick =
      () => this._openUpdates();
    // Selettori cercabili: filtro live senza re-render (il form resta
    // intatto), scelta con snapshot preventivo.
    this.shadowRoot.querySelectorAll("[data-ssearch]").forEach(input => {
      const key = input.dataset.ssearch;
      const field = (d.schema || []).flatMap(x => x.fields)
        .find(f => f.key === key);
      const box = this.shadowRoot.querySelector(
        `[data-sresults="${key}"]`);
      if (!field || !box) return;
      const all = field.kind === "notify" ? [...(d.notify_options || [])]
        : entityOptions(field.domains, null);
      input.oninput = () => {
        const query = input.value.trim().toLowerCase();
        if (!query) { box.innerHTML = ""; return; }
        const selected = field.kind === "entities"
          ? (this._suiteGet(key) || []) : [];
        const matches = all.filter(n =>
          !selected.includes(n.entity_id) &&
          `${n.name} ${n.entity_id}`.toLowerCase().includes(query)
        ).slice(0, 30);
        box.innerHTML = matches.length ? matches.map(n =>
          `<button class="spick" data-spick="${esc(n.entity_id)}">${esc(n.name)}<small>${esc(n.entity_id)}</small></button>`).join("")
          : `<div class="snomatch">Nessun risultato per «${esc(input.value.trim())}».</div>`;
      };
      box.onclick = e => {
        const btn = e.target.closest("[data-spick]");
        if (!btn) return;
        this._suiteSnapshot();
        if (field.kind === "entities") {
          const current = this._suiteGet(key) || [];
          this._suiteSet(key, [...new Set([...current, btn.dataset.spick])]);
        } else this._suiteSet(key, btn.dataset.spick);
        this._render();
      };
    });
    this.shadowRoot.querySelectorAll("[data-sclear]").forEach(b =>
      b.onclick = () => {
        this._suiteSnapshot();
        this._suiteSet(b.dataset.sclear, "");
        this._render();
      });
    if (q("#sSave")) q("#sSave").onclick = () => this._saveSuite();
    this.shadowRoot.querySelectorAll("[data-sentry]").forEach(b =>
      b.onclick = () => this._openSuite(d.page, b.dataset.sentry));
    this.shadowRoot.querySelectorAll("[data-slink]").forEach(b =>
      b.onclick = () => this._navigate(b.dataset.slink));
    if (q("#sRemoveAppliance")) q("#sRemoveAppliance").onclick = async () => {
      const name = d.config.name || d.title;
      if (!confirm(`Rimuovere «${name}» da Appliance Monitor?`)) return;
      try {
        const res = await this._ws("jarvis_setup/appliance/remove",
          { entry_id: d.entry_id, confirm: true });
        if (res.entries && !res.config) { this._suite = null; this._view = "habix"; }
        else this._suite = res;
        this._suiteSaved = true;
      } catch (e) { this._suiteError = String(e.message || e); }
      this._render();
    };
    this.shadowRoot.querySelectorAll("[data-stoggle]").forEach(b =>
      b.onclick = () => {
        const k = b.dataset.stoggle;
        this._suiteSnapshot();
        this._suiteSet(k, !this._suiteGet(k)); this._render();
      });
    this.shadowRoot.querySelectorAll("[data-snum]").forEach(i =>
      i.onchange = () => this._suiteSet(i.dataset.snum,
        i.value === "" ? null : Number(i.value)));
    this.shadowRoot.querySelectorAll("[data-stext]").forEach(i =>
      i.onchange = () => this._suiteSet(i.dataset.stext, i.value));
    this.shadowRoot.querySelectorAll("[data-sselect]").forEach(i =>
      i.onchange = () => {
        const field = d.schema.flatMap(s => s.fields)
          .find(f => f.key === i.dataset.sselect);
        let value = i.value;
        if (field?.kind === "select") {
          const option = field.options.find(o => String(o.value) === value);
          if (option) value = option.value;
        }
        this._suiteSet(i.dataset.sselect, value);
      });
    this.shadowRoot.querySelectorAll("[data-sadd]").forEach(i =>
      i.onchange = () => {
        if (!i.value) return;
        this._suiteSnapshot();
        const current = this._suiteGet(i.dataset.sadd) || [];
        this._suiteSet(i.dataset.sadd, [...new Set([...current, i.value])]);
        this._render();
      });
    this.shadowRoot.querySelectorAll("[data-sremove]").forEach(b =>
      b.onclick = () => {
        this._suiteSnapshot();
        const [key, id] = b.dataset.sremove.split(/:(.+)/).filter(Boolean);
        this._suiteSet(key,
          (this._suiteGet(key) || []).filter(x => x !== id));
        this._render();
      });
    this.shadowRoot.querySelectorAll("[data-szone]").forEach(i =>
      i.onchange = () => {
        const [index, key] = i.dataset.szone.split(":");
        const zone = this._suiteGet("zones")[Number(index)];
        zone[key] = key === "flow_lpm"
          ? (i.value === "" ? null : Number(i.value)) : i.value;
        this._suiteSaved = false;
      });
    this.shadowRoot.querySelectorAll("[data-sdelzone]").forEach(b =>
      b.onclick = () => {
        this._suiteSnapshot();
        const zones = this._suiteGet("zones");
        const [removed] = zones.splice(Number(b.dataset.sdelzone), 1);
        for (const s of this._suiteGet("schedules") || [])
          if (s.zones) delete s.zones[removed.id];
        this._suiteSaved = false; this._render();
      });
    if (q("#sAddZone")) q("#sAddZone").onclick = () => {
      this._suiteSnapshot();
      const zones = this._suiteGet("zones");
      let n = zones.length + 1;
      while (zones.some(z => z.id === `zona_${n}`)) n++;
      zones.push({ id: `zona_${n}`, name: `Zona ${n}`, valve: "" });
      this._suiteSaved = false; this._render();
    };
    this.shadowRoot.querySelectorAll("[data-ssched]").forEach(i =>
      i.onchange = () => {
        const [index, key] = i.dataset.ssched.split(":");
        this._suiteGet("schedules")[Number(index)][key] = i.value;
        this._suiteSaved = false;
      });
    this.shadowRoot.querySelectorAll("[data-sschedenabled]").forEach(b =>
      b.onclick = () => {
        this._suiteSnapshot();
        const s = this._suiteGet("schedules")[Number(b.dataset.sschedenabled)];
        s.enabled = s.enabled === false; this._suiteSaved = false; this._render();
      });
    this.shadowRoot.querySelectorAll("[data-sday]").forEach(b =>
      b.onclick = () => {
        this._suiteSnapshot();
        const [index, day] = b.dataset.sday.split(":").map(Number);
        const s = this._suiteGet("schedules")[index];
        s.weekdays = (s.weekdays || []).includes(day)
          ? s.weekdays.filter(x => x !== day) : [...(s.weekdays || []), day];
        this._suiteSaved = false; this._render();
      });
    this.shadowRoot.querySelectorAll("[data-sschedmin]").forEach(i =>
      i.onchange = () => {
        const [index, zoneId] = i.dataset.sschedmin.split(/:(.+)/).filter(Boolean);
        const s = this._suiteGet("schedules")[Number(index)];
        s.zones ??= {}; s.zones[zoneId] = Number(i.value || 0);
        this._suiteSaved = false;
      });
    this.shadowRoot.querySelectorAll("[data-sdelsched]").forEach(b =>
      b.onclick = () => {
        this._suiteSnapshot();
        this._suiteGet("schedules").splice(Number(b.dataset.sdelsched), 1);
        this._suiteSaved = false; this._render();
      });
    if (q("#sAddSched")) q("#sAddSched").onclick = () => {
      this._suiteSnapshot();
      const zones = this._suiteGet("zones") || [];
      this._suiteGet("schedules").push({
        id: Math.random().toString(16).slice(2, 10), time: "06:00",
        weekdays: [0, 1, 2, 3, 4, 5, 6], mode: "sequenza", enabled: true,
        zones: Object.fromEntries(zones.map(z => [z.id, 10])),
      });
      this._suiteSaved = false; this._render();
    };
  }
  _renderJarvisCards() {
    const cards = [
      ["🗂️", "Sezioni collassabili", "Stanze a fisarmonica sul telefono, espanse su PC."],
      ["👋", "Benvenuto", "Saluto, meteo e pulsanti di stato della Home."],
      ["🛋️", "Stanza", "Cerchio colorato, temperatura e comandi rapidi."],
      ["🧑", "Persona", "Foto, presenza e stato in italiano."],
      ["📹", "Telecamera", "Anteprima ferma, tocco per il live."],
      ["🎛️", "Preset", "Scelte a icona: riscaldamento, modi, funzioni."],
      ["💡", "Stato", "Icona, titolo e pillola parlante colorata."],
      ["🛡️", "Allarme", "Tocco per il codice, pressione lunga per il dettaglio."],
      ["🏷️", "Chip", "Etichette parlanti con stato e valore."],
      ["📑", "Schede (tab)", "Pannelli a pillola con conteggio automatico."],
      ["🔲", "Griglia", "Colonne responsive per telefono, tablet e PC."],
      ["💡", "Luce", "Tocco on/off, pressione lunga per colori e luminosità."],
      ["🔠", "Titolo", "Titolo di sezione con sottotitolo."],
      ["📋", "Dettaglio allarme", "Partizioni, linee e guasti in sola lettura."],
    ];
    const item = (this._data?.habix?.items || [])
      .find(i => i.domain === "jarvis_cards");
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;font-family:system-ui,sans-serif;background:#101112;color:#F5F5F5;min-height:100%}*{box-sizing:border-box}input:focus,select:focus,textarea:focus{outline:none;border-color:#4A7D8F}
      .swrap{max-width:980px;margin:auto;padding:20px}.stop{display:flex;align-items:center;gap:10px;flex-wrap:nowrap}.stop .menu-fallback{width:44px;height:44px;padding:0;display:none;place-items:center;border:0;background:transparent;color:inherit;font-size:24px;cursor:pointer;flex:none}.headTitle{min-width:0;flex:1}
      .sback{border:0;background:transparent;color:inherit;font-size:30px;cursor:pointer;padding:4px 2px;flex:none}
      .sicon{width:48px;height:48px;border-radius:15px;background:#f4f6f8;display:grid;place-items:center;font-size:28px;flex:none}.sicon svg{width:42px;height:42px;display:block}
      h1{margin:0;font-size:25px;line-height:1.15;overflow-wrap:anywhere}.ssub{opacity:.65}.sadmin{margin-left:auto;opacity:.65;font-size:13px;border:1px solid rgba(255,255,255,.09);border-radius:999px;padding:6px 12px}
      .ssummary{display:flex;gap:10px;flex-wrap:wrap;margin:14px 0}
      .spill{background:rgba(52,211,153,.14);color:#34D399;padding:8px 11px;border-radius:99px;font-size:14px}
      .sgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
      .scard{background:#1B1C1E;border:1px solid rgba(255,255,255,.09);border-radius:18px;padding:18px}
      .scard h2{margin:0 0 6px;font-size:19px}.sdesc{opacity:.75;line-height:1.5}
      .jcards{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}
      .jcard{border:1px solid rgba(255,255,255,.09);border-radius:16px;padding:14px}
      .jcard b{display:block;margin:6px 0 4px}.jcard span{opacity:.7;font-size:14px;line-height:1.4}
      .snote{opacity:.65;text-align:center;margin-top:18px;line-height:1.5}
      @media(max-width:700px){.sgrid,.jcards{grid-template-columns:1fr}.swrap{padding:14px}h1{font-size:21px}.sadmin{display:none}}
    </style><main class="swrap">
      <div class="stop">${this._menuButton()}<button class="sback" id="sBack" aria-label="Torna a Habix">‹</button>
      <div class="sicon">${this._logo("jarvis_cards")}</div>
      <div class="headTitle"><h1>Habix Cards</h1><div class="ssub">Habix Home Suite · Plance</div></div>
      <span class="sadmin">Solo amministratori</span></div>
      <div class="ssummary"><span class="spill">✓ Installata e attiva${item?.version ? " · v" + this._esc(item.version) : ""}</span>
      <span class="spill">Nessuna opzione generale</span></div>
      <section class="sgrid">
        <div class="scard"><h2>✅ Nessuna configurazione generale</h2>
          <p class="sdesc">Habix Cards non ha opzioni globali da impostare qui: è la raccolta
          delle card usate nelle plance. Ogni card si configura dove la usi, nel suo editor
          visivo in plancia, con anteprima dal vivo.</p></div>
        <div class="scard"><h2>🎨 Editor visivo per ogni card</h2>
          <p class="sdesc">Campi guidati, copia/incolla configurazione e annulla/ripeti.
          Pensate per il telefono: compatte su mobile, a colonne su PC, stati scritti per esteso.</p>
          <p class="sdesc">🛒 La spesa sta in Smart Basket: lista e carte fedeltà hanno la loro pagina Habix.</p></div>
      </section>
      <div class="scard" style="margin-top:14px"><h2>🧩 Le 14 card disponibili</h2>
        <p class="sdesc">Da aggiungere in qualsiasi plancia. Questa pagina serve solo a vedere
        cosa c'è e a controllare che sia tutto installato.</p>
        <div class="jcards">${cards.map(([icon, name, desc]) =>
          `<div class="jcard"><span style="font-size:24px">${icon}</span><b>${name}</b><span>${desc}</span></div>`).join("")}</div></div>
      <p class="snote">Pagina informativa: non c'è nulla da salvare. Le singole card si
      configurano nel loro editor in plancia. Gli aggiornamenti arrivano dal Marketplace,
      solo quando lo decidi tu: mai in automatico.</p>
    </main>`;
    this.shadowRoot.querySelector("#sBack").onclick = () => {
      this._view = "habix"; this._render();
    };
  }
  // --- Backup configurazioni + centro aggiornamenti (0.5.0) ---
  _b64(bytes) {
    let s = "";
    for (let i = 0; i < bytes.length; i += 0x8000)
      s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    return btoa(s);
  }
  _unb64(text) {
    const s = atob(text);
    return Uint8Array.from(s, c => c.charCodeAt(0));
  }
  async _backupKey(password, salt, iterations) {
    const material = await crypto.subtle.importKey(
      "raw", new TextEncoder().encode(password), "PBKDF2", false, ["deriveKey"]);
    return crypto.subtle.deriveKey(
      { name: "PBKDF2", salt, iterations, hash: "SHA-256" }, material,
      { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
  }
  async _encryptBackup(backup, password) {
    // Cifratura solo nel browser: la password non arriva a Home Assistant.
    const salt = crypto.getRandomValues(new Uint8Array(16));
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const key = await this._backupKey(password, salt, 310000);
    const data = await crypto.subtle.encrypt(
      { name: "AES-GCM", iv }, key,
      new TextEncoder().encode(JSON.stringify(backup)));
    return { schema: "habix-backup-encrypted/1", kdf: "PBKDF2-SHA256",
      iterations: 310000, cipher: "AES-GCM-256",
      salt: this._b64(salt), iv: this._b64(iv),
      data: this._b64(new Uint8Array(data)) };
  }
  async _decryptBackup(file, password) {
    const key = await this._backupKey(
      password, this._unb64(file.salt), file.iterations || 310000);
    const plain = await crypto.subtle.decrypt(
      { name: "AES-GCM", iv: this._unb64(file.iv) }, key, this._unb64(file.data));
    return JSON.parse(new TextDecoder().decode(plain));
  }
  async _openBackup() {
    this._view = "backup";
    this._bk = this._bk || { selected: null, password: "", importPassword: "",
      preview: null, payload: null, pendingEncrypted: null, fileName: "",
      confirm: false, error: "", busy: false, result: null, info: null };
    this._render();
    if (!this._bk.info) {
      try {
        this._bk.info = await this._ws("jarvis_setup/backup/get");
        if (!this._bk.selected)
          this._bk.selected = new Set(this._bk.info.sections
            .filter(s => s.available).map(s => s.key));
      } catch (e) { this._bk.error = String(e.message || e); }
      this._render();
    }
  }
  async _downloadBackup() {
    const bk = this._bk;
    bk.busy = true; bk.error = ""; bk.result = null; this._render();
    try {
      const backup = await this._ws("jarvis_setup/backup/export",
        { sections: [...bk.selected] });
      const payload = bk.password
        ? await this._encryptBackup(backup, bk.password) : backup;
      const stamp = new Date().toISOString().slice(0, 10);
      const blob = new Blob([JSON.stringify(payload, null, 2)],
        { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `habix-backup-${stamp}.json`;
      a.click();
      URL.revokeObjectURL(a.href);
      bk.result = bk.password
        ? "✓ Backup cifrato scaricato. Conserva la password: senza, il file non si apre."
        : "✓ Backup scaricato (non cifrato: non contiene credenziali, ma tienilo al sicuro).";
      bk.password = "";
    } catch (e) { bk.error = String(e.message || e); }
    bk.busy = false; this._render();
  }
  async _previewBackup(payload) {
    const bk = this._bk;
    bk.payload = payload;
    bk.preview = await this._ws("jarvis_setup/backup/preview", { payload });
    bk.restoreSelected = new Set(bk.preview.sections
      .filter(s => s.selected).map(s => s.key));
    bk.confirm = false;
  }
  async _importBackupFile(file) {
    const bk = this._bk;
    bk.busy = true; bk.error = ""; bk.result = null; bk.preview = null;
    bk.fileName = file.name; this._render();
    try {
      const parsed = JSON.parse(await file.text());
      if (parsed.schema === "habix-backup-encrypted/1") {
        bk.pendingEncrypted = parsed;
        bk.result = "🔒 Backup cifrato: inserisci la password per vederne l'anteprima.";
      } else {
        bk.pendingEncrypted = null;
        await this._previewBackup(parsed);
      }
    } catch (e) { bk.error = String(e.message || e); }
    bk.busy = false; this._render();
  }
  async _unlockBackup() {
    const bk = this._bk;
    bk.busy = true; bk.error = ""; this._render();
    try {
      const payload = await this._decryptBackup(
        bk.pendingEncrypted, bk.importPassword);
      bk.pendingEncrypted = null; bk.importPassword = "";
      await this._previewBackup(payload);
      bk.result = null;
    } catch (e) {
      bk.error = "Password sbagliata o file danneggiato: il backup non si apre. Riprova.";
    }
    bk.busy = false; this._render();
  }
  async _restoreBackup() {
    const bk = this._bk;
    bk.busy = true; bk.error = ""; this._render();
    try {
      const res = await this._ws("jarvis_setup/backup/restore", {
        payload: bk.payload, sections: [...bk.restoreSelected],
        confirm: true });
      bk.restoreResults = res.results;
      bk.preview = null; bk.payload = null; bk.confirm = false;
      bk.info = null;
      bk.result = "Ripristino terminato: controlla l'esito di ogni sezione qui sotto.";
      this._bk.info = await this._ws("jarvis_setup/backup/get").catch(() => null);
    } catch (e) { bk.error = String(e.message || e); }
    bk.busy = false; this._render();
  }
  _sectionHead(title, subtitle) {
    return `<div class="btop">
      ${this._menuButton()}
      <div class="bicon">${this._logo("habix")}</div>
      <div class="btitle"><h1>${title}</h1><div class="bsub">${subtitle}</div></div>
      <button class="bback" id="bBack" aria-label="Torna alle integrazioni">←<span> Integrazioni</span></button></div>`;
  }
  _bindSectionHead() {
    this._syncMenu();
    const q = s => this.shadowRoot.querySelector(s);
    if (q("#menuBtn")) q("#menuBtn").onclick = () => this.dispatchEvent(
      new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
    if (q("#bBack")) q("#bBack").onclick = () => {
      this._view = "habix"; this._render();
    };
  }
  _backupStyle() {
    return `<style>
      :host{display:block;font-family:system-ui,sans-serif;background:#101112;color:#F5F5F5;min-height:100%}*{box-sizing:border-box}input:focus,select:focus,textarea:focus{outline:none;border-color:#4A7D8F}
      .bwrap{max-width:980px;margin:auto;padding:20px}
      .btop{display:flex;align-items:center;gap:10px;flex-wrap:nowrap}.btitle{min-width:0;flex:1}
      .menu-fallback{width:44px;height:44px;padding:0;display:none;place-items:center;border:0;background:transparent;color:inherit;font-size:24px;cursor:pointer}
      .bicon{width:48px;height:48px;border-radius:15px;background:#f4f6f8;display:grid;place-items:center;flex:none}.bicon svg{width:42px;height:42px;display:block}
      h1{margin:0;font-size:25px;line-height:1.15;overflow-wrap:anywhere}.bsub{opacity:.65}
      .bback{margin-left:auto;flex:none;border:1px solid rgba(255,255,255,.09);background:transparent;color:inherit;border-radius:999px;padding:9px 16px;font-weight:700;cursor:pointer}
      .bgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:18px}
      .bcard{background:#1B1C1E;border:1px solid rgba(255,255,255,.09);border-radius:18px;padding:18px;min-width:0}
      .bwide{grid-column:1/-1}.bcard h2{margin:0 0 6px;font-size:19px}
      .bdesc{opacity:.72;line-height:1.45}
      .brow{display:flex;gap:12px;align-items:flex-start;padding:12px 0;border-top:1px solid rgba(255,255,255,.09)}
      .brow input[type=checkbox]{width:22px;height:22px;accent-color:#2F5F73;flex:none;margin-top:2px}
      .brow b{display:block}.brow small{opacity:.68;line-height:1.4;display:block;margin-top:2px}
      .bcount{margin-left:auto;opacity:.65;font-size:13px;white-space:nowrap}
      .btext{width:100%;background:#141516;color:inherit;border:1px solid rgba(255,255,255,.09);border-radius:12px;padding:12px;font-size:16px;margin:6px 0}
      .bprimary{background:linear-gradient(120deg,#1F4E5F,#2F4F74 55%,#4B3F6E);color:#fff;border:0;width:100%;padding:15px;border-radius:14px;font-size:16px;font-weight:800;cursor:pointer;margin-top:12px}
      .bprimary:disabled{opacity:.45;cursor:not-allowed}
      .bghost{background:#232527;color:#F5F5F5;border:1px solid rgba(255,255,255,.09);border-radius:14px;padding:12px 18px;font-weight:700;cursor:pointer}
      .berr{background:rgba(248,113,113,.14);color:#F87171;border-radius:14px;padding:13px;margin:14px 0;line-height:1.45}
      .bok{background:rgba(52,211,153,.14);color:#34D399;border-radius:14px;padding:13px;margin:14px 0;line-height:1.45}
      .bwarn{background:rgba(251,191,36,.14);color:#FBBF24;border-radius:14px;padding:13px;margin:14px 0;line-height:1.45}
      .bchip{border:1px solid;border-radius:999px;padding:3px 10px;font-size:12px;font-weight:700;white-space:nowrap}
      .bchip.ok{color:#34D399}.bchip.attenzione{color:#FBBF24}.bchip.ignota{color:#7D838A}
      .bver{opacity:.75;font-size:14px}.bver b{opacity:1}
      details{margin-top:8px}summary{cursor:pointer;font-weight:700;padding:6px 0}
      .bsummary{white-space:pre-wrap;opacity:.8;font-size:14px;line-height:1.5;max-height:220px;overflow:auto}
      a{color:#6FA8BB}
      @media(max-width:700px){.bgrid{grid-template-columns:1fr}.bwrap{padding:12px}.btop{gap:6px}.bicon{width:42px;height:42px;border-radius:13px}.bicon svg{width:34px;height:34px}h1{font-size:19px;white-space:nowrap}.bsub{font-size:12px;line-height:1.3}.bback{padding:7px 10px}.bback span{display:none}}
    </style>`;
  }
  _renderBackup() {
    const bk = this._bk || {};
    const info = bk.info;
    const sections = !info ? `<div class="bcard bwide">Lettura delle sezioni in corso…</div>`
      : info.sections.map(s => `
        <label class="brow"><input type="checkbox" data-bk-section="${s.key}"
          ${bk.selected?.has(s.key) ? "checked" : ""} ${s.available ? "" : "disabled"}>
          <span><b>${this._esc(s.label)}</b><small>${this._esc(s.description)}</small>
          ${s.note ? `<small>⚠️ ${this._esc(s.note)}</small>` : ""}</span>
          <span class="bcount">${s.available ? s.count + " voci" : "assente"}</span></label>`).join("");
    const preview = bk.preview ? `
      <div class="bcard bwide"><h2>Anteprima ripristino</h2>
      <p class="bdesc">Backup del ${this._esc(bk.preview.created_at || "?")} ·
        Suite v${this._esc(bk.preview.suite_version || "?")} ·
        Home Assistant ${this._esc(bk.preview.ha_version || "?")}.
        Scegli le sezioni: nulla viene eliminato, le voci già presenti
        vengono aggiornate e i segreti attuali restano intatti.</p>
      ${bk.preview.unknown_sections?.length ? `<div class="bwarn">⚠️ Sezioni sconosciute ignorate: ${bk.preview.unknown_sections.map(x => this._esc(x)).join(", ")}</div>` : ""}
      ${bk.preview.sections.map(s => `
        <label class="brow"><input type="checkbox" data-bk-restore="${s.key}"
          ${bk.restoreSelected?.has(s.key) ? "checked" : ""} ${s.restorable ? "" : "disabled"}>
          <span><b>${this._esc(s.label)}</b>
          <small>Nel backup: ${s.in_backup} voci · qui ora: ${s.current} voci${s.restorable ? "" : " · non ripristinabile automaticamente"}</small>
          ${s.conflicts.map(c => `<small>• ${this._esc(c)}</small>`).join("")}</span></label>`).join("")}
      <label class="brow"><input type="checkbox" id="bkConfirm" ${bk.confirm ? "checked" : ""}>
        <span><b>Confermo il ripristino delle sezioni scelte</b>
        <small>Le integrazioni interessate possono ricaricarsi; Home Assistant non viene riavviato.</small></span></label>
      <button class="bprimary" id="bkRestore" ${bk.busy || !bk.confirm || !bk.restoreSelected?.size ? "disabled" : ""}>
        ${bk.busy ? "Ripristino…" : "Ripristina le sezioni scelte"}</button></div>` : "";
    const results = bk.restoreResults?.length ? `
      <div class="bcard bwide"><h2>Esito ripristino</h2>
      ${bk.restoreResults.map(r => `<div class="brow"><span>${r.ok ? "✅" : "⚠️"}</span>
        <span><b>${this._esc(r.key)}</b><small>${this._esc(r.detail)}</small></span></div>`).join("")}</div>` : "";
    this.shadowRoot.innerHTML = `${this._backupStyle()}<main class="bwrap">
      ${this._sectionHead("Backup configurazioni", "Habix Home Suite · Solo amministratori")}
      ${bk.error ? `<div class="berr">⚠️ ${this._esc(bk.error)}</div>` : ""}
      ${bk.result ? `<div class="bok">${this._esc(bk.result)}</div>` : ""}
      <section class="bgrid">
      <div class="bcard"><h2>💾 Scarica un backup</h2>
        <p class="bdesc">Un file con le configurazioni Habix scelte qui sotto.
        Mai inclusi: ${(info?.excluded || []).map(x => this._esc(x)).join(", ")}.</p>
        ${sections}
        <label><b>Password (facoltativa)</b>
        <small class="bdesc" style="display:block">Se la imposti, il file viene cifrato
        nel browser (AES-GCM): senza password non si apre, e la password non
        arriva a Home Assistant.</small></label>
        <input class="btext" id="bkPassword" type="password" autocomplete="new-password"
          placeholder="Nessuna password = file leggibile" value="${this._esc(bk.password || "")}">
        <button class="bprimary" id="bkDownload" ${bk.busy || !info || !bk.selected?.size ? "disabled" : ""}>
          ${bk.busy ? "Preparo…" : "Scarica backup"}</button></div>
      <div class="bcard"><h2>♻️ Ripristina da un backup</h2>
        <p class="bdesc">Scegli un file di backup Habix: prima vedi l'anteprima
        con i conflitti, poi decidi tu cosa ripristinare, sezione per sezione.</p>
        <label class="bghost" style="display:inline-block">Scegli file…
          <input id="bkFile" type="file" accept="application/json,.json" hidden></label>
        ${bk.fileName ? `<p class="bdesc">File: ${this._esc(bk.fileName)}</p>` : ""}
        ${bk.pendingEncrypted ? `
          <label><b>Password del backup</b></label>
          <input class="btext" id="bkImportPassword" type="password"
            autocomplete="current-password" value="${this._esc(bk.importPassword || "")}">
          <button class="bprimary" id="bkUnlock" ${bk.busy ? "disabled" : ""}>
            ${bk.busy ? "Apro…" : "Apri e mostra anteprima"}</button>` : ""}
        <p class="bdesc">Key Vault non è mai nel backup: password e PIN restano
        solo nel loro vault cifrato. Le carte fedeltà vanno reinserite a mano.</p></div>
      ${preview}${results}
      </section></main>`;
    this._bindSectionHead();
    const q = s => this.shadowRoot.querySelector(s);
    this.shadowRoot.querySelectorAll("[data-bk-section]").forEach(i =>
      i.onchange = () => {
        i.checked ? bk.selected.add(i.dataset.bkSection)
                  : bk.selected.delete(i.dataset.bkSection);
        this._render();
      });
    if (q("#bkPassword")) q("#bkPassword").oninput = e => bk.password = e.target.value;
    if (q("#bkDownload")) q("#bkDownload").onclick = () => this._downloadBackup();
    if (q("#bkFile")) q("#bkFile").onchange = e =>
      e.target.files[0] && this._importBackupFile(e.target.files[0]);
    if (q("#bkImportPassword")) q("#bkImportPassword").oninput =
      e => bk.importPassword = e.target.value;
    if (q("#bkUnlock")) q("#bkUnlock").onclick = () => this._unlockBackup();
    this.shadowRoot.querySelectorAll("[data-bk-restore]").forEach(i =>
      i.onchange = () => {
        i.checked ? bk.restoreSelected.add(i.dataset.bkRestore)
                  : bk.restoreSelected.delete(i.dataset.bkRestore);
        this._render();
      });
    if (q("#bkConfirm")) q("#bkConfirm").onchange = e => {
      bk.confirm = e.target.checked; this._render();
    };
    if (q("#bkRestore")) q("#bkRestore").onclick = () => this._restoreBackup();
  }
  async _openUpdates() {
    this._view = "updates";
    this._up = this._up || { data: null, selected: new Set(), confirm: false,
      restartConfirm: false, error: "", busy: false, result: null,
      installResults: null, pendingMissing: null, busyMissing: null,
      checking: false };
    // Ogni apertura ricontrolla: il backend aggiorna la cache
    // Marketplace dei repository Habix (con throttle), altrimenti
    // una release appena pubblicata resta invisibile.
    this._up.checking = true; this._up.error = "";
    this._render();
    try { this._up.data = await this._ws("jarvis_setup/updates/get"); }
    catch (e) { this._up.error = String(e.message || e); }
    this._up.checking = false;
    this._render();
  }
  async _installUpdates() {
    const up = this._up;
    up.busy = true; up.error = ""; up.result = null; this._render();
    try {
      const res = await this._ws("jarvis_setup/updates/install", {
        entity_ids: [...up.selected], confirm: true });
      up.installResults = res.results;
      up.data = res.updates;
      up.selected = new Set();
      up.confirm = false;
      up.result = "Installazione terminata: controlla l'esito per voce. "
        + "Se serve un riavvio, è il pulsante separato qui sotto: mai automatico.";
    } catch (e) { up.error = String(e.message || e); }
    up.busy = false; this._render();
  }
  async _installMissing(domain) {
    const up = this._up;
    up.busy = true; up.busyMissing = domain; up.error = ""; up.result = null;
    this._render();
    try {
      const res = await this._ws("jarvis_setup/updates/install_missing", {
        domain, confirm: true });
      up.installResults = res.results;
      up.data = res.updates;
      up.pendingMissing = null;
      up.result = "Installazione terminata: controlla l'esito qui sotto. "
        + "Il riavvio è separato e mai automatico.";
    } catch (e) { up.error = String(e.message || e); }
    up.busy = false; up.busyMissing = null; this._render();
  }
  async _restartHa() {
    const up = this._up;
    up.busy = true; up.error = ""; this._render();
    try {
      await this._ws("jarvis_setup/updates/restart", { confirm: true });
      up.result = "🔄 Riavvio avviato: Home Assistant tornerà tra poco.";
      up.restartConfirm = false;
    } catch (e) { up.error = String(e.message || e); }
    up.busy = false; this._render();
  }
  _renderUpdates() {
    const up = this._up || {};
    const data = up.data;
    const rows = (data?.rows || []).filter(r =>
      r.kind === "habix" || r.kind === "app");
    const installable = rows.filter(r => r.installable);
    const version = v => {
      const text = String(v || "").trim();
      return text ? (text.startsWith("v") ? text : "v" + text) : "";
    };
    const row = r => {
      if (r.install_missing) {
        const confirming = up.pendingMissing === r.domain;
        return `<div class="brow urow"><span style="flex:1;min-width:0">
          <b>${this._esc(r.name)}</b><small>Non installata</small>
          ${confirming ? `<small>Confermi l'installazione dal Marketplace?
            Dopo serve un riavvio separato, mai automatico.</small>` : ""}
          </span>
          ${confirming ? `<button class="bghost" data-up-missing-cancel>Annulla</button>
            <button class="bghost" data-up-missing-confirm="${this._esc(r.domain)}"
              ${up.busy ? "disabled" : ""}>${up.busyMissing === r.domain ? "Installo…" : "Conferma installazione"}</button>`
            : `<button class="bghost" data-up-missing="${this._esc(r.domain)}"
              ${up.busy ? "disabled" : ""}>Installa</button>`}
          </div>`;
      }
      if (!r.update_available) {
        const installed = r.installed_version
          ? (r.kind === "app" ? this._esc(r.installed_version)
            : "Installata " + this._esc(version(r.installed_version)))
          : "Versione installata non nota";
        return `<div class="brow urow"><span style="flex:1;min-width:0">
          <b>${this._esc(r.name)}</b><small>${installed}</small></span></div>`;
      }
      return `
      <div class="brow urow">
        ${r.installable ? `<input type="checkbox" data-up-select="${this._esc(r.entity_id)}"
          ${up.selected?.has(r.entity_id) ? "checked" : ""}>` : ""}
        <span style="flex:1;min-width:0"><b>${this._esc(r.name)}
          <span class="bchip ok">⬆ aggiornamento</span>
          ${r.in_progress ? `<span class="bchip attenzione">in corso…</span>` : ""}</b>
        <small class="bver">Installata <b>${this._esc(version(r.installed_version) || "non nota")}</b>
          → disponibile <b>${this._esc(version(r.latest_version))}</b></small>
        <small><span class="bchip ${this._esc(r.compatibility.status)}">compatibilità ${this._esc(r.compatibility.status)}</span>
          ${this._esc(r.compatibility.note)}</small>
        ${r.note ? `<small>${this._esc(r.note)}</small>` : ""}
        ${r.skipped_version ? `<small>Versione ${this._esc(r.skipped_version)} saltata in precedenza.</small>` : ""}
        ${r.release_summary || r.release_url ? `<details><summary>Novità della release</summary>
          ${r.release_summary ? `<div class="bsummary">${this._esc(r.release_summary)}</div>` : ""}
          ${r.release_url ? `<p><a href="${this._esc(r.release_url)}" target="_blank" rel="noopener">Apri la release ↗</a></p>` : ""}
          </details>` : ""}
        </span></div>`;
    };
    const list = !data
      ? `<div class="bcard bwide">Controllo aggiornamenti in corso…</div>`
      : `<div class="bcard bwide"><h2>🧩 App della suite</h2>${rows.map(row).join("")}</div>`;
    const results = up.installResults?.length ? `
      <div class="bcard bwide"><h2>Esito installazione</h2>
      ${up.installResults.map(r => `<div class="brow"><span>${r.ok ? "✅" : "⚠️"}</span>
        <span><b>${this._esc(r.name || r.entity_id)}</b><small>${this._esc(r.detail)}</small></span></div>`).join("")}</div>` : "";
    const installCard = installable.length ? `
      <div class="bcard bwide"><h2>Installa gli aggiornamenti scelti</h2>
        <p class="bdesc">${up.selected?.size || 0} voci scelte.
        <button class="bghost" id="upSelectAll">Seleziona tutti</button>
        <button class="bghost" id="upRefresh" ${up.checking ? "disabled" : ""}>${up.checking ? "Controllo…" : "↻ Controlla aggiornamenti"}</button></p>
        <label class="brow"><input type="checkbox" id="upConfirm" ${up.confirm ? "checked" : ""}>
          <span><b>Confermo: installa ora gli aggiornamenti scelti</b>
          <small>Il riavvio, se serve, lo decidi dopo col pulsante separato.</small></span></label>
        <button class="bprimary" id="upInstall"
          ${up.busy || !up.confirm || !up.selected?.size ? "disabled" : ""}>
          ${up.busy ? "Installo…" : "Installa gli aggiornamenti scelti"}</button></div>` : "";
    const restartCard = installable.length || up.installResults?.length ? `
      <div class="bcard bwide"><h2>🔄 Riavvio Home Assistant</h2>
        <p class="bdesc">Separato dall'installazione: riavvia solo quando lo confermi qui.</p>
        <label class="brow"><input type="checkbox" id="upRestartConfirm" ${up.restartConfirm ? "checked" : ""}>
          <span><b>Confermo il riavvio ora</b></span></label>
        <button class="bghost" id="upRestart" ${up.busy || !up.restartConfirm ? "disabled" : ""}>
          Riavvia Home Assistant ora</button></div>` : "";
    this.shadowRoot.innerHTML = `${this._backupStyle()}<style>
      .urow{padding:9px 0}.urow b{font-size:16px}.urow small{margin-top:1px}
      @media(max-width:700px){.bcard{padding:14px}.urow{padding:8px 0}}
      </style><main class="bwrap">
      ${this._sectionHead("Centro aggiornamenti", "Solo app della suite Habix · Mai automatici")}
      ${up.error ? `<div class="berr">⚠️ ${this._esc(up.error)}</div>` : ""}
      ${up.result ? `<div class="bok">${this._esc(up.result)}</div>` : ""}
      <p class="bdesc" style="margin-top:12px">${!data ? "Lettura in corso…"
        : data.counts.available || data.counts.missing
          ? [data.counts.available ? data.counts.available + " aggiornamenti disponibili" : "",
             data.counts.missing ? data.counts.missing + " app non installate" : ""]
              .filter(Boolean).join(" · ") + ". Scegli tu cosa installare."
          : up.checking ? "Controllo aggiornamenti in corso…" : "Tutto aggiornato."}
        ${installable.length ? "" : `<button class="bghost" id="upRefresh" style="padding:7px 12px;margin-left:8px" ${up.checking ? "disabled" : ""}>${up.checking ? "Controllo…" : "↻ Controlla aggiornamenti"}</button>`}</p>
      <section class="bgrid">${list}${results}${installCard}${restartCard}
      </section></main>`;
    this._bindSectionHead();
    const q = s => this.shadowRoot.querySelector(s);
    this.shadowRoot.querySelectorAll("[data-up-select]").forEach(i =>
      i.onchange = () => {
        i.checked ? up.selected.add(i.dataset.upSelect)
                  : up.selected.delete(i.dataset.upSelect);
        this._render();
      });
    this.shadowRoot.querySelectorAll("[data-up-missing]").forEach(btn =>
      btn.onclick = () => { up.pendingMissing = btn.dataset.upMissing; this._render(); });
    this.shadowRoot.querySelectorAll("[data-up-missing-cancel]").forEach(btn =>
      btn.onclick = () => { up.pendingMissing = null; this._render(); });
    this.shadowRoot.querySelectorAll("[data-up-missing-confirm]").forEach(btn =>
      btn.onclick = () => this._installMissing(btn.dataset.upMissingConfirm));
    if (q("#upSelectAll")) q("#upSelectAll").onclick = () => {
      up.selected = new Set(installable.map(r => r.entity_id));
      this._render();
    };
    this.shadowRoot.querySelectorAll("#upRefresh").forEach(btn =>
      btn.onclick = async () => {
        up.checking = true; up.error = ""; this._render();
        try {
          up.data = await this._ws("jarvis_setup/updates/get",
            { force_refresh: true });
        } catch (e) { up.error = String(e.message || e); }
        up.checking = false;
        this._render();
      });
    if (q("#upConfirm")) q("#upConfirm").onchange = e => {
      up.confirm = e.target.checked; this._render();
    };
    if (q("#upInstall")) q("#upInstall").onclick = () => this._installUpdates();
    if (q("#upRestartConfirm")) q("#upRestartConfirm").onchange = e => {
      up.restartConfirm = e.target.checked; this._render();
    };
    if (q("#upRestart")) q("#upRestart").onclick = () => this._restartHa();
  }
  _renderHabix() {
    const habix = this._data?.habix;
    const counts = habix?.counts || { installed: 0, needs_configuration: 0, ok: 0, updates: 0 };
    const qq = this._query.trim().toLowerCase();
    const match = (item) => {
      if (this._cat !== "tutte" && item.category !== this._cat) return false;
      if (this._filter === "da-configurare" && item.status !== "needs_configuration") return false;
      if (this._filter === "a-posto" && !["configured", "installed"].includes(item.status)) return false;
      if (this._filter === "aggiornamenti" && !item.update_available) return false;
      if (qq && !`${item.name} ${item.subtitle} ${item.description}`.toLowerCase().includes(qq)) return false;
      return true;
    };
    const cats = habix?.categories || [];
    const sideCats = [{ key: "tutte", name: "Tutte", icon: "🏠", count: counts.installed },
      ...cats.map(c => ({ key: c.key, name: c.name, icon: c.icon, count: c.count }))];
    const card = (item) => `
      <article class="hcard">
        <div class="hhead"><div class="hico">${this._logo(item.domain) || item.icon}</div>
          <div><strong>${this._esc(item.name)}</strong>
          <span class="ver">${item.version ? "v" + this._esc(item.version) + " · " : ""}${this._esc(item.subtitle)}${item.entry_count > 1 ? " · " + item.entry_count + " configurazioni" : ""}</span></div></div>
        <p>${this._esc(item.detail || item.description)}</p>
        <div class="hrow"><span class="hchip ${item.status}">${this._esc(item.status_label)}</span>
          ${item.update_available ? `<span class="hchip update">⬆ v${this._esc(item.latest_version)}</span>` : ""}
          ${item.config_page ? `<button class="hapri" data-config-page="${this._esc(item.config_page)}">Apri</button>`
            : item.action ? `<button class="hapri ${item.action === "Configura" ? "primario" : ""}" data-open="${this._esc(item.action === "Configura" ? item.configure_path : item.open_path)}">${item.action}</button>` : ""}
        </div>
      </article>`;
    let sections = "";
    if (this._error) sections += `<div class="err">⚠️ ${this._esc(this._error)}</div>`;
    if (!this._data) sections += `<div class="hcard">Rilevamento integrazioni in corso…</div>`;
    else {
      // Telefono: da configurare in testa quando si guarda tutto.
      const needs = (habix.items || []).filter(i => i.status === "needs_configuration" && match(i));
      if (this._cat === "tutte" && this._filter === "tutte" && needs.length)
        sections += `<section class="cat needs"><div class="catHead">⚠ Da configurare <span>${needs.length}</span></div><div class="hgrid">${needs.map(card).join("")}</div></section>`;
      for (const cat of cats) {
        const items = cat.items.filter(match);
        if (!items.length) continue;
        sections += `<section class="cat"><div class="catHead">${cat.icon} ${this._esc(cat.name)} <span>${items.length} ${items.length === 1 ? "integrazione" : "integrazioni"}</span></div><div class="hgrid">${items.map(card).join("")}</div></section>`;
      }
      if (!sections) sections = `<div class="hcard">Nessuna integrazione corrisponde alla ricerca.</div>`;
      const missing = habix.missing || [];
      sections += `<div class="mancanti">${missing.length
        ? `<b>Non installate:</b> ${missing.map(i => this._esc(i.name)).join(", ")}. Quando ne installi una, compare qui da sola.`
        : `<b>Non installate:</b> nessuna altra integrazione Habix rilevata. Quando ne installi una nuova, compare qui da sola.`}</div>`;
    }
    const heroTitle = !this._data ? "Configurazione della casa"
      : counts.needs_configuration ? "La tua casa è quasi a posto" : "La tua casa è a posto";
    const heroText = !this._data ? "Rilevo le integrazioni installate…"
      : `${counts.installed} integrazioni rilevate.${counts.needs_configuration ? ` ${counts.needs_configuration} ${counts.needs_configuration === 1 ? "ha" : "hanno"} ancora qualcosa da configurare.` : " Nessuna richiede configurazione."}`;
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;font-family:system-ui,sans-serif;background:#101112;color:#F5F5F5;min-height:100%}
      *{box-sizing:border-box}input:focus,select:focus,textarea:focus{outline:none;border-color:#4A7D8F}
      .topbar{display:flex;align-items:center;gap:10px;padding:12px 18px;border-bottom:1px solid rgba(255,255,255,.09);flex-wrap:wrap}.toptitle{min-width:0;flex:1}
      .menu-fallback{width:44px;height:44px;padding:0;display:none;place-items:center;border:0;background:transparent;color:inherit;font-size:24px;cursor:pointer}
      .topbar.narrow .menu-fallback{display:grid}
      .logo{width:42px;height:42px;border-radius:13px;background:#f4f6f8;display:flex;align-items:center;justify-content:center;flex:none}.logo svg{width:34px;height:34px;display:block}
      .topbar strong{font-size:19px;display:block;line-height:1.15}.topbar small{opacity:.65}
      .spacer{flex:1}.admin{opacity:.65;font-size:13px;border:1px solid rgba(255,255,255,.09);border-radius:999px;padding:6px 12px}
      .setupBtn{border:1px solid rgba(255,255,255,.09);background:transparent;color:inherit;border-radius:999px;padding:9px 16px;font-weight:700;cursor:pointer}
      .layout{display:grid;grid-template-columns:230px 1fr;max-width:1280px;margin:0 auto}
      .side{border-right:1px solid rgba(255,255,255,.09);padding:18px 14px}
      .side button{display:flex;gap:10px;align-items:center;width:100%;text-align:left;background:transparent;border:0;color:inherit;padding:11px 12px;border-radius:12px;font-size:15px;margin-bottom:4px;cursor:pointer}
      .side button.attiva{background:#232527;color:#F5F5F5;font-weight:700}
      .side .n{margin-left:auto;background:#232527;border-radius:999px;padding:1px 8px;font-size:12px}
      .main{padding:22px;min-width:0}
      .hero{display:flex;gap:16px;align-items:center;flex-wrap:wrap;background:linear-gradient(120deg,#1F4E5F,#2F4F74 55%,#4B3F6E);color:#fff;border:1px solid rgba(255,255,255,.09);border-radius:20px;padding:18px 20px}
      .hero h2{margin:0;font-size:21px}.hero p{margin:5px 0 0;opacity:.8;font-size:14px;line-height:1.5}
      .stat{margin-left:auto;display:flex;gap:10px}.stat div{background:rgba(16,17,18,.35);border:1px solid rgba(255,255,255,.09);border-radius:14px;padding:10px 16px;text-align:center}
      .stat b{font-size:21px;display:block}.stat span{font-size:12px;opacity:.65}
      .search{width:100%;margin:18px 0 6px;background:#141516;border:1px solid rgba(255,255,255,.09);border-radius:12px;padding:13px 16px;color:inherit;font-size:15px}
      .chips{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0 4px}
      .chips button{border:1px solid rgba(255,255,255,.09);background:transparent;color:inherit;border-radius:999px;padding:6px 13px;font-size:13px;cursor:pointer}
      .chips button.sel{background:#F5F5F5;border-color:#F5F5F5;color:#111;font-weight:700}
      .cat{margin-top:24px}.catHead{display:flex;align-items:center;gap:9px;font-size:17px;font-weight:700;margin-bottom:12px}
      .catHead span{margin-left:auto;opacity:.6;font-size:13px;font-weight:400}
      .hgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px}
      .hcard{background:#1B1C1E;border:1px solid rgba(255,255,255,.09);border-radius:18px;padding:16px;display:flex;flex-direction:column;gap:8px}
      .hhead{display:flex;align-items:center;gap:11px}.hico{width:44px;height:44px;border-radius:13px;background:#f4f6f8;display:flex;align-items:center;justify-content:center;font-size:22px;flex:none}.hico svg{width:36px;height:36px;display:block}
      .hcard strong{font-size:16px;display:block}.ver{opacity:.6;font-size:12px}
      .hcard p{margin:0;opacity:.82;font-size:13.5px;line-height:1.45;flex:1}
      .hrow{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
      .hchip{border:1px solid;border-radius:999px;padding:3px 10px;font-size:12px;font-weight:700;white-space:nowrap}
      .hchip.configured{color:#34D399}.hchip.needs_configuration{color:#FBBF24}.hchip.installed{color:#7D838A}.hchip.update{color:#6FA8BB}
      .hapri{margin-left:auto;background:#232527;color:#F5F5F5;border:1px solid rgba(255,255,255,.09);border-radius:14px;padding:9px 18px;font-size:14px;font-weight:700;cursor:pointer}
      .hapri.primario{background:#F5F5F5;color:#111;border-color:#F5F5F5}
      .mancanti{margin-top:26px;border:1px dashed rgba(255,255,255,.09);border-radius:16px;padding:16px 18px;opacity:.85;font-size:14px;line-height:1.6}
      .err{border-radius:18px;padding:14px;margin:12px 0;background:rgba(248,113,113,.14);color:#F87171}
      .bottomnav{display:none}
      @media(max-width:870px){
        .layout{grid-template-columns:1fr}.side{display:none}.main{padding:16px 16px 86px}
        .hgrid{grid-template-columns:1fr}.stat{margin-left:0;width:100%}.stat div{flex:1}
        .admin{display:none}.hero h2{font-size:19px}.setupBtn{padding:7px 10px;font-size:13px}.topbar{padding:10px 12px;gap:8px}.topbar .spacer{display:none}.logo{width:42px;height:42px}.topbar strong{font-size:18px}.topbar small{font-size:12.5px}
        .cat.needs{display:block}
        .bottomnav{display:flex;justify-content:space-around;position:fixed;left:0;right:0;bottom:0;border-top:1px solid rgba(255,255,255,.09);background:#1B1C1E;padding:8px 2px calc(8px + env(safe-area-inset-bottom));z-index:5}
        .bottomnav button{background:transparent;border:0;color:inherit;opacity:.7;font-size:11px;cursor:pointer;padding:2px 6px}
        .bottomnav button b{display:block;font-size:19px}
        .bottomnav button.attiva{opacity:1;color:#F5F5F5;font-weight:700}
      }
      @media(min-width:871px){.cat.needs{display:none}}
    </style>
    <div class="topbar ${this._isNarrow() ? "narrow" : ""}">
      ${this._menuButton()}
      <div class="logo">${this._logo("habix")}</div>
      <div class="toptitle"><strong>Habix Home Suite</strong><small>Configurazione della casa</small></div>
      <div class="spacer"></div>
      <button class="setupBtn" id="toBackup">💾 Backup</button>
      <button class="setupBtn" id="toUpdates">⬆ Aggiornamenti</button>
      ${GUIDED_SETUP_VISIBLE ? `<button class="setupBtn" id="toSetup">Setup guidato</button>` : ""}
      <span class="admin">Solo amministratori</span>
    </div>
    <div class="layout">
      <nav class="side">${sideCats.map(c => `<button data-cat="${c.key}" class="${this._cat === c.key ? "attiva" : ""}">${c.icon} ${this._esc(c.name)} <span class="n">${c.count}</span></button>`).join("")}
        <button id="sideBackup">💾 Backup configurazioni</button>
        <button id="sideUpdates">⬆ Centro aggiornamenti</button></nav>
      <div class="main">
        <div class="hero"><div><h2>${heroTitle}</h2><p>${heroText}</p></div>
          <div class="stat"><div><b>${counts.installed}</b><span>installate</span></div>
          <div><b style="color:#FBBF24">${counts.needs_configuration}</b><span>da configurare</span></div>
          <div><b style="color:#34D399">${counts.ok}</b><span>a posto</span></div></div></div>
        <input class="search" id="search" type="search" placeholder="🔍 Cerca un'integrazione…" value="${this._esc(this._query)}">
        <div class="chips">${[["tutte", "Tutte"], ["da-configurare", "Da configurare"], ["a-posto", "A posto"], ["aggiornamenti", "Aggiornamenti"]].map(([k, label]) => `<button data-filter="${k}" class="${this._filter === k ? "sel" : ""}">${label}</button>`).join("")}</div>
        ${sections}
      </div>
    </div>
    <nav class="bottomnav">${[["tutte", "🏠", "Tutte"], ["da-fare", "⚠", "Da fare"], ["casa", "🛒", "Casa"], ["energia", "⚡", "Energia"], ["sistema", "🩺", "Sistema"]].map(([k, icon, label]) => `<button data-bottom="${k}" class="${(k === "da-fare" ? this._filter === "da-configurare" : this._cat === k && this._filter === "tutte") ? "attiva" : ""}"><b>${icon}</b>${label}</button>`).join("")}</nav>`;
    const q = s => this.shadowRoot.querySelector(s);
    this._syncMenu();
    if (q("#menuBtn")) q("#menuBtn").onclick = () => this.dispatchEvent(
      new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
    if (q("#toSetup")) q("#toSetup").onclick = () => { this._view = "setup"; this._render(); };
    if (q("#toBackup")) q("#toBackup").onclick = () => this._openBackup();
    if (q("#toUpdates")) q("#toUpdates").onclick = () => this._openUpdates();
    if (q("#sideBackup")) q("#sideBackup").onclick = () => this._openBackup();
    if (q("#sideUpdates")) q("#sideUpdates").onclick = () => this._openUpdates();
    this.shadowRoot.querySelectorAll("[data-cat]").forEach(b => b.onclick = () => {
      this._cat = b.dataset.cat; this._filter = "tutte"; this._render();
    });
    this.shadowRoot.querySelectorAll("[data-filter]").forEach(b => b.onclick = () => {
      this._filter = b.dataset.filter; this._render();
    });
    this.shadowRoot.querySelectorAll("[data-bottom]").forEach(b => b.onclick = () => {
      const k = b.dataset.bottom;
      if (k === "da-fare") { this._cat = "tutte"; this._filter = "da-configurare"; }
      else { this._cat = k; this._filter = "tutte"; }
      this._render();
    });
    this.shadowRoot.querySelectorAll("[data-open]").forEach(b => b.onclick = () =>
      this._navigate(b.dataset.open));
    this.shadowRoot.querySelectorAll("[data-config-page]").forEach(b => b.onclick = () => {
      const page = b.dataset.configPage;
      if (page === "waste") this._openWaste();
      else if (page === "home_doctor") this._openDoctor();
      else if (page === "indici") this._openIndici();
      else if (page === "reminder") this._openReminder();
      else if (page === "jarvis_cards") { this._view = "jarvis_cards"; this._render(); }
      else this._openSuite(page);
    });
    const search = q("#search");
    if (search) search.oninput = () => {
      this._query = search.value;
      const pos = search.selectionStart;
      this._render();
      const again = this.shadowRoot.querySelector("#search");
      if (again) { again.focus(); again.setSelectionRange(pos, pos); }
    };
  }
  _render() {
    if (!GUIDED_SETUP_VISIBLE && this._view === "setup") this._view = "habix";
    if (this._view === "habix") return this._renderHabix();
    if (this._view === "waste") return this._renderWaste();
    if (this._view === "doctor") return this._renderDoctor();
    if (this._view === "indici") return this._renderIndici();
    if (this._view === "reminder") return this._renderReminder();
    if (this._view === "suite") return this._renderSuite();
    if (this._view === "jarvis_cards") return this._renderJarvisCards();
    if (this._view === "backup") return this._renderBackup();
    if (this._view === "updates") return this._renderUpdates();
    const d = this._data?.detection || {};
    const steps = ["Rilevamento", "Moduli", "Casa e persone", "Piano", "Applica", "Verifica"];
    const chip = s => `<span class="chip ${s}">${{ ok: "✓ ok", done: "✓ già presente", ready: "pronto", install: "installa", configure: "configura", manual: "manuale", todo: "da fare" }[s] || s}</span>`;
    let body = "";
    if (this._error) body += `<div class="err">⚠️ ${this._esc(this._error)}</div>`;
    if (!this._data) body += `<div class="card">Rilevamento in corso…</div>`;
    else if (this._step === 0) {
      body += `<div class="grid">
        <div class="card"><h3>🏠 Home Assistant</h3><p>${this._esc(d.location_name || "Casa")} · versione ${this._esc(d.ha_version)}</p></div>
        <div class="card"><h3>👥 Utenti e persone</h3><p>${(d.users || []).map(u => this._esc(u.name) + (u.is_admin ? " (admin)" : "")).join(", ") || "—"}</p><p class="muted">${(d.persons || []).length} persone rilevate</p></div>
        <div class="card"><h3>💾 Backup</h3><p>${d.backup?.last_success ? "Ultimo riuscito: " + this._esc(d.backup.last_success) : "⚠️ Nessun backup riuscito rilevato"}</p></div>
        <div class="card"><h3>🧩 Integrazioni Habix</h3><p>${(d.configured_domains || []).filter(x => /smart_basket|reminder_hub|home_doctor|fracarro|caleffi|serit|giardino|indici|appliance|jarvis_cards/.test(x)).map(x => ({smart_basket:"Smart Basket",reminder_hub:"Reminder Hub",home_doctor:"Home Doctor",fracarro_defender:"Fracarro Defender",caleffi_code:"Caleffi CODE",serit_rifiuti:"Waste Collection Calendar",giardino:"Water & Garden Control",indici_energia:"Indici Energia",appliance_monitor:"Appliance Monitor",jarvis_cards:"Habix Cards"}[x] || x)).join(", ") || "nessuna ancora"}</p></div>
      </div>`;
    } else if (this._step === 1) {
      body += `<div class="grid">` + Object.entries(this._data.modules).map(([key, m]) => `
        <button class="mod ${this._modules.has(key) ? "on" : ""}" data-mod="${key}">
          <span class="modIcon">${key === "base" ? "🏠" : key === "sicurezza" ? "🛡️" : key === "riscaldamento" ? "🌡️" : key === "energia" ? "⚡" : key === "rifiuti" ? "♻️" : key === "elettrodomestici" ? "🧺" : key === "spesa" ? "🛒" : key === "promemoria" ? "⏰" : key === "giardino" ? "🌱" : "💧"}</span>
          <b>${this._esc(m.name)}</b><small>${this._esc(m.description)}</small>
          <span class="check">${this._modules.has(key) ? "✓ scelto" : "tocca per scegliere"}</span>
        </button>`).join("") + `</div>`;
    } else if (this._step === 2) {
      const notify = (d.notify_services || []).filter(s => s.startsWith("notify.mobile_app") || s.startsWith("notify.telefono"));
      if (this._modules.has("promemoria") || this._modules.has("sicurezza") || this._modules.has("rifiuti"))
      body += `<div class="card"><h3>🔔 Telefoni di casa</h3>
        <p class="muted">Telefoni rilevati: i destinatari veri si scelgono poi nelle pagine Habix di ogni integrazione.</p>
        ${notify.map(s => `<label class="row"><input type="checkbox" data-notify="${s}" ${this._answers.notify_recipients.includes(s) ? "checked" : ""}> ${this._esc(s)}</label>`).join("") || "<p>Nessun telefono rilevato.</p>"}
        <label class="row">Nome gruppo <input id="groupName" value="${this._esc(this._answers.notify_group_name)}"></label></div>
        ${this._modules.has("spesa") ? `<div class="card"><h3>🛒 Lista spesa</h3>
        <label class="row">Entità todo <select id="todoEntity"><option value="">— scegli —</option>
        ${(d.todo_entities || []).map(t => `<option ${this._answers.todo_entity === t ? "selected" : ""}>${t}</option>`).join("")}</select></label>
        <p class="muted">Credenziali, codici allarme e account si inseriscono solo nelle integrazioni, mai nel wizard.</p></div>` : `<div class="card"><p class="muted">Credenziali, codici allarme e account si inseriscono solo nelle integrazioni, mai nel wizard. Le impostazioni di ogni integrazione si fanno poi dalle sue pagine Habix.</p></div>`}`;
    } else if (this._step === 3 || this._step === 4) {
      body += `<div class="card"><h3>📋 Piano</h3>` + (this._plan?.steps || []).map(s =>
        `<div class="planRow"><div><b>${this._esc(s.title)}</b><small>${this._esc(s.detail)}</small></div>${chip(s.status)}</div>`).join("") + `</div>`;
      const guard = this._plan?.guard;
      if (guard?.blocked) body += `<div class="card warn"><h3>⛔ Casa già configurata</h3>
        ${guard.reasons.map(r => `<p>${this._esc(r)}</p>`).join("")}
        <p>Il rilevamento e il piano restano consultabili; l'applicazione è bloccata per non creare doppioni.</p>
        <label class="row"><input type="checkbox" id="forceApply" ${this._force ? "checked" : ""}> Forza comunque: so che potrebbero crearsi doppioni</label></div>`;
      if (this._step === 4) body += `<div class="card warn"><h3>⚠️ Prima di applicare</h3>
        <p>Viene salvato uno snapshot di rollback. Le plance esistenti non vengono sovrascritte.
        Installazioni e riavvii restano da confermare nel Marketplace quando richiesto.</p></div>`;
    } else if (this._step === 5) {
      const health = this._result?.health || this._health;
      body += `<div class="card"><h3>✅ Verifica finale ${health ? "· " + health.score + "/100" : ""}</h3>` +
        (health?.checks || []).map(c => `<div class="planRow"><div><b>${this._esc(c.name)}</b><small>${this._esc(c.detail)}</small></div>${chip(c.status)}</div>`).join("") + `</div>`;
      if (this._result?.results) body += `<div class="card"><h3>Esito applicazione</h3>` +
        this._result.results.map(r => `<div class="planRow"><div><b>${this._esc(r.title)}</b><small>${this._esc(r.outcome)}</small></div></div>`).join("") + `</div>`;
    }
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;font-family:system-ui,sans-serif;background:#101112;color:#F5F5F5;min-height:100%}
      .wrap{max-width:1080px;margin:0 auto;padding:18px}
      .topbar{display:flex;align-items:center;gap:10px;margin-bottom:14px;flex-wrap:nowrap}.topbar .logo{width:46px;height:46px;border-radius:14px;background:#f4f6f8;display:flex;align-items:center;justify-content:center;flex:none}.topbar .logo svg{width:38px;height:38px;display:block}.toptitle{min-width:0;flex:1}
      .menu-fallback{width:44px;height:44px;padding:0;display:none;place-items:center;border:0;background:transparent;color:inherit;font-size:24px;cursor:pointer}
      .topbar.visibile .menu-fallback{display:grid}
      h1{font-size:25px;margin:0;line-height:1.15} .sub{opacity:.75;margin-top:3px}
      .steps{display:flex;gap:6px;flex-wrap:wrap;margin:14px 0}
      .step{padding:8px 12px;border-radius:999px;background:#232527;font-size:13px}
      .step.on{background:#F5F5F5;color:#111;font-weight:700}
      .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
      .card,.mod{background:#1B1C1E;border-radius:18px;padding:18px;border:1px solid rgba(255,255,255,.09)}
      .mod{text-align:left;color:inherit;cursor:pointer;display:flex;flex-direction:column;gap:8px}
      .mod.on{outline:3px solid #F5F5F5} .modIcon{font-size:34px} .check{color:#34D399;font-weight:700}
      .muted{opacity:.7} .row{display:flex;gap:10px;align-items:center;padding:8px 0;flex-wrap:wrap}
      input,select{padding:10px;border-radius:12px;border:1px solid rgba(255,255,255,.09);background:transparent;color:inherit}
      .planRow{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1px solid rgba(255,255,255,.09)}
      .planRow small{display:block;opacity:.72;margin-top:2px}
      .chip{height:fit-content;padding:4px 10px;border-radius:999px;background:#232527;white-space:nowrap;font-size:12px}
      .chip.ok,.chip.done{background:rgba(52,211,153,.14);color:#34D399}.chip.manual,.chip.todo{background:rgba(251,191,36,.14);color:#FBBF24}
      .chip.install,.chip.configure{background:rgba(251,191,36,.14);color:#FBBF24}
      .err,.warn{border-radius:18px;padding:14px;margin:12px 0;background:rgba(248,113,113,.14);color:#F87171}
      .warn{background:rgba(251,191,36,.14);color:#FBBF24}
      .bar{display:flex;gap:10px;flex-wrap:wrap;margin-top:18px}
      button.act{padding:13px 20px;border-radius:14px;border:0;background:linear-gradient(120deg,#1F4E5F,#2F4F74 55%,#4B3F6E);color:#fff;font-weight:800;cursor:pointer}
      button.ghost{background:#232527;color:#F5F5F5;border:1px solid rgba(255,255,255,.09)}
      button.act:disabled{opacity:.45;cursor:not-allowed}
      @media(max-width:640px){.wrap{padding:12px}h1{font-size:23px}.grid{grid-template-columns:1fr 1fr}.mod{padding:13px}}
    </style><div class="wrap">
      <nav class="topbar" aria-label="Navigazione pannello">
        ${this._menuButton()}
        <div class="logo">${this._logo("habix")}</div>
        <div class="toptitle"><h1>🪄 Setup guidato</h1><div class="sub">Installa e configura le integrazioni Habix passo passo. Niente viene applicato senza il tuo ok. Il setup non crea plance.</div></div>
      </nav>
      <div class="steps">${steps.map((s, i) => `<span class="step ${i === this._step ? "on" : ""}">${i + 1}. ${s}</span>`).join("")}</div>
      ${body}
      <div class="bar">
        <button class="act ghost" id="toHabix">← Habix Home Suite</button>
        ${this._step > 0 && this._step < 5 ? `<button class="act ghost" id="back">Indietro</button>` : ""}
        ${this._step < 2 ? `<button class="act" id="next">Avanti</button>` : ""}
        ${this._step === 2 ? `<button class="act" id="plan">Vedi piano</button>` : ""}
        ${this._step === 3 ? `<button class="act" id="toApply">Applica…</button>` : ""}
        ${this._step === 4 ? `<button class="act" id="apply" ${this._busy || (this._plan?.guard?.blocked && !this._force) ? "disabled" : ""}>${this._busy ? "Applico…" : "Conferma e applica"}</button>` : ""}
        <button class="act ghost" id="export">Esporta configurazione</button>
        <label class="act ghost" style="display:inline-block">Importa<input id="import" type="file" accept="application/json" hidden></label>
        ${this._data?.has_snapshot ? `<button class="act ghost" id="rollback">Rollback</button>` : ""}
      </div></div>`;
    const q = s => this.shadowRoot.querySelector(s);
    this._syncMenu();
    if (q("#menuBtn")) q("#menuBtn").onclick = () => this.dispatchEvent(
      new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
    this.shadowRoot.querySelectorAll("[data-mod]").forEach(b => b.onclick = () => {
      const k = b.dataset.mod;
      this._modules.has(k) ? this._modules.delete(k) : this._modules.add(k);
      this._render();
    });
    this.shadowRoot.querySelectorAll("[data-notify]").forEach(c => c.onchange = () => {
      const s = c.dataset.notify;
      this._answers.notify_recipients = c.checked
        ? [...new Set([...this._answers.notify_recipients, s])]
        : this._answers.notify_recipients.filter(x => x !== s);
    });
    if (q("#groupName")) q("#groupName").onchange = e => this._answers.notify_group_name = e.target.value.trim() || "famiglia";
    if (q("#todoEntity")) q("#todoEntity").onchange = e => this._answers.todo_entity = e.target.value;
    if (q("#next")) q("#next").onclick = () => { this._step++; this._render(); };
    if (q("#toHabix")) q("#toHabix").onclick = () => { this._view = "habix"; this._render(); };
    if (q("#back")) q("#back").onclick = () => { this._step--; this._render(); };
    if (q("#plan")) q("#plan").onclick = () => this._makePlan();
    if (q("#toApply")) q("#toApply").onclick = () => { this._step = 4; this._render(); };
    if (q("#forceApply")) q("#forceApply").onchange = e => { this._force = e.target.checked; this._render(); };
    if (q("#apply")) q("#apply").onclick = () => this._apply();
    if (q("#export")) q("#export").onclick = () => this._export();
    if (q("#import")) q("#import").onchange = e => e.target.files[0] && this._import(e.target.files[0]);
    if (q("#rollback")) q("#rollback").onclick = () => this._rollback();
  }
}
// Mai schermata nera: un errore di rendering diventa messaggio visibile.
const _suiteRender = HabixHomeSuitePanel.prototype._render;
HabixHomeSuitePanel.prototype._render = function () {
  try { _suiteRender.call(this); this._syncMenu(); }
  catch (e) {
    this.shadowRoot.innerHTML = `<div style="font-family:system-ui,sans-serif;background:#101112;color:#F5F5F5;min-height:100%;padding:24px"><h2>Habix Home Suite</h2><p style="color:#F87171">⚠️ Errore caricamento pannello: ${String(e?.message || e).replace(/[<>&"]/g, "")}</p><p>Chiudi e riapri il pannello; se resta, segnala questo messaggio.</p></div>`;
  }
};
const PANEL_TAG = "habix-home-suite-panel-0-6-1";
// Alias versioni recenti: se Companion ha in sessione la registrazione
// pannello precedente ma scarica questo JS, il vecchio tag deve comunque
// istanziare il pannello nuovo (altrimenti elemento ignoto = nero).
for (const tag of [PANEL_TAG, "habix-home-suite-panel-0-6-0",
    "habix-home-suite-panel-0-5-5",
    "habix-home-suite-panel-0-5-4",
    "habix-home-suite-panel-0-5-3",
    "habix-home-suite-panel-0-5-2",
    "habix-home-suite-panel-0-5-1",
    "habix-home-suite-panel-0-5-0",
    "habix-home-suite-panel-0-4-6", "habix-home-suite-panel-0-4-5",
    "habix-home-suite-panel-0-4-4", "habix-home-suite-panel-0-4-3"]) {
  if (!customElements.get(tag))
    customElements.define(tag, class extends HabixHomeSuitePanel {});
}
