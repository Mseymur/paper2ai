/* The path of three boxes: which AI converts, which papers, where they go. The open box asks; the others say what was answered. */
"use strict";
const DONE_MS = 1500;
const SIGN_IN_MS = 2000;
const SIGN_IN_TRIES = 90;
const EFFORTS = { low: "Low", medium: "Medium", high: "High", xhigh: "Very high", max: "Highest" };
const LOCAL = { id: "local", kind: "here", to: "", name: "A model on this computer", state: "not set up", models: [] };
const NOBODY = { id: "none", kind: "none", to: "", name: "No AI at all", state: "ready", models: [] };
const WAYS = {
  app: { name: "An AI app you have", about: "Claude, Gemini or Codex. Uses your subscription, no key needed.", kinds: ["app"] },
  key: { name: "An API key", about: "You pay the company for each paper, $0.28 to $0.80 with Claude.", kinds: ["key"] },
  own: { name: "Stay private", about: "A model on this computer, or no AI. Nothing leaves it while converting.", kinds: ["here", "none"] },
};
const SAID = { ready: "Signed in", "signed out": "Not signed in", "not installed": "Not installed", "no key": "No key yet", "not working": "Key not accepted", "not set up": "Not running" };
const HINTS = { "Claude Sonnet 5.6": "The one we measured and recommend.", "Gemini Helium": "The one we recommend for Gemini." };

/* What each gives and what it takes. The numbers stand in guide.js. */
const ABOUT = {
  figures: "Recommended. Values, labels and arrows become text. Without it figures stay pictures, and converting costs less.",
  saving: "Haiku reads tables and formulas, Sonnet the figures and what our check doubts. A third to a half cheaper, with as many facts right in our test.",
  log: "Writes down every step. Only needed to find out why something came out wrong.",
};

/* ---- Which AI converts ---- */

const offersOf = (way) => {
  const found = state.offers ?? [], here = found.some((offer) => offer.kind === "here") ? [] : [LOCAL];
  return [...found, ...here, NOBODY].filter((offer) => WAYS[way].kinds.includes(offer.kind));
};
const isUsable = (offer) => offer.state === "ready" && (offer.kind === "none" || offer.models.length > 0);
/* Without a choice yet: Claude, which we measured most, else the first that is ready. */
const suggested = (offers) => offers.find((offer) => offer.id === "claude" && isUsable(offer)) ?? offers.find((offer) => offer.kind !== "none" && isUsable(offer)) ?? offers[0];
const chosen = () => offersOf(state.way).find((offer) => offer.id === state.offer) ?? suggested(offersOf(state.way));
const shortName = (offer) => offer.kind === "app" ? { agy: "Gemini", claude: "Claude", codex: "Codex" }[offer.id] ?? offer.name : offer.kind === "key" ? offer.to : offer.name;
const basesOf = (offer) => [...new Set(offer.models.map((model) => model.base))];
/* The model picked, or the one we recommend, or the first; the same for its effort. */
function pickedModel(offer) {
  const best = offer.models.find((model) => model.id === offer.recommended) ?? offer.models[0];
  const same = offer.models.filter((model) => model.base === (basesOf(offer).includes(state.base) ? state.base : best?.base));
  return same.find((model) => model.effort === state.effort) ?? same.find((model) => model.id === offer.recommended) ?? same.find((model) => model.effort === "low") ?? same[0];
}
/* Save mode needs the model we recommend; with any other one it is not offered, so it must not be sent either. */
const canSave = (offer, model) => Boolean(offer?.cheaper) && model === offer.recommended;
function isSaving() {
  const { isCheaper, offers, reader } = state;
  return isCheaper && Boolean(reader) && (offers ? canSave(offers.find((offer) => offer.id === reader.id), reader.model) : Boolean(reader.canSave));
}
const privacyOf = (offer) => !offer.to ? "Nothing leaves this computer while converting."
  : `Only ${state.hasFigures ? "tables, figures" : "tables"}, formulas, scans and unreadable symbols go to ${offer.to}, with the text that belongs to them. The rest stays on this computer.`;

