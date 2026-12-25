// Every change is saved on this device first. The server gets it when there is internet.
const $ = id => document.getElementById(id), KEY = "home-expenses";
let state = JSON.parse(localStorage.getItem(KEY) || '{"items":{},"queue":{},"conflicts":{}}'), online = true, busy = false;
const save = () => localStorage.setItem(KEY, JSON.stringify(state));
const money = c => (c / 100).toFixed(2);
const cents = text => /^\d{1,6}([.,]\d{1,2})?$/.test(text.trim()) ? Math.round(parseFloat(text.trim().replace(",", ".")) * 100) : 0;
const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };

function change(item) {
  const old = state.queue[item.id];
  state.queue[item.id] = { id: item.id, title: item.title, cents: item.cents, day: item.day, deleted: !!item.deleted, base: old ? old.base : item.version || 0 };
  state.items[item.id] = { ...item };
  save(); draw(); sync();
}

async function sync() {
  if (busy) return;
  busy = true;
  const sent = JSON.stringify(Object.values(state.queue).filter(c => !state.conflicts[c.id]));
  try {
    const res = await fetch("/sync", { method: "POST", headers: { "Content-Type": "application/json" }, body: `{"changes":${sent}}` });
    if (!res.ok) throw new Error(res.status);
    const answer = await res.json();
    online = true;
    for (const c of JSON.parse(sent)) if (answer.saved.includes(c.id)) {
      const now = state.queue[c.id], server = answer.items.find(i => i.id === c.id);
      if (JSON.stringify(now) === JSON.stringify(c)) delete state.queue[c.id];
      else now.base = server.version; // edited again while the first change was on its way
    }
    for (const c of answer.conflicts) state.conflicts[c.mine.id] = c;
    for (const i of answer.items) if (!state.queue[i.id]) state.items[i.id] = i;
  } catch { online = false; }
  busy = false; save(); draw();
}

function choose(id, mine) {
  const { theirs } = state.conflicts[id], own = state.queue[id];
  delete state.conflicts[id]; delete state.queue[id];
  if (mine) change({ ...own, version: theirs ? theirs.version : 0 });
  else { if (theirs) state.items[id] = theirs; else delete state.items[id]; save(); draw(); }
}

function el(tag, text, props = {}) { return Object.assign(document.createElement(tag), { textContent: text }, props); }
function draw() {
  const waiting = Object.keys(state.queue).length;
  $("status").textContent = online ? (waiting ? `Waiting: ${waiting}` : "All saved") : `Offline${waiting ? `, ${waiting} waiting` : ""}`;
  $("status").className = online ? "" : "off";
  const items = Object.values(state.items).filter(i => !i.deleted).sort((a, b) => a.title.localeCompare(b.title));
  $("list").replaceChildren(...items.map(i => {
    const row = el("li", "");
    row.append(el("b", i.title));
    if (state.queue[i.id]) row.append(el("span", "Not sent yet", { className: "wait" }));
    row.append(el("span", money(i.cents)), el("button", "Edit", { onclick: () => edit(i) }), el("button", "Delete", { onclick: () => change({ ...i, deleted: true }) }));
    return row;
  }));
  $("total").textContent = `Total: ${money(items.reduce((s, i) => s + i.cents, 0))}`;
  $("conflicts").replaceChildren(...Object.values(state.conflicts).map(({ mine, theirs }) => {
    const box = el("section", "", { className: "clash" }), pick = el("div", "");
    const button = (label, v, own) => { const b = el("button", label, { onclick: () => choose(mine.id, own) }); b.append(el("small", !v || v.deleted ? "Deleted" : `${v.title}, ${money(v.cents)}`)); return b; };
    pick.append(button("Keep my change", mine, true), button("Keep the other change", theirs, false));
    box.append(el("h2", "This expense changed on two devices"), el("p", "Choose the one that is correct."), pick);
    return box;
  }));
}
function edit(i) {
  $("title").value = i.title; $("amount").value = money(i.cents); $("add").dataset.id = i.id; $("add").lastElementChild.textContent = "Save"; $("amount").focus();
}
$("add").onsubmit = e => {
  e.preventDefault();
  const amount = cents($("amount").value), title = $("title").value.trim(), id = e.target.dataset.id;
  $("error").textContent = amount && title ? "" : "Enter an amount such as 12.50.";
  if (!amount || !title) return;
  const old = id && state.items[id];
  delete e.target.dataset.id; e.target.lastElementChild.textContent = "Add"; e.target.reset();
  change({ day: today(), version: 0, ...old, id: id || crypto.randomUUID(), title, cents: amount, deleted: false });
};
addEventListener("online", sync); addEventListener("offline", () => { online = false; draw(); });
setInterval(sync, 15000);
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js");
draw(); sync();
