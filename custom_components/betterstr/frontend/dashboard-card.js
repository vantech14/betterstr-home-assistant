const WRITE_FEEDBACK = {
  create_booking: "Booking saved.",
  modify_booking: "Booking updated.",
  cancel_booking: "Booking cancelled.",
  send_tv_message: "TV message queued.",
  post_emergency_banner: "Emergency banner published.",
  clear_emergency_banner: "Emergency banner cleared.",
};

class BetterSTRControls extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.busy = false;
    this.shadowRoot.innerHTML = `
      <style>
        .controls { padding: 16px; }
        h2 { margin: 0 0 8px; font-size: 18px; }
        .state { margin: 0 0 14px; padding: 12px; border-radius: 12px; background: var(--secondary-background-color); }
        .tv-header { display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap; }
        .tv-header strong::before { content:""; display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:8px; background:var(--secondary-text-color); }
        .tv-header [data-power="on"]::before { background:var(--success-color,#389269); }
        .tv-header [data-power="standby"]::before { background:var(--warning-color,#eea631); }
        .tv-header [data-power="off"]::before { background:var(--error-color,#ce5959); }
        .state dl:not([hidden]) { display:grid; grid-template-columns: auto minmax(0,1fr); gap:6px 12px; margin:10px 0 0; font-size:.91em; }
        .state dt { color:var(--secondary-text-color); }
        .state dd { text-align:right; margin:0; overflow-wrap:anywhere; font-variant-numeric:tabular-nums; }
        .buttons { display: flex; flex-wrap: wrap; gap: 8px; }
        .expiry { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
        .expiry label { display: grid; gap: 4px; }
        .expiry[hidden], .expiry label[hidden] { display: none; }
        .expiry input, .expiry select, .booking input, .picker select, .message select, .message textarea {
          background: var(--secondary-background-color);
          border: 1px solid var(--divider-color);
          border-radius: 8px;
          color: var(--primary-text-color);
          font: inherit;
          min-height: 36px;
          padding: 0 8px;
        }
        .booking summary { cursor: pointer; font-weight: 600; }
        .booking form { display: grid; gap: 12px; margin-top: 12px; }
        .booking label { display: grid; gap: 4px; min-width: 0; grid-template-columns: minmax(0,1fr); }
        .booking input { box-sizing: border-box; width: 100%; min-width: 0; max-width: 100%; }
        .booking input:is([type=date],[type=datetime-local]) { appearance:none; -webkit-appearance:none; }
        .booking input::-webkit-date-and-time-value { min-width:0; text-align:center; }
        .state details { margin-top:12px; }
        .state summary { cursor:pointer; }
        .launcher { margin-top:8px; width:100%; }
        .booking p { margin: 0; color: var(--secondary-text-color); }
        .booking button { justify-self: start; }
        .booking [hidden] { display: none !important; }
        .booking .tabs, .booking .pair { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(150px,100%),1fr)); gap: 10px; }
        .booking .tabs { margin: 14px 0; }
        .booking .tabs [aria-pressed=true], .booking button[type=submit] { background: var(--primary-color); color: var(--text-primary-color,white); }
        .booking .cancel button { color: var(--error-color); }
        .booking fieldset, .booking section, .booking .cancel { display:grid; border:0; padding:0; margin:12px 0 0; gap:12px; min-width:0; }
        .booking details, .booking .cancel { border-top:1px solid var(--divider-color); padding-top:12px; }
        .booking details label, .booking details .pair { margin-top:8px; }
        .booking select, .booking textarea { font:inherit; color:inherit; background:var(--secondary-background-color); border:1px solid var(--divider-color); border-radius:8px; padding:8px; width:100%; min-width:0; box-sizing:border-box; }
        .booking p { font-size: .92em; line-height:1.45; overflow-wrap:anywhere; }
        .booking .outcome:not(:empty) { color:var(--primary-text-color); margin-top:12px; border-left:3px solid var(--primary-color); padding-left:10px; }
        .booking .notify-option { display: flex; align-items: center; }
        .booking input[type="checkbox"] { width: auto; min-height: 0; }
        .picker, .message { display: grid; gap: 8px; margin: 0 0 12px; }
        .picker[hidden], .message[hidden] { display: none; }
        .picker label, .message > label { display: grid; gap: 4px; min-width: 0; }
        .picker label[hidden], .buttons:empty { display: none; }
        .message { margin: 16px 0 0; }
        .message textarea { box-sizing: border-box; width: 100%; padding: 8px; }
        .message fieldset { border: 1px solid var(--divider-color); border-radius: 8px; margin: 0; }
        .message fieldset label { display: block; padding: 3px 0; }
        .message button { justify-self: start; }
        button {
          background: var(--secondary-background-color);
          border: 1px solid var(--divider-color);
          border-radius: 10px;
          color: var(--primary-text-color);
          cursor: pointer;
          font: inherit;
          min-height: 44px;
          padding: 0 14px;
        }
        button:disabled { cursor: default; opacity: .55; }
        button:focus-visible { outline: 2px solid var(--primary-color); }
        .feedback {
          position: fixed;
          inset: auto 16px calc(20px + env(safe-area-inset-bottom));
          margin: auto;
          max-width: 440px;
          z-index: 10;
          padding: 12px 16px;
          border-radius: 10px;
          background: var(--primary-text-color);
          color: var(--card-background-color, var(--primary-background-color));
          box-shadow: 0 3px 12px #0003;
          overflow-wrap: anywhere;
        }
      </style>
      <ha-card>
        <div class="controls">
          <h2></h2>
          <div class="picker" hidden>
            <label>Property <select class="property"></select></label>
            <label class="power-target" hidden>TV for power and launcher <select class="power-tv"></select></label>
          </div>
          <section class="state" hidden>
            <div class="tv-header"><strong></strong><button type="button">Refresh status</button></div>
            <dl></dl>
            <details><summary>Device details</summary><dl></dl></details>
          </section>
          <div class="expiry" hidden>
            <label>Banner expiry
              <select class="expiry-mode">
                <option value="duration">Show for</option>
                <option value="until">Show until</option>
              </select>
            </label>
            <label class="duration-label">Minutes
              <input class="duration" type="number" min="1" step="1" value="5">
            </label>
            <label class="until-label" hidden>Local date and time
              <input class="until" type="datetime-local">
            </label>
          </div>
          <div class="buttons"></div>
          <button type="button" class="launcher" hidden>Leave launcher for 10 min</button>
          <form class="message" hidden>
            <label>Message type
              <select name="mode">
                <option value="standard">Standard message</option>
                <option value="banner">Emergency banner</option>
              </select>
            </label>
            <fieldset class="message-targets">
              <legend>TVs to receive the message</legend>
            </fieldset>
            <p class="banner-target" hidden>All linked TVs at this property receive the banner.</p>
            <label>Message <textarea name="text" rows="3" maxlength="1000" required></textarea></label>
            <fieldset class="message-options">
              <legend>Standard message options</legend>
              <label><input name="popup" type="checkbox" checked> Pop-up</label>
              <label><input name="wake_tv" type="checkbox"> Wake TV</label>
            </fieldset>
            <button type="submit">Send message</button>
          </form>
          <details class="booking" hidden>
            <summary>Bookings</summary>
            <div class="tabs">
              <button type="button" class="new">New booking</button>
              <button type="button" class="manage">Manage bookings</button>
            </div>
            <p class="zone"></p>
            <section hidden>
              <div class="pair">
                <label>From<input type="date" class="from"></label>
                <label>Through<input type="date" class="through"></label>
              </div>
              <button class="refresh" type="button">Refresh list</button>
              <label>Reservation<select class="reservations"></select></label>
              <p class="info"></p>
            </section>
            <form autocomplete="off">
              <fieldset>
                <div class="pair">
                  <label>First name<input name="first_name"></label>
                  <label>Last name<input name="last_name"></label>
                  <label>Check-in<input name="check_in" type="datetime-local"></label>
                  <label>Checkout<input name="check_out" type="datetime-local"></label>
                  <label>Guests<input name="guests" type="number" min="1" step="1" placeholder="1"></label>
                  <label>Status<select name="status"><option value="">Default (accepted)</option><option value="accepted">Accepted</option><option value="pending">Pending</option><option value="cancelled">Cancelled</option></select></label>
                </div>
                <details><summary>Guest contact</summary>
                  <label>Email<input name="email" type="email"></label>
                  <label>Phone<input name="phone" type="tel" placeholder="+44…"></label>
                </details>
                <details><summary>Reference and booking date</summary>
                  <label>Reference<input name="reference" maxlength="64" placeholder="Generated automatically"></label>
                  <label>Booked on<input name="booking_date" type="datetime-local"></label>
                </details>
                <details><summary>Access and host notes</summary>
                  <label>New door code (leave blank to keep existing)<input name="door_code" type="password" autocomplete="new-password"></label>
                  <label>Host notes<textarea name="notes" rows="3"></textarea></label>
                </details>
                <details><summary>Price</summary>
                  <div class="pair">
                    <label>Total<input name="total_amount" type="number" step="any" min="0"></label>
                    <label>Currency<input name="currency" maxlength="3" pattern="[A-Za-z]{3}" placeholder="EUR"></label>
                  </div>
                </details>
                <label class="notify-option"><input name="notify" type="checkbox"> Notify guest</label>
                <p>Run applicable BetterSTR rules, which may send email or SMS. Delivery is not confirmed.</p>
                <button type="submit">Create booking</button>
              </fieldset>
            </form>
            <div class="cancel" hidden>
              <label class="notify-option"><input type="checkbox"> Notify guest on cancellation</label>
              <p>Run applicable BetterSTR rules, which may send email or SMS. Delivery is not confirmed.</p>
              <button type="button">Cancel booking</button>
            </div>
            <p class="outcome" role="status"></p>
          </details>
        </div>
      </ha-card>
      <div class="feedback" role="status" aria-live="polite" hidden></div>
    `;
    this.heading = this.shadowRoot.querySelector("h2");
    this.state = this.shadowRoot.querySelector(".state");
    this.tvLabel = this.state.querySelector("strong");
    this.tvStats = this.state.querySelector("dl");
    this.tvInfo = this.state.querySelector("details dl");
    this.launcher = this.shadowRoot.querySelector(".launcher");
    this.launcher.onclick = () => {
      const entity = this.currentTV;
      const name = this._hass.states[entity]?.attributes.friendly_name || entity;
      if (this.launcher.disabled || !window.confirm("Leave the BetterSTR launcher on " + name + " for 10 minutes?")) return;
      const data = {tv_entity: entity, minutes: 10};
      if (this.currentProperty?.uuid) data.property_uuid = this.currentProperty.uuid;
      return this.run({domain: "betterstr", service: "leave_launcher", data,
        feedback: "Queued for the next TV check-in. BetterSTR will return automatically."});
    };
    this.tvRefresh = this.state.querySelector("button");
    this.tvRefresh.onclick = () => this.run({
      domain: "homeassistant", service: "update_entity", data: {},
      target: {entity_id: this.currentTV}, feedback: "TV refresh requested.",
    });
    this.buttons = this.shadowRoot.querySelector(".buttons");
    this.feedback = this.shadowRoot.querySelector(".feedback");
    this.propertyPicker = this.shadowRoot.querySelector(".property");
    this.powerPicker = this.shadowRoot.querySelector(".power-tv");
    this.propertyPicker.addEventListener("change", () => this.updateTargets());
    this.powerPicker.addEventListener("change", () => this.renderState());
    this.messageForm = this.shadowRoot.querySelector(".message");
    this.messageTargets = this.shadowRoot.querySelector(".message-targets");
    this.messageForm.elements.mode.addEventListener("change", () => this.updateMessageMode());
    this.messageForm.addEventListener("submit", (event) => {
      event.preventDefault();
      this.sendMessage();
    });
    this.booking = this.shadowRoot.querySelector(".booking");
    this.bookingForm = this.booking.querySelector("form");
    const find = (selector) => this.booking.querySelector(selector);
    this.bookingSubmit = find('button[type="submit"]');
    this.list = find("section");
    this.picker = find(".reservations");
    this.outcome = find(".outcome");
    this.cancelBox = find(".cancel");
    this.cancelNotify = find(".cancel input");
    this.revision = 0;
    find(".new").onclick = () => this.resetBooking(false);
    find(".manage").onclick = () => this.loadBookings();
    find(".refresh").onclick = () => this.loadBookings();
    this.picker.onchange = () => this.openBooking();
    this.cancelBox.querySelector("button").onclick = () => this.cancelBooking();
    this.bookingForm.addEventListener("invalid", (event) => {
      const group = event.target.closest("details");
      if (group) group.open = true;
    }, true);
    this.bookingForm.onsubmit = (event) => {
      event.preventDefault();
      this.submitBooking();
    };
    this.expiry = this.shadowRoot.querySelector(".expiry");
    this.expiryMode = this.shadowRoot.querySelector(".expiry-mode");
    this.duration = this.shadowRoot.querySelector(".duration");
    this.until = this.shadowRoot.querySelector(".until");
    const durationLabel = this.shadowRoot.querySelector(".duration-label");
    const untilLabel = this.shadowRoot.querySelector(".until-label");
    this.expiryMode.addEventListener("change", () => {
      const useDuration = this.expiryMode.value === "duration";
      durationLabel.hidden = !useDuration;
      untilLabel.hidden = useDuration;
    });
  }

  setConfig(config) {
    const actions = config.actions ?? [];
    const properties = config.properties ?? [];
    if (!Array.isArray(actions) || !Array.isArray(properties)
        || (!config.entity && !config.calendar && !properties.length && !actions.length)) {
      throw new Error("Set a BetterSTR TV or calendar entity, or configure BetterSTR actions.");
    }
    if (config.messaging && !properties.length) {
      throw new Error("Configure at least one BetterSTR property for messaging.");
    }
    if (config.entity && !/^media_player\.[a-z0-9_]+$/.test(config.entity)) {
      throw new Error("Use a BetterSTR media_player entity for TV power.");
    }
    if (config.calendar && !/^calendar\.[a-z0-9_]+$/.test(config.calendar)) {
      throw new Error("Use a BetterSTR calendar entity for booking creation.");
    }
    const controls = actions.map(({ action, label, data = {}, expiry_picker = false }) => {
      const service = action?.startsWith("betterstr.") && action.slice("betterstr.".length);
      if (!service || !Object.hasOwn(WRITE_FEEDBACK, service) || !label) {
        throw new Error("Each manual control needs a label and a BetterSTR write action.");
      }
      return {
        domain: "betterstr", service, label, data, feedback: WRITE_FEEDBACK[service],
        returnsResponse: service === "post_emergency_banner" || service.endsWith("_booking"),
        expiryPicker: service === "post_emergency_banner" && expiry_picker === true,
      };
    });
    if (config.entity || properties.some((property) => property.tvs?.length)) {
      for (const power of ["on", "off"]) {
        controls.push({
          domain: "media_player", service: `turn_${power}`, label: `TV ${power.toUpperCase()}`,
          feedback: `TV ${power} command queued.`,
        });
      }
    }
    this.config = config;
    this.properties = properties;
    this.hasPresetExpiry = controls.some((control) => control.expiryPicker);
    this.messageForm.hidden = !config.messaging;
    this.shadowRoot.querySelector(".picker").hidden = !properties.length;
    this.propertyPicker.replaceChildren(
      ...properties.map((property, index) => new Option(property.name, index)),
    );
    this.heading.textContent = config.title || "BetterSTR";
    this.buttons.replaceChildren();
    this.controls = controls.map((control) => {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = control.label;
      button.addEventListener("click", () => this.run(control.domain === "media_player"
        ? { ...control, target: { entity_id: this.currentTV } }
        : control));
      this.buttons.append(button);
      return { control, button };
    });
    this.updateTargets();
  }

  get currentProperty() {
    return this.properties?.[Number(this.propertyPicker.value)];
  }

  get currentTV() {
    return this.currentProperty ? this.powerPicker.value : this.config?.entity;
  }

  get currentCalendar() {
    return this.currentProperty ? this.currentProperty.calendar : this.config?.calendar;
  }

  get bookingPropertyUUID() {
    const uuid = this._hass?.states[this.currentCalendar]?.attributes?.betterstr_property_uuid;
    return this.currentProperty?.uuid && this.currentProperty.uuid !== uuid ? null : uuid;
  }

  updateTargets() {
    const tvs = this.currentProperty?.tvs ?? [];
    this.powerPicker.replaceChildren(...tvs.map((tv) => new Option(tv.name, tv.entity)));
    this.shadowRoot.querySelector(".power-target").hidden = !tvs.length;
    for (const label of this.messageTargets.querySelectorAll("label")) label.remove();
    for (const tv of tvs) {
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.type = "checkbox";
      input.value = tv.entity;
      input.checked = tvs.length === 1;
      label.append(input, " " + tv.name);
      this.messageTargets.append(label);
    }
    this.booking.hidden = !this.currentCalendar;
    this.list.querySelector(".from").value = this.list.querySelector(".through").value = "";
    this.resetBooking(false);
    this.updateMessageMode();
    this.renderState();
  }

  updateMessageMode() {
    const banner = !this.messageForm.hidden && this.messageForm.elements.mode.value === "banner";
    this.messageTargets.hidden = banner;
    this.shadowRoot.querySelector(".message-options").hidden = banner;
    this.shadowRoot.querySelector(".banner-target").hidden = !banner;
    this.messageForm.elements.text.maxLength = banner ? 500 : 1000;
    this.messageForm.querySelector("button").textContent = banner ? "Publish banner" : "Send message";
    this.expiry.hidden = !banner && !this.hasPresetExpiry;
  }

  set hass(hass) {
    const lastProperty = this.bookingPropertyUUID;
    const previousZone = this.zone;
    this._hass = hass;
    this.renderState();
    if (lastProperty && (lastProperty !== this.bookingPropertyUUID || previousZone !== this.zone)) {
      this.resetBooking(false);
    }
  }

  connectedCallback() {
    clearInterval(this.tvClock);
    this.tvClock = setInterval(() => this.renderTV(), 30000);
    this.renderTV();
  }

  renderTV() {
    const entity = this.currentTV;
    const tv = this._hass?.states?.[entity];
    const a = tv?.attributes || {};
    const available = !!(this._hass?.connected && a.betterstr_tv_id && tv.state !== "unavailable");
    this.state.hidden = !entity;
    this.tvRefresh.disabled = this.busy || !available;
    this.launcher.hidden = !entity || !this._hass?.services?.betterstr?.leave_launcher;
    this.launcher.disabled = this.busy || !available || this.launcher.hidden;
    this.tvInfo.parentElement.hidden = !available;
    this.tvInfo.replaceChildren();
    this.tvStats.hidden = !available;
    const power = a.betterstr_power;
    const label = {on: "On", standby: "Standby", off: "Off"}[power] || "Unknown";
    this.tvLabel.textContent = available ? "TV · " + label : "TV unavailable";
    this.tvLabel.dataset.power = available ? power : "";
    this.tvStats.replaceChildren();
    if (!available) return;
    let list = this.tvStats;
    const row = (title, value, stamp) => {
      const dt = document.createElement("dt");
      const dd = document.createElement("dd");
      dt.textContent = title;
      dd.textContent = value;
      if (stamp && Number.isFinite(Date.parse(stamp))) dd.title = new Date(stamp).toLocaleString();
      list.append(dt, dd);
    };
    const relative = (timestamp, roundMinutes = false) => {
      const seconds = Math.floor((Date.now() - Date.parse(timestamp)) / 1000);
      if (!Number.isFinite(seconds)) return "Unknown";
      if (seconds < -60) return new Date(timestamp).toLocaleString();
      if (seconds < 60) return "Just now";
      if (roundMinutes && seconds < 3600) {
        const minutes = Math.round(seconds / 60);
        return minutes === 60 ? "1 hr ago" : minutes + " min ago";
      }
      const [unit, scale] = seconds < 3600 ? ["min", 60] : seconds < 86400 ? ["hr", 3600] : ["day", 86400];
      const count = Math.floor(seconds / scale);
      return count + " " + unit + (unit === "day" && count > 1 ? "s" : "") + " ago";
    };
    row("Last TV check-in", relative(a.betterstr_last_seen, true), a.betterstr_last_seen);
    if (a.betterstr_last_power_event_at || a.betterstr_last_power_event) {
      row("Last power event", [a.betterstr_last_power_event, relative(a.betterstr_last_power_event_at)].filter(Boolean).join(" · "), a.betterstr_last_power_event_at);
      if (a.betterstr_last_power_event_cause) row("Cause", a.betterstr_last_power_event_cause);
    }
    list = this.tvInfo;
    row("Last HA refresh", relative(a.betterstr_last_polled), a.betterstr_last_polled);
    const interval = a.betterstr_poll_interval;
    row("Refresh interval", interval ? (interval % 60 ? interval + " sec" : interval / 60 + " min") : "Unknown");
    if (a.betterstr_model) row("Model", a.betterstr_model);
    if (a.betterstr_app_version) row("BetterSTR app", a.betterstr_app_version);
  }

  renderState() {
    const entity = this.currentTV;
    const tv = entity ? this._hass?.states[entity] : undefined;
    const isBetterSTRTV = Boolean(tv?.attributes?.betterstr_tv_id);
    this.renderTV();
    for (const { control, button } of this.controls ?? []) {
      const unavailableTV = control.domain === "media_player"
        && (!isBetterSTRTV || tv.state === "unavailable");
      button.disabled = !this._hass?.connected || this.busy || unavailableTV;
    }
    this.propertyPicker.disabled = this.busy;
    this.powerPicker.disabled = this.busy;
    this.messageForm.querySelector("button").disabled = this.busy || !this._hass?.connected;
    const calendar = this.currentCalendar ? this._hass?.states[this.currentCalendar] : undefined;
    this.zone = calendar?.attributes.betterstr_timezone;
    const restricted = this._hass?.user?.is_admin === false;
    this.bookingReady = !restricted && !!(this._hass?.connected && this.bookingPropertyUUID && this.zone
      && calendar.state !== "unavailable" && this._hass.services?.betterstr?.manage_bookings);
    this.booking.querySelector(".zone").textContent = restricted
      ? "Only Home Assistant administrators can manage bookings here."
      : this.bookingReady ? "Property time · " + this.zone : "Check the property, calendar and time zone.";
    this.bookingForm.querySelector("fieldset").disabled = this.busy || !this.bookingReady;
    for (const button of this.booking.querySelectorAll("button")) button.disabled = this.busy || !this.bookingReady;
    this.picker.disabled = this.busy || !this.bookingReady || this.picker.options.length < 2;
    for (const date of this.list.querySelectorAll("input")) date.disabled = this.busy;
    this.cancelNotify.disabled = this.busy || !this.bookingReady;
  }

  async run(control) {
    if (this.busy || !this._hass?.connected) return false;
    if (control.service === "cancel_booking" || control.data?.status === "cancelled") {
      const d = control.data;
      if (!window.confirm(["Confirm cancellation?", "Property: " + (this._hass.states[d.property_entity]?.attributes.friendly_name || d.property_entity || d.property_uuid),
          "Booking: " + (d.reservation || d.reference || d.first_name), "Notify guest: " + Boolean(d.notify)].join("\n"))) return false;
    }
    this.busy = true;
    this.renderState();
    try {
      const data = control.expiryPicker
        ? { ...control.data, expires_at: this.bannerExpiry() }
        : control.data;
      const result = await this._hass.callService(
        control.domain, control.service, data, control.target, false,
        control.returnsResponse ?? false,
      );
      const id = result?.response?.banner_id;
      const notified = result?.response?.notified;
      let message = control.feedback;
      if (id !== undefined) message += ` ID: ${id}.`;
      if (control.service.endsWith("_booking") && data.notify) {
        message += notified === true
          ? " BetterSTR accepted the notification request."
          : " BetterSTR did not confirm a notification.";
      }
      if (control.service.endsWith("_booking") && !this.list.hidden
          && ((data.property_uuid && data.property_uuid === this.bookingPropertyUUID)
              || (data.property_entity && data.property_entity === this.currentCalendar))) {
        if (!await this.loadBookings()) message += " Refresh the list later.";
      }
      this.showFeedback(message);
      return true;
    } catch (error) {
      this.showFeedback(control.service.endsWith("_booking") ? "Check BetterSTR before retrying." : error?.message || "BetterSTR action failed.");
      return false;
    } finally {
      this.busy = false;
      this.renderState();
    }
  }

  resetBooking(manage, keepList = false) {
    this.revision++;
    this.row = null;
    this.original = null;
    this.draft = null;
    this.bookingForm.reset();
    this.cancelNotify.checked = false;
    this.cancelBox.hidden = true;
    this.outcome.textContent = "";
    this.bookingForm.hidden = manage;
    this.list.hidden = !manage;
    this.list.querySelector(".info").textContent = "";
    this.booking.querySelector(".new").setAttribute("aria-pressed", String(!manage));
    this.booking.querySelector(".manage").setAttribute("aria-pressed", String(manage));
    if (!keepList) this.picker.replaceChildren();
    const f = this.bookingForm.elements;
    f.first_name.required = !manage;
    f.check_in.required = f.check_out.required = true;
    f.reference.readOnly = f.booking_date.readOnly = manage;
    f.status.querySelector('[value="cancelled"]').disabled = manage;
    this.bookingSubmit.textContent = manage ? "Save changes" : "Create booking";
    for (const details of this.bookingForm.querySelectorAll("details")) details.open = false;
    this.renderState();
  }

  async lookup(params) {
    if (!this.bookingReady) throw new Error();
    const result = await this._hass.callService("betterstr", "manage_bookings",
      { property_uuid: this.bookingPropertyUUID, ...params }, undefined, false, true);
    if (!result?.response) throw new Error();
    return result.response;
  }

  async loadBookings() {
    this.resetBooking(true);
    const revision = this.revision;
    const start = this.list.querySelector(".from");
    const end = this.list.querySelector(".through");
    this.picker.disabled = true;
    this.outcome.textContent = "Loading bookings…";
    try {
      if (!start.value || !end.value) {
        const parts = new Intl.DateTimeFormat("en-CA", { timeZone: this.zone,
          year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date());
        const values = Object.fromEntries(parts.map(({type, value}) => [type, value]));
        start.value = [values.year, values.month, values.day].join("-");
        end.value = new Date(Date.parse(start.value) + 90 * 86400000).toISOString().slice(0, 10);
      }
      const { reservations } = await this.lookup({ start: start.value, end: end.value });
      if (revision !== this.revision) return;
      this.picker.replaceChildren(new Option(reservations.length ? "Select a booking" : "No bookings", ""));
      for (const row of reservations) {
        this.picker.add(new Option(this.description(row) + (row.editable ? "" : " · Read only"), row.id));
      }
      this.renderState();
      this.outcome.textContent = "";
      return true;
    } catch {
      if (revision === this.revision) this.outcome.textContent = "List unavailable. Check the date range and try again later.";
      return false;
    }
  }

  description(row) {
    return [row.guest_name, row.platform_id || row.id, row.arrival_date, row.departure_date, row.status].filter(Boolean).join(" · ");
  }

  async openBooking() {
    const reservation = this.picker.value;
    this.resetBooking(true, true);
    if (!reservation) return;
    const revision = this.revision;
    this.outcome.textContent = "Loading booking…";
    try {
      const { reservation: row } = await this.lookup({ reservation });
      if (revision !== this.revision || row.id !== reservation) return;
      this.row = row;
      const info = this.list.querySelector(".info");
      info.textContent = [this.description(row), row.total_price, row.editable
        ? "Only changes are sent. Blank fields may be unavailable. Leave them blank to keep stored values."
        : "Read only. Manage this booking at its source."].filter(Boolean).join(" · ");
      this.outcome.textContent = "";
      if (!row.editable) return;
      const values = { ...row, door_code: "", reference: row.platform_id, check_in: row.arrival_date,
        check_out: row.departure_date, email: row.guest_email ?? row.email, phone: row.guest_phone ?? row.phone };
      for (const input of this.bookingForm.elements) {
        if (!input.name || input.name === "notify") continue;
        const value = values[input.name] ?? "";
        input.value = input.type === "datetime-local" ? String(value).replace(" ", "T").slice(0, 16) : value;
      }
      this.original = Object.fromEntries(new FormData(this.bookingForm));
      this.bookingForm.hidden = this.cancelBox.hidden = false;
    } catch {
      if (revision === this.revision) this.outcome.textContent = "Booking unavailable. Refresh the list.";
    }
  }

  async submitBooking() {
    if (!this.bookingReady || this.busy || this.bookingForm.hidden || !this.bookingForm.reportValidity()) return;
    const data = {};
    if (this.row && this.bookingForm.elements.status.value === "cancelled") return;
    for (const [k, raw] of new FormData(this.bookingForm)) {
      if (k === "notify" || (this.row && ["reference", "booking_date"].includes(k))) continue;
      if (this.row && raw === this.original[k]) continue;
      const value = raw.trim();
      if (!value) {
        if (this.row && this.original[k]) {
          this.outcome.textContent = "Clearing stored fields is not supported. Restore the value or edit it in BetterSTR.";
          return;
        }
        continue;
      }
      data[k] = ["guests", "total_amount"].includes(k) ? Number(value) : value;
    }
    if (this.row && !Object.keys(data).length) {
      this.outcome.textContent = "No changes to save.";
      return;
    }
    if (!this.row) {
      if (!data.first_name) {
        this.outcome.textContent = "Enter a first name.";
        return;
      }
      if (!data.reference) {
        const bytes = crypto.getRandomValues(new Uint8Array(16));
        data.reference = this.draft ||= "ha-" + Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("");
        this.bookingForm.elements.reference.value = data.reference;
      }
      data.create_only = true;
      if (data.status === "cancelled" && !window.confirm("Create an already cancelled booking at " + this.propertyLabel + " for " + data.first_name + " (" + data.reference + ")?")) return;
    } else {
      data.reservation = this.row.id;
    }
    data.notify = this.bookingForm.elements.notify.checked;
    await this.writeBooking(this.row ? "modify_booking" : "create_booking", data);
  }

  get propertyLabel() {
    return this.currentProperty?.name || this._hass.states[this.currentCalendar]?.attributes.friendly_name || this.currentCalendar;
  }

  async cancelBooking() {
    if (!this.row?.editable || !this.bookingReady || this.busy) return;
    const notify = this.cancelNotify.checked;
    if (!window.confirm(["Cancel this booking?", this.propertyLabel, this.description(this.row),
        "Notify guest: " + (notify ? "Yes" : "No")].join("\n\n"))) return;
    await this.writeBooking("cancel_booking", { reservation: this.row.id, notify });
  }

  async writeBooking(service, fields) {
    this.busy = true;
    this.renderState();
    const uuid = this.bookingPropertyUUID;
    const revision = this.revision;
    this.outcome.textContent = "Saving…";
    try {
      const result = await this._hass.callService("betterstr", service,
        { ...fields, property_uuid: uuid }, undefined, false, true);
      if (revision !== this.revision) return;
      const response = result?.response || {};
      let message = WRITE_FEEDBACK[service];
      if (service === "create_booking") {
        if (response.created === true) message = "Booking created.";
        if (response.created === false) message = "Existing booking updated. Check the reference.";
        message += " Reference: " + fields.reference + ".";
      }
      if (fields.notify) message += response.notified === true
        ? " BetterSTR accepted the notification request. Delivery is unconfirmed."
        : " Notification status unconfirmed.";
      if (response.refresh_pending) message += " Calendar refresh pending.";
      if (service === "create_booking") this.resetBooking(false);
      else if (!await this.loadBookings()) message += " Refresh the list later.";
      this.outcome.textContent = message;
      this.showFeedback(message);
    } catch (error) {
      if (revision !== this.revision) return;
      this.bookingForm.elements.notify.checked = this.cancelNotify.checked = false;
      const safe = String(error?.message || "");
      this.outcome.textContent = (/^(BetterSTR rate limit|Reference already|Only active manual|Choose a time outside|Checkout must follow|This booking reference|The requested booking overlaps|This property needs|This BetterSTR credential)/.test(safe)
        ? safe : "Save not confirmed. Check BetterSTR before retrying.") +
        (fields.reference ? " Reference: " + fields.reference : "");
    } finally {
      this.busy = false;
      this.renderState();
    }
  }

  async sendMessage() {
    if (this.busy || !this._hass?.connected || !this.messageForm.reportValidity()) return;
    const property = this.currentProperty;
    const fields = this.messageForm.elements;
    const text = fields.text.value.trim();
    const banner = fields.mode.value === "banner";
    if (!property?.uuid || !text || text.length > (banner ? 500 : 1000)) {
      this.showFeedback("Choose a property and enter a message within the character limit.");
      return;
    }
    if (banner) {
      if (!window.confirm("Publish an emergency banner on all TVs at " + property.name + "?")) return;
      const sent = await this.run({
        domain: "betterstr", service: "post_emergency_banner", expiryPicker: true,
        data: { property_uuid: property.uuid, message: text },
        returnsResponse: true, feedback: "Emergency banner published.",
      });
      if (sent) fields.text.value = "";
      return;
    }
    const targets = [...this.messageTargets.querySelectorAll("input:checked")];
    if (!targets.length) {
      this.showFeedback("Select at least one TV.");
      return;
    }
    this.busy = true;
    this.renderState();
    const failed = [];
    const sent = [];
    const options = { popup: fields.popup.checked, wake_tv: fields.wake_tv.checked };
    try {
      for (const target of targets) {
        const tv = this._hass.states[target.value];
        const id = tv?.attributes.betterstr_tv_id;
        try {
          if (!id || tv.state === "unavailable") throw new Error("TV unavailable");
          await this._hass.callService("betterstr", "send_tv_message", {
            property_uuid: property.uuid, tv: String(id), text, ...options,
          }, undefined, false);
          sent.push(target);
        } catch (error) {
          failed.push(`${tv?.attributes.friendly_name || target.value}: ${error.message || "Send failed"}`);
        }
      }
      if (failed.length) {
        for (const target of sent) target.checked = false;
        this.showFeedback(`Queued for ${sent.length} TV(s). ${failed.join("; ")}`);
      } else {
        fields.text.value = "";
        this.showFeedback(`Message queued for ${sent.length} TV(s).`);
      }
    } finally {
      this.busy = false;
      this.renderState();
    }
  }

  bannerExpiry() {
    const now = Date.now();
    let expiry;
    if (this.expiryMode.value === "duration") {
      const minutes = Number(this.duration.value);
      if (!Number.isSafeInteger(minutes) || minutes < 1) {
        throw new Error("Enter a duration of at least one whole minute.");
      }
      expiry = new Date(now + minutes * 60_000);
    } else {
      expiry = new Date(this.until.value);
    }
    if (!Number.isFinite(expiry.getTime()) || expiry.getTime() <= now) {
      throw new Error("Choose a banner expiry in the future.");
    }
    return expiry.toISOString();
  }

  showFeedback(message) {
    clearTimeout(this.feedbackTimer);
    this.feedback.textContent = message;
    this.feedback.hidden = false;
    this.feedbackTimer = setTimeout(() => { this.feedback.hidden = true; }, 5000);
  }

  disconnectedCallback() {
    clearInterval(this.tvClock);
    clearTimeout(this.feedbackTimer);
    this.feedback.hidden = true;
  }

  getCardSize() {
    return 2;
  }
}

if (!customElements.get("betterstr-controls")) {
  customElements.define("betterstr-controls", BetterSTRControls);
}