function option(group, value, isChosen, name, about, onchange) {
  return el("label", { className: "option" }, el("input", { type: "radio", name: group, value, checked: isChosen, onchange }), el("b", { textContent: name }), about && el("span", { textContent: about }));
}
/* `about` says what is gained and what can go wrong, so that nobody has to guess. */
function tick(text, isOn, onchange, about) {
  const input = el("input", { type: "checkbox", checked: isOn, onchange: () => onchange(input.checked, input) });
  return el("label", { className: "tick" }, input, el("span", {}, text, about && el("small", { textContent: about })));
}
const pickOffer = (id) => () => change({ offer: id, base: "", effort: "", problem: "", steps: null, result: null });
const pickWay = (id) => () => change({ way: id, offer: "", base: "", effort: "", problem: "", steps: null, result: null });

function modelPicker(offer) {
  const model = pickedModel(offer), bases = basesOf(offer), efforts = offer.models.filter((one) => one.base === model.base && one.effort).map((one) => one.effort);
  const select = (id, values, now, name, onpick) => { const node = el("select", { id, onchange: () => onpick(values[node.selectedIndex]) }, ...values.map((value) => new Option(name(value)))); node.selectedIndex = values.indexOf(now); return node; };
  const hint = HINTS[model.base] ?? (model.note || (offer.id === "codex" ? "Codex picks one itself." : "Not measured by us."));
  return el("div", { className: "pickers" },
    el("label", {}, "Model", select("model", bases, model.base, (base) => base, (base) => change({ base, effort: "" }))),
    efforts.length > 1 && el("label", {}, "Effort", select("effort", efforts, model.effort, (effort) => EFFORTS[effort], (effort) => change({ base: model.base, effort }))),
    el("small", { textContent: `${hint[0].toUpperCase()}${hint.slice(1).replace(/\.?$/, ".")}${efforts.length > 1 ? " Low effort is enough for most papers; more takes longer and uses more tokens." : ""}` }));
}

function localSteps(offer) {
  const pull = offer.id === "local" ? null : el("p", {}, `It runs, but none of its models can see pictures (${offer.blind} found). In a terminal, run `, el("code", { textContent: "ollama pull qwen3-vl:8b" }), ".");
  return pull ?? el("ol", { className: "small" },
    el("li", {}, "Install ", link("Ollama", "https://ollama.com/download"), " and open it."),
    el("li", {}, "In a terminal, run ", el("code", { textContent: "ollama pull qwen3-vl:8b" }), ". It downloads 6 GB; with less than 16 GB of memory take ", el("code", { textContent: "qwen3-vl:4b" }), " (3 GB)."),
    el("li", {}, "Come back and press “Check again”. LM Studio works too. Such models are slower and make more mistakes."));
}

/* What stands beside the list of AIs: what is still missing, or the model. */
function fieldsOf(offer) {
  if (isUsable(offer)) {
    return offer.kind === "none" ? [el("p", { textContent: "The text is exact, tables are lined up as printed, and figures stay pictures." })]
      : [modelPicker(offer), offer.kind === "key" && button("Use another key", trying(async () => { await post(`api/readers/${offer.id}/forget-key`); await findReaders(); }))];
  }
  if (offer.kind === "key") {
    return [offer.why && el("p", { className: "warn", textContent: `${offer.why}.` }),
      el("label", {}, `Your ${offer.to} key`, el("input", { type: "password", id: "key", autocomplete: "off", spellcheck: false, onkeydown: (event) => { if (event.key === "Enter") checkKey(); } }),
        el("small", {}, `Kept in the key store of this computer and sent only to ${offer.to}. `, link("Where do I get one?", offer.page)))];
  }
  if (offer.kind === "here") return [localSteps(offer)];
  if (offer.state === "signed out") return [el("p", {}, "“Sign in” opens the company’s own page; this program never sees your password. If nothing opens, run ", el("code", { textContent: offer.command }), " in a terminal.")];
  if (offer.state === "not installed") return [el("p", {}, "This app is not on your computer. ", link("Get it from its maker", offer.page), ", then press “Check again”.")];
  return [el("p", { textContent: "The app did not list its models. Update it, then press “Check again”." })];
}
function actOf(offer) {
  if (offer.kind === "none") return button("Continue without an AI", () => finish(offer), "press");
  if (isUsable(offer)) return button("Connect", () => connect(offer), "press");
  if (offer.kind === "key") return button("Check the key", checkKey, "press");
  if (offer.state === "signed out") return button("Sign in", () => signIn(offer), "press");
  return button("Check again", trying(async () => { change({ isBusy: true }); await findReaders(); change({ isBusy: false }); }), "press");
}

