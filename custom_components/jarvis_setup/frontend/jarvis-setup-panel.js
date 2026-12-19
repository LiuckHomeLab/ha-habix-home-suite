// Jarvis Setup v0.1.0 — pannello wizard guidato (solo amministratori).
class JarvisSetupPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._step = 0;
    this._modules = new Set(["base"]);
    this._answers = { notify_recipients: [], notify_group_name: "famiglia", todo_entity: "" };
    this._data = null;
    this._plan = null;
    this._result = null;
  }
  set hass(hass) {
    this._hass = hass;
    if (!this._loaded) { this._loaded = true; this._load(); }
  }
  async _ws(type, extra = {}) {
    return this._hass.callWS({ type, ...extra });
  }
  async _load() {
    try {
      this._data = await this._ws("jarvis_setup/state");
      if (this._data.saved.modules.length) this._modules = new Set(this._data.saved.modules);
      Object.assign(this._answers, this._data.saved.answers || {});
    } catch (e) { this._error = String(e.message || e); }
    this._render();
  }
  _esc(s) { return String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
  async _makePlan() {
    const res = await this._ws("jarvis_setup/plan", { modules: [...this._modules], answers: this._answers });
    this._plan = res.plan; this._health = res.health; this._step = 3; this._render();
  }
  async _apply() {
    this._busy = true; this._render();
    try {
      this._result = await this._ws("jarvis_setup/apply",
        { modules: [...this._modules], answers: this._answers, confirm: true });
      this._step = 5;
    } catch (e) { this._error = String(e.message || e); }
    this._busy = false; this._render();
  }
  async _export() {
    const data = await this._ws("jarvis_setup/export", { modules: [...this._modules], answers: this._answers });
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "jarvis-setup.json"; a.click();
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
  _render() {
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
        <div class="card"><h3>🧩 Integrazioni Jarvis</h3><p>${(d.configured_domains || []).filter(x => /jarvis|home_doctor|fracarro|caleffi|serit|giardino|indici|appliance|water/.test(x)).join(", ") || "nessuna ancora"}</p></div>
      </div>`;
    } else if (this._step === 1) {
      body += `<div class="grid">` + Object.entries(this._data.modules).map(([key, m]) => `
        <button class="mod ${this._modules.has(key) ? "on" : ""}" data-mod="${key}">
          <span class="modIcon">${key === "base" ? "🏠" : key === "sicurezza" ? "🛡️" : key === "riscaldamento" ? "🌡️" : key === "energia" ? "⚡" : key === "rifiuti" ? "♻️" : key === "elettrodomestici" ? "🧺" : key === "spesa" ? "🛒" : key === "giardino" ? "🌱" : "💧"}</span>
          <b>${this._esc(m.name)}</b><small>${this._esc(m.description)}</small>
          <span class="check">${this._modules.has(key) ? "✓ scelto" : "tocca per scegliere"}</span>
        </button>`).join("") + `</div>`;
    } else if (this._step === 2) {
      const notify = (d.notify_services || []).filter(s => s.startsWith("notify.mobile_app") || s.startsWith("notify.telefono"));
      body += `<div class="card"><h3>🔔 Notifiche famiglia</h3>
        <p class="muted">Telefoni destinatari del gruppo famiglia (pulsanti e dati preservati).</p>
        ${notify.map(s => `<label class="row"><input type="checkbox" data-notify="${s}" ${this._answers.notify_recipients.includes(s) ? "checked" : ""}> ${this._esc(s)}</label>`).join("") || "<p>Nessun telefono rilevato.</p>"}
        <label class="row">Nome gruppo <input id="groupName" value="${this._esc(this._answers.notify_group_name)}"></label></div>
        <div class="card"><h3>🛒 Lista spesa</h3>
        <label class="row">Entità todo <select id="todoEntity"><option value="">— scegli —</option>
        ${(d.todo_entities || []).map(t => `<option ${this._answers.todo_entity === t ? "selected" : ""}>${t}</option>`).join("")}</select></label>
        <p class="muted">Credenziali, codici allarme e account si inseriscono solo nelle integrazioni, mai nel wizard.</p></div>`;
    } else if (this._step === 3 || this._step === 4) {
      body += `<div class="card"><h3>📋 Piano</h3>` + (this._plan?.steps || []).map(s =>
        `<div class="planRow"><div><b>${this._esc(s.title)}</b><small>${this._esc(s.detail)}</small></div>${chip(s.status)}</div>`).join("") + `</div>`;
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
      :host{display:block;font-family:system-ui,sans-serif;color:var(--primary-text-color,#eee)}
      .wrap{max-width:1080px;margin:0 auto;padding:18px}
      h1{font-size:28px;margin:4px 0} .sub{opacity:.75;margin-bottom:16px}
      .steps{display:flex;gap:6px;flex-wrap:wrap;margin:14px 0}
      .step{padding:8px 12px;border-radius:999px;background:rgba(127,127,127,.18);font-size:13px}
      .step.on{background:#facc15;color:#111;font-weight:700}
      .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
      .card,.mod{background:var(--card-background-color,#1c1c22);border-radius:24px;padding:18px;border:1px solid rgba(127,127,127,.25)}
      .mod{text-align:left;color:inherit;cursor:pointer;display:flex;flex-direction:column;gap:8px}
      .mod.on{outline:3px solid #facc15} .modIcon{font-size:34px} .check{color:#facc15;font-weight:700}
      .muted{opacity:.7} .row{display:flex;gap:10px;align-items:center;padding:8px 0;flex-wrap:wrap}
      input,select{padding:10px;border-radius:12px;border:1px solid rgba(127,127,127,.4);background:transparent;color:inherit}
      .planRow{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1px solid rgba(127,127,127,.18)}
      .planRow small{display:block;opacity:.72;margin-top:2px}
      .chip{height:fit-content;padding:4px 10px;border-radius:999px;background:rgba(127,127,127,.2);white-space:nowrap;font-size:12px}
      .chip.ok,.chip.done{background:#14532d;color:#bbf7d0}.chip.manual,.chip.todo{background:#7c2d12;color:#fed7aa}
      .chip.install,.chip.configure{background:#713f12;color:#fde68a}
      .err,.warn{border-radius:18px;padding:14px;margin:12px 0;background:#7f1d1d;color:#fee2e2}
      .warn{background:#713f12;color:#fef3c7}
      .bar{display:flex;gap:10px;flex-wrap:wrap;margin-top:18px}
      button.act{padding:13px 20px;border-radius:999px;border:0;background:#facc15;color:#111;font-weight:800;cursor:pointer}
      button.ghost{background:rgba(127,127,127,.2);color:inherit}
      @media(max-width:640px){.wrap{padding:12px}h1{font-size:23px}.grid{grid-template-columns:1fr 1fr}.mod{padding:13px}}
    </style><div class="wrap">
      <h1>🪄 Jarvis Setup</h1><div class="sub">Installa e configura l'ecosistema Jarvis passo passo. Niente viene applicato senza il tuo ok.</div>
      <div class="steps">${steps.map((s, i) => `<span class="step ${i === this._step ? "on" : ""}">${i + 1}. ${s}</span>`).join("")}</div>
      ${body}
      <div class="bar">
        ${this._step > 0 && this._step < 5 ? `<button class="act ghost" id="back">Indietro</button>` : ""}
        ${this._step < 2 ? `<button class="act" id="next">Avanti</button>` : ""}
        ${this._step === 2 ? `<button class="act" id="plan">Vedi piano</button>` : ""}
        ${this._step === 3 ? `<button class="act" id="toApply">Applica…</button>` : ""}
        ${this._step === 4 ? `<button class="act" id="apply" ${this._busy ? "disabled" : ""}>${this._busy ? "Applico…" : "Conferma e applica"}</button>` : ""}
        <button class="act ghost" id="export">Esporta configurazione</button>
        <label class="act ghost" style="display:inline-block">Importa<input id="import" type="file" accept="application/json" hidden></label>
        ${this._data?.has_snapshot ? `<button class="act ghost" id="rollback">Rollback</button>` : ""}
      </div></div>`;
    const q = s => this.shadowRoot.querySelector(s);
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
    if (q("#back")) q("#back").onclick = () => { this._step--; this._render(); };
    if (q("#plan")) q("#plan").onclick = () => this._makePlan();
    if (q("#toApply")) q("#toApply").onclick = () => { this._step = 4; this._render(); };
    if (q("#apply")) q("#apply").onclick = () => this._apply();
    if (q("#export")) q("#export").onclick = () => this._export();
    if (q("#import")) q("#import").onchange = e => e.target.files[0] && this._import(e.target.files[0]);
    if (q("#rollback")) q("#rollback").onclick = () => this._rollback();
  }
}
customElements.define("jarvis-setup-panel", JarvisSetupPanel);
