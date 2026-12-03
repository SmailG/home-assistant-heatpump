// Card state shared across browsers through Home Assistant's per-user frontend
// storage (frontend/set_user_data + frontend/subscribe_user_data, server-side).
// localStorage is only a cache so the first paint does not wait for the server.

export const STORE_KEY = 'hp-compare-card.v1';

export function readCached() {
  try { return JSON.parse(localStorage.getItem(STORE_KEY) || 'null'); } catch { return null; }
}

export class StateSync {
  constructor(onRemote) {
    this._onRemote = onRemote; // called with a state object written by another browser
    this._pending = 0;
    this._unsub = null;
  }

  // Subscribe once per connection; the websocket library re-subscribes after reconnects.
  // `current` supplies the local state, uploaded when the server holds none yet.
  start(hass, current) {
    if (this._unsub) return;
    this._hass = hass;
    this._unsub = hass.connection.subscribeMessage((msg) => {
      if (this._pending) return; // our own write echoing back
      if (msg.value == null) { this.save(current()); return; }
      localStorage.setItem(STORE_KEY, JSON.stringify(msg.value));
      this._onRemote(msg.value);
    }, { type: 'frontend/subscribe_user_data', key: STORE_KEY });
  }

  stop() {
    this._unsub?.then((unsub) => unsub()).catch(() => {});
    this._unsub = null;
  }

  save(state) {
    localStorage.setItem(STORE_KEY, JSON.stringify(state));
    if (!this._hass) return;
    this._pending++;
    this._hass.callWS({ type: 'frontend/set_user_data', key: STORE_KEY, value: state })
      .catch((err) => console.warn('hp-compare-card: could not save state', err))
      .finally(() => { this._pending--; });
  }
}