function readerForm() {
  if (!state.offers) return [heading("reader", "Looking for AIs on this computer"), el("div", { className: "moving endless", role: "status" })];
  const offer = chosen(), act = actOf(offer);
  if (state.isBusy) Object.assign(act, { disabled: true, textContent: offer.state === "signed out" ? "Waiting for you to sign in" : "Checking" });
  return [
    heading("reader", "Which AI converts your papers?"),
    el("p", { className: "lead", textContent: "It works once for each paper and turns the PDF into a file for AIs. Later you can ask any AI about it." }),
    el("div", { className: "ways", role: "radiogroup", ariaLabel: "How" }, ...Object.entries(WAYS).map(([id, way]) => option("way", id, state.way === id, way.name, way.about, pickWay(id)))),
    el("div", { className: "choice" },
      el("div", { className: "offers", role: "radiogroup", ariaLabel: "Which one" }, ...offersOf(state.way).map((one) => option("offer", one.id, one === offer, shortName(one),
        one.kind === "none" ? "Free, and nothing to set up" : one.kind === "here" && one.state === "ready" ? "Running" : one.kind === "key" && one.state === "ready" ? "Key works" : SAID[one.state] ?? one.state, pickOffer(one.id)))),
      el("div", { className: "fields" }, ...fieldsOf(offer).filter(Boolean))),
    state.problem && el("p", { className: "problem", role: "alert", textContent: state.problem }),
    el("p", { className: "privacy", textContent: privacyOf(offer) }),
    el("div", { className: "end" }, act, state.reader ? button("Keep the one I have", () => goTo("papers")) : button("Compare setups", openGuide)),
    el("div", { className: "ticks" },
      offer.kind !== "none" && tick("Describe figures", state.hasFigures, (hasFigures) => { remember("figures", hasFigures); change({ hasFigures }); }, ABOUT.figures),
      canSave(offer, pickedModel(offer)?.id) && tick("Save mode", state.isCheaper, (isCheaper) => { remember("cheaper", isCheaper); change({ isCheaper }); }, ABOUT.saving),
      tick("Keep a detailed log", state.hasLog, (hasLog) => change({ hasLog }), ABOUT.log)),
  ];
}
function readerBox() {
  const { reader, steps, result } = state;
  if (state.open !== "reader") {
    return reader ? [heading("reader", reader.name), el("p", { textContent: `${reader.id === "none" ? "" : "Converts your papers. "}${reader.how}${reader.effort ? `, ${EFFORTS[reader.effort].toLowerCase()} effort` : ""}${isSaving() ? ", in save mode" : ""}.` }), el("div", { className: "row" }, button("Change", () => goTo("reader")))]
      : [heading("reader", "Which AI converts"), el("p", { textContent: "Not chosen yet" })];
  }
  if (!steps) return readerForm();
  const title = !result ? "Connecting" : result.state === "good" ? "Connected" : result.state === "weak" ? "It works, but not well" : "It could not read the table";
  return [heading("reader", title),
    el("ul", { className: "steps", role: "status" }, ...steps.map((text) => el("li", { textContent: text })), result ? el("li", { className: result.state === "good" ? "" : "bad", textContent: result.message }) : el("li", { className: "now", textContent: "Trying it on a made-up table" })),
    result && result.state !== "good" && el("div", { className: "end" }, button("Choose another", () => { change({ steps: null, result: null }); $("#reader-title").focus(); }, "press"), button("Use it anyway", () => finish(chosen())))];
}

