// Runs NeuroVocal's real browser speech scripts against a fake speech engine.
//
// The fake copies Chrome behavior observed in instrumented runs. Utterances
// play one at a time and cancel() reports "interrupted" or "canceled"
// asynchronously. A speak() made while a just-cancelled utterance is still
// winding down is silently dropped: it never starts and the engine reports it
// as pending forever.
//
// Input (stdin, JSON): { playbacks: {nonce: html}, unlock: html, steps: [...],
//                        voicesDelay: ms | null, engine: "chrome" | "dropAll" }
// Output (stdout, JSON): { spoken: [text], primers: n, statuses: {nonce: text} }

const input = JSON.parse(await new Promise((resolve) => {
  let data = "";
  process.stdin.on("data", (chunk) => { data += chunk; });
  process.stdin.on("end", () => resolve(data));
}));

// Virtual clock so multi-second scenarios run instantly.
let now = 0;
let sequence = 0;
const timers = [];
const setTimer = (fn, ms = 0) => { timers.push({ at: now + Math.max(0, ms), seq: sequence++, fn }); return sequence; };
const flushMicrotasks = () => new Promise((resolve) => setImmediate(resolve));
async function advance(ms) {
  const target = now + ms;
  for (;;) {
    await flushMicrotasks();
    timers.sort((a, b) => a.at - b.at || a.seq - b.seq);
    if (!timers.length || timers[0].at > target) break;
    const timer = timers.shift();
    now = timer.at;
    timer.fn();
  }
  now = target;
  await flushMicrotasks();
}

const spoken = [];
let primers = 0;
const dispatched = [];

function fire(utterance, type, error) {
  const event = { type, error, utterance };
  if (type === "start" && utterance.text.trim()) spoken.push(utterance.text);
  utterance[`on${type}`]?.(event);
  for (const fn of utterance.listeners[type] || []) fn(event);
}

class FakeUtterance {
  constructor(text) { this.text = text; this.volume = 1; this.listeners = {}; }
  addEventListener(type, fn) { (this.listeners[type] ||= []).push(fn); }
}

let VOICES = input.voices ?? [{ name: "Samantha", lang: "en-US", localService: true, default: true }];

class FakeSynth {
  constructor(engine, voicesDelay) {
    this.engine = engine;
    this.queue = [];
    this.limbo = [];
    this.current = null;
    this.windingDown = false;
    this.voicesReady = voicesDelay == null;
    this.voiceListeners = [];
    if (!this.voicesReady) {
      setTimer(() => { this.voicesReady = true; this.voiceListeners.forEach((fn) => fn()); }, voicesDelay);
    }
  }
  get speaking() { return this.current !== null; }
  get pending() { return this.queue.length > 0 || this.limbo.length > 0; }
  getVoices() { return this.voicesReady ? VOICES : []; }
  addEventListener(type, fn) { if (type === "voiceschanged") this.voiceListeners.push(fn); }
  removeEventListener(type, fn) { this.voiceListeners = this.voiceListeners.filter(f => f !== fn); }
  speak(utterance) {
    if (!utterance.text.trim()) {
      primers += 1;
      if (this.engine === "brokenPrimer") throw Error("primer failed");
    }
    else {
      dispatched.push(utterance.voice?.name ?? null);
      if (this.engine === "blocked") return fire(utterance, "error", "not-allowed");
      if (this.engine === "throw") throw Error("device failed");
    }
    if ((this.engine === "dropAll" && utterance.text.trim()) || this.windingDown) { this.limbo.push(utterance); return; }
    this.queue.push(utterance);
    this.pump();
  }
  pump() {
    if (this.current || this.pumping || !this.queue.length) return;
    this.pumping = true;
    setTimer(() => {
      this.pumping = false;
      if (this.current || !this.queue.length) return;
      const utterance = this.queue.shift();
      this.current = utterance;
      fire(utterance, "start");
      setTimer(() => {
        if (this.current !== utterance) return;
        this.current = null;
        fire(utterance, "end");
        this.pump();
      }, utterance.text.trim() ? 2000 : this.engine === "coldPrimer" ? 2200 : 700);
    }, this.engine === "slow" ? 250 : 0);
  }
  cancel() {
    const interrupted = this.current;
    const dropped = [...this.queue, ...this.limbo];
    this.current = null;
    this.queue = [];
    this.limbo = [];
    if (interrupted) this.windingDown = true;
    setTimer(() => {
      this.windingDown = false;
      if (interrupted) fire(interrupted, "error", "interrupted");
      dropped.forEach((utterance) => fire(utterance, "error", "canceled"));
    });
  }
}

