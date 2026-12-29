/* What all parts of the page share: talking to the program, what the page knows, and drawing a part only when it changed. */
"use strict";
const $ = (selector, root = document) => root.querySelector(selector);
const OURS = { "X-Paper2AI": "1" };
const TOAST_MS = 9000;
const FLASH_MS = 2000;

/* ---- Small helpers ---- */

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
  return node;
}
const button = (text, onclick, className = "plain") => el("button", { type: "button", textContent: text, onclick, className });
const link = (text, href) => el("a", { textContent: text, href, target: "_blank", rel: "noreferrer" });
const CROSS = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 3l10 10M13 3L3 13"/></svg>';

async function ask(path, options) {
  let reply;
  try {
    reply = await fetch(path, options);
  } catch {
    throw new Error("The program is not running any more. Start it again in the terminal: paper2ai app");
  }
  if (!reply.ok) throw Object.assign(new Error((await reply.json()).error), { status: reply.status });
  return reply;
}
const askJson = async (path) => (await ask(path)).json();
const post = async (path, body = "", headers = {}) => (await ask(path, { method: "POST", body, headers: { ...OURS, ...headers } })).json();

function complain(message) {
  $("#problem").textContent = message;
  $("#problem").hidden = !message;
}
/* For buttons: what goes wrong is said on the page. */
const trying = (act) => async (...given) => {
  try {
    return await act(...given);
  } catch (error) {
    return complain(error.message);
  }
};

let toastTimer;
function say(text, act, name = "Undo") {
  clearTimeout(toastTimer);
  $("#toast").replaceChildren(el("span", { textContent: text }), ...(act ? [button(name, () => { $("#toast").replaceChildren(); act(); })] : []));
  toastTimer = setTimeout(() => $("#toast").replaceChildren(), TOAST_MS);
}
function flash(node, text) {
  node.dataset.label ??= node.textContent;
  node.textContent = text;
  setTimeout(() => { node.textContent = node.dataset.label; }, FLASH_MS);
}
/* Safari copies only what is asked for at the click itself, so the clipboard gets the promise and not the text. */
async function copy(node, text) {
  try {
    const words = Promise.resolve(text()).then((value) => new Blob([value], { type: "text/plain" }));
    if (window.ClipboardItem) await navigator.clipboard.write([new ClipboardItem({ "text/plain": words })]);
    else await navigator.clipboard.writeText(await (await words).text());
    flash(node, "Copied");
  } catch {
    flash(node, "Not copied");
    complain("Your browser did not allow copying. Allow it for this page, or open the file from its folder.");
  }
}

/* ---- What the page knows ---- */

const remembered = (name) => { try { return JSON.parse(localStorage.getItem(name)); } catch { return null; } };
const remember = (name, value) => localStorage.setItem(name, JSON.stringify(value));

let state = {
  open: "reader", offers: null, way: "app", offer: "", base: "", effort: "", steps: null, result: null, problem: "", isBusy: false,
  reader: remembered("chosen reader"), hasFigures: remembered("figures") ?? true, isCheaper: remembered("cheaper") ?? false, hasLog: false,
  made: { place: "", place_id: "", suggested: "", groups: [] }, wanted: null, isMoving: false, isSwitching: false,
  jobs: [], batch: [], fresh: [], find: "",
};
function change(next) {
  state = { ...state, ...next };
  render();
}

/* ---- Drawing ---- */

const drawn = {};
/* A part is drawn again only when something it shows has changed, so nothing typed is lost while papers are read. */
function draw(id, shows, parts) {
  const now = JSON.stringify(shows);
  if (drawn[id] === now) return;
  drawn[id] = now;
  const part = $(`#${id}`), held = part.contains(document.activeElement) && whereIs(document.activeElement, part);
  part.replaceChildren(...parts().filter(Boolean));
  if (held) held()?.focus({ preventScroll: true });
}
/* How to find the same control after its part was drawn again. */
function whereIs(node, part) {
  if (node.id) return () => document.getElementById(node.id);
  if (node.name) return () => [...part.querySelectorAll("input")].find((input) => input.name === node.name && input.value === node.value);
  const key = node.closest("[data-key]")?.dataset.key, { className, textContent } = node;
  return () => [...(key ? part.querySelector(`[data-key="${key}"]`) : part)?.querySelectorAll("button") ?? []].find((one) => one.className === className && one.textContent === textContent);
}
const heading = (box, text) => el("h2", { id: `${box}-title`, tabIndex: -1, textContent: text });
function goTo(open) {
  change({ open });
  $(`#${open}-title`)?.focus();
}

function render() {
  const { open, reader, made, jobs } = state, isLater = { reader: !reader, papers: !reader, place: !made.place && !hasFinished() };
  $("#path").dataset.open = open;
  for (const id of ["reader", "papers", "place"]) $(`#${id}`).className = `box ${open === id ? "open" : isLater[id] ? "later" : "set"}`;
  draw("reader", [open === "reader", state.offers, state.way, state.offer, state.base, state.effort, state.steps, state.result, state.problem, state.isBusy, reader, state.hasFigures, state.isCheaper, state.hasLog, isSaving()], readerBox);
  draw("papers", [open === "papers", reader, made.place, running().map((job) => job.id), batchOf()], papersBox);
  draw("place", [open === "place", made, state.wanted, state.isMoving, hasFinished()], placeBox);
  draw("asking", [made.has_search, state.isSwitching], askingParts);
  draw("library", [jobs.map(({ percent, message, ...job }) => job), made, state.find, state.fresh], libraryParts);
  draw("below", [hasPapers()], () => (hasPapers() ? questions() : example()));
  draw("agents", [], agentParts);
  showProgress();
}

/* ---- Windows on the page: an X, a click beside it, or Escape closes them ---- */

function openWindow(id, ...children) {
  const dialog = $(`#${id}`), cross = button("", () => dialog.close(), "cross");
  cross.ariaLabel = "Close";
  cross.innerHTML = CROSS;
  dialog.replaceChildren(...children.filter(Boolean), cross);
  if (!dialog.open) dialog.showModal();
  ($(".press", dialog) ?? cross).focus();
}
for (const dialog of document.querySelectorAll("dialog")) {
  let isDownBeside = false;                 // a drag that starts inside, such as marking text, must not close it
  const isBeside = ({ target, clientX: x, clientY: y }) => { const at = dialog.getBoundingClientRect(); return target === dialog && (x < at.left || x > at.right || y < at.top || y > at.bottom); };
  dialog.addEventListener("pointerdown", (event) => { isDownBeside = isBeside(event); });
  dialog.addEventListener("click", (event) => { if (isDownBeside && isBeside(event)) dialog.close(); });
}