async function connect(offer) {
  const model = pickedModel(offer), headers = { "X-Reader": offer.id, "X-Model": model.id };
  change({ steps: [offer.kind === "key" ? "The key works" : offer.kind === "here" ? `Found ${model.base}` : `${shortName(offer)} is signed in`], result: null, problem: "", base: model.base, effort: model.effort });
  $("#reader-title").focus();
  let result;
  try {
    result = await post("api/try", "", headers);
  } catch (error) {
    result = { state: "failed", message: `${error.message.replace(/\.?$/, ".")}` };
  }
  change({ result });
  if (result.state === "good") setTimeout(() => finish(offer), DONE_MS);
}
function finish(offer) {
  const model = offer.kind === "none" ? null : pickedModel(offer);
  const how = { app: `Through your ${shortName(offer)} app`, key: `With your ${offer.to} key`, here: "On this computer", none: "Tables as printed, figures as pictures" }[offer.kind];
  const reader = { id: offer.id, way: state.way, model: model?.id ?? "", base: model?.base ?? "", effort: offer.models.filter((one) => one.base === model?.base).length > 1 ? model.effort : "", name: model?.base || (offer.kind === "none" ? "No AI" : shortName(offer)), to: offer.to, how, canSave: canSave(offer, model?.id) };
  remember("chosen reader", reader);
  change({ reader, steps: null, result: null, problem: "" });
  goTo(needsPlace() ? "place" : "papers");
}

async function findReaders() {
  const offers = await askJson("api/readers"), { reader } = state;
  const isFirst = !state.offers;
  change({ offers });
  if (!isFirst) return;
  /* The one chosen before. A model on this computer that is not running now must never turn into a company's AI. */
  if (reader) {
    change({ way: reader.way, offer: reader.id, base: reader.base, effort: reader.effort });
    const now = offersOf(reader.way).find((offer) => offer.id === reader.id);
    if (!now || !isUsable(now) || (reader.model && !now.models.some((model) => model.id === reader.model))) change({ reader: null, open: "reader", problem: `${reader.name} is not ready any more. Finish the step below, or choose another.` });
  }
}
async function signIn(offer) {
  change({ isBusy: true, problem: "" });
  try {
    await post(`api/readers/${offer.id}/sign-in`);
    for (let i = 0; i < SIGN_IN_TRIES && chosen().id === offer.id && chosen().state === "signed out"; i++) {
      await new Promise((resolve) => setTimeout(resolve, SIGN_IN_MS));
      await findReaders();
    }
  } catch (error) {
    change({ problem: error.message });
  }
  change({ isBusy: false });
}
async function checkKey() {
  const offer = chosen(), key = $("#key").value.trim(), press = $("#reader .press");
  if (!key) return change({ problem: `Paste your ${offer.to} key first.` });
  Object.assign(press, { disabled: true, textContent: "Checking" });
  try {
    const { is_kept: isKept } = await post(`api/readers/${offer.id}/key`, key);
    change({ problem: "" });
    await findReaders();
    if (!isKept) say("This computer has no key store. The key is forgotten when the program ends.");
    $("#model")?.focus();
  } catch (error) {
    Object.assign(press, { disabled: false, textContent: "Check the key" });
    change({ problem: `${error.message.replace(/\.?$/, ".")}` });
    $("#key")?.focus();
  }
  return null;
}

/* ---- Which papers ---- */

function papersBox() {
  const isOpen = state.open === "papers", { total, done, left } = batchOf(), title = total > 1 ? `Converting, ${done} of ${total} done` : "Converting";
  if (!state.reader) return [heading("papers", "Add your papers"), el("p", { textContent: "First choose the AI that converts them" })];
  if (left && !isOpen) return [heading("papers", title), el("progress", { max: 100, ariaLabel: "All papers" }), el("ul", { id: "doing" }), el("div", { className: "row" }, button("Add more", () => goTo("papers")))];
  if (!isOpen) return [heading("papers", "Add papers"), el("p", { textContent: "PDFs or a whole folder" }), el("div", { className: "row" }, button("Add", () => goTo("papers")))];
  const files = el("input", { type: "file", accept: "application/pdf,.pdf", multiple: true, id: "files", onchange: () => { addPapers([...files.files]); files.value = ""; } });
  const folder = el("input", { type: "file", id: "folder", onchange: () => { addPapers([...folder.files]); folder.value = ""; } });
  folder.webkitdirectory = true;
  return [
    heading("papers", left ? title : "Drop your papers here"),
    left ? el("progress", { max: 100, ariaLabel: "All papers" }) : el("p", { textContent: state.made.place ? `They are converted, then saved in ${state.made.place}.` : "One PDF, several, or a whole folder." }),
    left > 0 && el("ul", { id: "doing" }),
    el("div", { className: "row" }, files, el("label", { htmlFor: "files", className: "press", textContent: left ? "Add more PDFs" : "Choose PDFs" }), folder, el("label", { htmlFor: "folder", className: "press second", textContent: "Choose a folder" }), left > 0 && button(left > 1 ? "Stop all" : "Stop", stopAll)),
  ];
}