const listeners = {click: [], input: []};
const observers = new Set();
globalThis.MutationObserver = class {
  constructor(fn) { this.fn = fn; }
  observe() { observers.add(this.fn); }
  disconnect() { observers.delete(this.fn); }
};
const boxes = {};
let currentBox = null;
const editor = {value: input.texts[1]};
const fragments = {value: "water"};
const guardBox = {textContent: ""};
const attributes = owner => ({
  setAttribute: (name, value) => { owner[name] = value; },
  removeAttribute: name => { delete owner[name]; },
  toggleAttribute: (name, on) => { if (on) owner[name] = ""; else delete owner[name]; },
});
const bodyAttributes = {}, speakAttributes = {};
const speakButton = attributes(speakAttributes);
const document = {
  body: attributes(bodyAttributes),
  getElementById: id => ({"nv-speech": currentBox, "nv-guard": guardBox})[id] ?? null,
  addEventListener: (type, fn) => listeners[type].push(fn),
  querySelector: selector => ({
    ".st-key-final_message textarea": editor,
    ".st-key-message_fragments textarea": fragments,
    ".st-key-speak_message button": speakButton,
  })[selector],
};
const window = {
  speechSynthesis: new FakeSynth(input.engine || "chrome", input.voicesDelay ?? null),
  SpeechSynthesisUtterance: FakeUtterance,
  document,
};
window.parent = window;
const navigator = { language: "en-US" };

function runScript(html) {
  const code = html.split("<script>")[1].split("</script>")[0];
  new Function("window", "document", "navigator", "setTimeout", code)(window, document, navigator, setTimer);
}

function notifyVoiceChange() { window.speechSynthesis.voiceListeners.forEach(fn => fn()); }
function disconnectBoxes() {
  Object.values(boxes).forEach(box => { box.isConnected = false; });
  observers.forEach(fn => fn());
}
function emit(type, key, selected = false) {
  // The app draws the selected option as a primary button.
  const container = {querySelector: selector => selected && selector.includes("primary") ? {} : null};
  const target = {closest: selector => selector.includes("st-key-" + key) ? container : null};
  listeners[type].forEach(fn => fn({target, preventDefault() {}, stopImmediatePropagation() {}}));
}

for (const [step, arg] of input.steps) {
  if (step === "install_unlock") runScript(input.unlock);
  else if (step === "tap") emit("click", "speak_message");
  else if (step === "click") emit("click", arg);
  else if (step === "click_selected_option") emit("click", "option_", true);
  else if (step === "edit") { editor.value = arg; emit("input", "final_message"); }
  else if (step === "fragments") { fragments.value = arg; emit("input", "message_fragments"); }
  else if (step === "silent_edit") editor.value = arg;
  else if (step === "voices") { VOICES = arg; notifyVoiceChange(); }
  else if (step === "approve") { editor.value = input.texts[arg]; runScript(input.approvals[arg]); }
  else if (step === "unavailable") window.speechSynthesis = null;
  else if (step === "run") {
    disconnectBoxes();
    currentBox = boxes[arg] = { textContent: "Starting speech…", dataset: {}, isConnected: true };
    runScript(input.playbacks[arg]);
  } else if (step === "rerun_without_playback") disconnectBoxes();
  else if (step === "advance") await advance(arg);
  else throw new Error(`unknown step ${step}`);
}

const statuses = Object.fromEntries(Object.entries(boxes).map(([nonce, box]) => [nonce, box.textContent]));
process.stdout.write(JSON.stringify({
  spoken, primers, statuses, dispatched,
  guard: guardBox.textContent,
  stale: "data-nv-stale" in bodyAttributes,
  speakLooksDisabled: speakAttributes["aria-disabled"] === "true",
}));