/* ---- Where they go ---- */

const needsPlace = () => !state.made.place && (hasFinished() || openJobs().length > 0);

function placeBox() {
  const { made, wanted } = state;
  if (state.isMoving) return [heading("place", "Saving"), el("div", { className: "moving endless", role: "status" })];
  if (state.open !== "place") {
    return made.place ? [heading("place", `Saved in ${made.place.split(" / ").at(-1)}`), el("p", { textContent: made.place }), el("div", { className: "row" }, button("Open folder", trying(() => post(`api/folders/${made.place_id}/show`))), button("Change", () => goTo("place")))]
      : [heading("place", "Where they are saved"), el("p", { textContent: hasFinished() ? "Converted papers wait for a folder" : "You are asked once" }), hasFinished() && el("div", { className: "row" }, button("Choose a folder", () => goTo("place")))];
  }
  /* What is sent for each: the id of a folder used before, a whole path, or nothing for the one we suggest. */
  const used = made.groups.filter((group) => group.is_saved && !group.is_lost).map((group) => ({ value: group.id, label: group.label }));
  const all = [wanted, made.place && { value: made.place_id, label: made.place }, ...used, { value: "", label: made.suggested, about: "A new folder" }].filter(Boolean);
  const known = all.filter((one, i) => all.findIndex((other) => other.label === one.label) === i), picked = state.pickedPlace ?? known[0].value;
  return [
    heading("place", made.place ? "Where should new papers go?" : "Where should your papers go?"),
    el("div", { className: "offers", role: "radiogroup", ariaLabel: "Folder" }, ...known.map((one) => option("place", one.value, one.value === picked, one.label, one.about, () => { state = { ...state, pickedPlace: one.value }; }))),
    el("div", { className: "end" }, button("Save them here", () => settle($("[name=place]:checked").value), "press"), button("Choose another folder", () => chooseFolder((path, label) => { state = { ...state, pickedPlace: path }; change({ wanted: { value: path, label } }); })),
      el("p", { textContent: made.place ? "Papers saved before stay where they are." : "Each paper is saved there as soon as it is converted, and so are later ones." })),
  ];
}
/* The computer's own window for a folder; where there is none, its path is typed. */
async function chooseFolder(use) {
  say("Choose a folder in the window that opened.");
  try {
    const { path, label } = await post("api/place/choose");
    $("#toast").replaceChildren();
    if (path) use(path, label);
  } catch (error) {
    $("#toast").replaceChildren();
    if (error.status === 501) typePath(use);
    else complain(error.message);
  }
}
function typePath(use) {
  const path = el("input", { type: "text", id: "path-typed", placeholder: "/home/you/Documents/Papers", ariaLabel: "Path of the folder" });
  openWindow("typed", el("h2", { id: "typed-title", textContent: "Which folder?" }), el("p", { textContent: "No window for choosing a folder could be opened. Write its whole path. If it does not exist, it is created." }),
    el("form", { className: "row", onsubmit: (event) => { event.preventDefault(); if (path.value.trim()) { $("#typed").close(); use(path.value.trim(), path.value.trim()); } } }, path, el("button", { className: "press", textContent: "Use it" })));
  path.focus();
}
async function settle(place, then = () => goTo("papers")) {
  change({ isMoving: true });
  try {
    const { moved, label } = await post("api/place", place);
    await refresh();
    state = { ...state, pickedPlace: undefined };
    change({ isMoving: false, wanted: null });
    then();
    say(moved ? `${count(moved, "paper")} saved in ${label}. Later ones are saved there too.` : `New papers are saved in ${label}.`, trying(() => post(`api/folders/${state.made.place_id}/show`)), "Open folder");
  } catch (error) {
    change({ isMoving: false });
    complain(error.message);
  }
}
