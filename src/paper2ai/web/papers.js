/* The papers: going in, being read, and all those made so far. */
"use strict";
const POLL_MS = 700;
const LOOK_AGAIN_MS = 8000;          // papers converted in the terminal or by an AI agent appear by themselves
const FRESH_MS = 3500;
const FIND_FROM = 6;
const MAX_PROBLEMS = 5;
const LONG_TITLE = 85;
const COLOURS = ["green", "tomato", "sky", "butter", "pink", "black"];
const KINDS = ["table", "figure", "formula", "scanned page", "picture of text", "unknown symbols", "hidden text"];
const WORDS = {
  verified: "a table: every word and number is printed in that row and column",
  matching: "the letters and values stand in the printed text; whether they sit at the right place is not checked",
  doubtful: "something did not match, twice; the file says what",
  unchecked: "little or nothing to compare with: look at the page before you quote it",
  failed: "the AI gave no usable answer; the picture is kept with the file",
  "left out": "text nobody can see on the page; it could be an instruction meant for your AI",
};
const IS_MAC = /mac/i.test(navigator.userAgentData?.platform ?? navigator.platform);
const SHOW = IS_MAC ? "Open in Finder" : "Show in folder";

const isOpenJob = (job) => job.state === "waiting" || job.state === "running";
const openJobs = () => state.jobs.filter(isOpenJob);
const running = () => state.jobs.find((job) => job.state === "running");
const hasFinished = () => state.made.groups.some((group) => !group.is_saved);
const hasPapers = () => state.made.groups.length > 0 || state.jobs.some((job) => job.state !== "done");
const many = (word) => ({ "picture of text": "pictures of text", "unknown symbols": "unknown symbols", "hidden text": "hidden texts" })[word] ?? `${word}s`;
const count = (n, word) => `${n} ${n === 1 ? word : many(word)}`;

/* ---- Going in ---- */

let timesStopped = 0;
async function upload(files) {
  const { reader, hasFigures, hasLog } = state, before = timesStopped, problems = [];
  if (!files.length) return;
  if (!reader) return complain("First choose who reads tables and figures. You can also go without an AI.");
  complain("");
  const headers = { "X-Reader": reader.id, "X-Model": reader.model, "X-Figures": hasFigures ? "1" : "0", "X-Log": hasLog ? "1" : "0", "X-Cheaper": state.isCheaper ? "1" : "0" };
  for (const file of files) {
    if (timesStopped !== before) break;
    try {
      await post("api/jobs", file, { ...headers, "X-Name": encodeURIComponent(file.name) });
    } catch (error) {
      problems.push(`${file.name}: ${error.message}`);
    }
    await poll();
    if (needsPlace() && state.open === "papers") goTo("place");
  }
  if (problems.length) complain([...problems.slice(0, MAX_PROBLEMS), ...(problems.length > MAX_PROBLEMS ? [`And ${problems.length - MAX_PROBLEMS} more.`] : [])].join("\n"));
}
function addPapers(files) {
  const papers = files.filter((file) => /^[^.].*\.pdf$/i.test(file.name)).sort((a, b) => a.name.localeCompare(b.name));
  return papers.length ? upload(papers) : complain("There is no PDF file in there.");
}
/* All files of a dropped folder, also those in folders inside it. The browser gives a folder's entries in portions. */
async function filesIn(entry) {
  if (entry.isFile) return [await new Promise((resolve, reject) => entry.file(resolve, reject))];
  const reader = entry.createReader();
  const portion = () => new Promise((resolve, reject) => reader.readEntries(resolve, reject));
  let entries = [];
  for (let more = await portion(); more.length; more = await portion()) entries = [...entries, ...more];
  return (await Promise.all(entries.map(filesIn))).flat();
}
function drop({ items, files }) {
  const entries = [...items].map((item) => item.webkitGetAsEntry?.()).filter(Boolean);
  if (!entries.some((entry) => entry.isDirectory)) return addPapers([...files]);
  return Promise.all(entries.map(filesIn)).then((found) => addPapers(found.flat()), (error) => complain(`The folder could not be read: ${error.message}`));
}
/* The last ones first, so that none of them starts while the others are cancelled. */
async function stopAll() {
  timesStopped += 1;
  await Promise.all([...openJobs()].reverse().map((job) => post(`api/jobs/${job.id}/cancel`).catch(() => null)));
  await poll();
  goTo("papers");
}

/* ---- Being read ---- */

let nextPoll;
async function poll() {
  clearTimeout(nextPoll);
  try {
    const before = new Map(state.jobs.map((job) => [job.id, job.state])), jobs = await askJson("api/jobs");
    const ended = jobs.filter((job) => before.has(job.id) && before.get(job.id) !== job.state && !isOpenJob(job));
    change({ jobs });
    if (ended.length) await arrived(ended);
    if (jobs.some(isOpenJob)) nextPoll = setTimeout(poll, POLL_MS);
  } catch (error) {
    complain(error.message);
  }
}
async function arrived(ended) {
  const shas = ended.filter((job) => job.state === "done").map((job) => job.paper);
  await refresh();
  change({ fresh: [...state.fresh, ...shas] });
  setTimeout(() => change({ fresh: state.fresh.filter((sha) => !shas.includes(sha)) }), FRESH_MS);
  const trouble = ended.find((job) => job.message.startsWith("It could not be saved"));
  if (trouble) complain(trouble.message.split("\n")[0]);
  if (ended.some((job) => job.state === "failed")) findReaders().catch(() => null);       // perhaps the AI is signed out now
  if (needsPlace() && state.open === "papers" && !openJobs().length) goTo("place");
}
const refresh = async () => change({ made: await askJson("api/papers") });

function showProgress() {
  const now = running();
  if (!now) return;
  const bar = $("#papers progress"), doing = $("#doing"), page = now.message.match(/page (\d+)/i)?.[1];
  if (bar) bar.value = now.percent;
  if (doing) doing.textContent = now.message === "Starting" ? "Starting. The very first time, this downloads a model (137 MB)." : `${titleOf(now)}${page ? `, page ${page}` : ""}`;
  $(`[data-key="${now.id}"]`)?.style.setProperty("--left", `${100 - now.percent}%`);
}

/* ---- One paper ---- */

const titleOf = (job) => job.name.replace(/\.pdf$/i, "");
const colourOf = (key, before) => { const at = parseInt(key.slice(0, 6), 16) % COLOURS.length; return COLOURS[at] === before ? COLOURS[(at + 1) % COLOURS.length] : COLOURS[at]; };
const isDoubt = (check) => /^page \d+: .*? (doubtful|failed),/.test(check);
const doubtsOf = (paper) => [...new Set(paper.checks.filter(isDoubt).map((check) => check.match(/^page (\d+)/)[1]))];

function countsOf(paper) {
  return KINDS.flatMap((kind) => Object.entries(paper.counts).filter(([name]) => name.startsWith(`${kind} `)).map(([name, n]) => `${count(n, kind)} ${name.slice(kind.length + 1)}`)).join(", ");
}
function face(tag, title, by, props = {}) {
  return el(tag, { className: `face ${title.length > LONG_TITLE ? "long" : ""}`, ...props }, el("h4", { textContent: title }), el("span", { className: "by", textContent: by }));
}
function away(name, tip, act) {
  const node = button("", act, "away");
  node.innerHTML = CROSS;
  node.ariaLabel = `Remove ${name} from this page. ${tip}`;
  node.dataset.tip = tip;
  return node;
}
function card(key, colour, className, ...parts) {
  const node = el("li", { className: `card ${className}` }, ...parts);
  node.dataset.key = key;
  node.style.setProperty("--back", `var(--${colour})`);
  node.style.setProperty("--text", `var(--on-${colour}, #121212)`);
  return node;
}

function jobCard(job, colour) {
  const title = titleOf(job), cover = face("div", title, "");
  /* The same words once more in the card's colours, uncovered from below: readable at every moment. */
  if (job.state === "running") cover.append(el("span", { className: "fill", ariaHidden: "true" }, el("b", { textContent: title })));
  const said = { waiting: "Waiting", running: "Reading", cancelled: "Stopped", failed: "Could not be read" }[job.state];
  const again = () => state.reader ? post(`api/jobs/${job.id}/again`, "", { "X-Reader": state.reader.id, "X-Model": state.reader.model }).then(poll) : complain("First choose who reads.");
  return card(job.id, colour, job.state, cover, el("p", { className: job.state === "failed" ? "doubt" : "", textContent: said }),
    job.state === "failed" && el("p", { className: "why", textContent: job.message.replace(/`([^`]+)`/g, "“$1”") }),
    !isOpenJob(job) && button("Try again", trying(again), "plain save"),
    job.state === "failed" && job.log && el("a", { className: "plain save", href: `api/jobs/${job.id}/log`, textContent: "Save the log" }),
    away(title, `${isOpenJob(job) ? "Stops it" : "Takes it off this page"}. The PDF stays where it is.`, trying(() => post(`api/jobs/${job.id}/${isOpenJob(job) ? "cancel" : "forget"}`).then(poll))));
}
function paperCard(paper, group, colour) {
  const doubts = doubtsOf(paper), isFresh = state.fresh.includes(paper.sha);
  const said = doubts.length ? `Look at page ${doubts.slice(0, 3).join(", ")}${doubts.length > 3 ? " and more" : ""}` : !group.is_saved ? "Not saved yet" : isFresh ? "Saved" : count(paper.pages, "page");
  const tip = group.is_saved ? `Only takes it off this page. The files stay in ${group.label}.` : "Not saved yet. Removing it throws the result away.";
  return card(paper.id, colour, "done", face("button", paper.title, paper.by, { type: "button", onclick: () => openPaper(paper, group) }),
    el("p", { className: doubts.length ? "doubt" : "", textContent: said }), away(paper.title, tip, trying(() => remove(paper, group))),
    !group.is_saved && button("Save in a folder", () => saveFrom(paper.id), "plain save"));
}
async function remove(paper, group) {
  await post(`api/papers/${paper.id}/remove`);
  await refresh();
  say(group.is_saved ? `Removed from this page only. The files are still in ${group.label}.` : "Thrown away, it was not saved yet.", trying(async () => { await post(`api/papers/${paper.id}/restore`); await refresh(); }));
  $("#toast button")?.focus();
}

/* "agy gemini-helium-low" is what the program calls it; people chose "Gemini Helium". */
function readerOf({ reader }) {
  const [, id, model] = reader.match(/^(\S+) (\S+)/) ?? [], found = (state.offers ?? []).find((offer) => offer.id === id)?.models.find((one) => one.id === model);
  return found ? `${found.base}${found.effort ? `, ${EFFORTS[found.effort].toLowerCase()} effort` : ""}` : reader;
}
function openPaper(paper, group) {
  const close = () => $("#paper").close(), job = state.jobs.find((one) => one.paper === paper.sha && one.state === "done" && !one.log), copyButton = button("Copy the text", () => copy(copyButton, async () => (await ask(`api/papers/${paper.id}/text`)).text()));
  const doubts = paper.checks.filter(isDoubt), others = paper.checks.filter((check) => !isDoubt(check));
  const counts = countsOf(paper), used = Object.keys(WORDS).filter((word) => counts.includes(word));
  openWindow("paper",
    el("h2", { id: "paper-title", textContent: paper.title }),
    el("p", { className: "by", textContent: [paper.by, count(paper.pages, "page")].filter(Boolean).join(", ") }),
    doubts.length > 0 && el("div", { className: "look" }, el("p", { textContent: doubts.length === 1 ? "Look at this place yourself before you rely on it:" : "Look at these places yourself before you rely on them:" }), el("ul", {}, ...doubts.map((check) => el("li", { textContent: check })))),
    counts && el("p", { textContent: `${counts}.` }), others.length > 0 && el("p", { className: "small", textContent: `Good to know: ${others.join("; ")}.` }),
    used.length > 0 && el("details", {}, el("summary", { textContent: "What these words mean" }), el("dl", {}, ...used.flatMap((word) => [el("dt", { textContent: word }), el("dd", { textContent: WORDS[word] })]))),
    el("p", { textContent: paper.reader === "none" ? "Read without an AI." : `Read by ${readerOf(paper)}.` }),
    el("p", { className: "where" }, ...(group.is_saved ? [el("b", { textContent: "Saved in " }), group.label] : [el("b", { textContent: "Not saved yet. " }), "Choose a folder and its files go there."])),
    el("div", { className: "end" }, group.is_saved ? button(SHOW, trying(async () => { await post(`api/papers/${paper.id}/show`); close(); }), "press") : button("Save in a folder", () => saveFrom(paper.id), "press"), copyButton,
      job && button("Run again with a log", trying(async () => { close(); await post(`api/jobs/${job.id}/again`, "", { "X-Log": "1" }); await poll(); })),
      button("Remove from this page", trying(async () => { close(); await remove(paper, group); }))),
    el("p", { className: "small", textContent: group.is_saved ? "Removing takes it off this page only. The files stay." : "It exists only in this app so far. Removing it now throws the result away." }));
}
/* From one paper: choose a folder, and end where it can be opened. All others that wait go along. */
function saveFrom(id) {
  const sha = paperOf((paper) => paper.id === id)?.paper.sha;
  $("#paper").close();
  chooseFolder((path) => settle(path, () => {
    change({ open: "papers" });
    const now = paperOf((paper, group) => paper.sha === sha && group.label === state.made.place);
    if (now) openPaper(now.paper, now.group);
  }));
}
const paperOf = (fits) => state.made.groups.flatMap((group) => group.papers.map((paper) => ({ paper, group }))).find(({ paper, group }) => fits(paper, group));

/* ---- All of them, by folder ---- */

function groupPart(name, about, actions, cards, className = "") {
  return el("section", { className: `group ${className}` }, el("div", { className: "head" }, el("h3", { textContent: name }), el("p", { textContent: about }), ...actions), cards.length > 0 && el("ul", {}, ...cards));
}
/* ---- How your AI uses them: reading whole papers, or looking up passages. It belongs to no setup, so it has a place of its own ---- */

const SEARCH_ASK = "Read 00-START-HERE.md first, and search the papers the way it describes.";
async function setSearch(isOn) {
  if (state.isSwitching) return;
  change({ isSwitching: true });
  try {
    await post(`api/search/${isOn ? "on" : "off"}`);
    await refresh();
    say(isOn ? "Your AI can search now." : "Search is off. Your papers did not change.");
  } catch (error) {
    complain(error.message);
  }
  change({ isSwitching: false });
}
/* What it is, for whom, and what it costs: the same words before it is turned on and in "Compare setups". */
const searchFacts = () => el("dl", {},
  el("dt", { textContent: "What it does" }), el("dd", { textContent: "Your AI looks up the passages it needs instead of reading whole papers. Used in folders with 20 or more papers." }),
  el("dt", { textContent: "For whom" }), el("dd", { textContent: "You ask through an AI that works in folders on this computer, such as Claude Code. It does nothing for files you upload to a chat." }),
  el("dt", { textContent: "You gain" }), el("dd", { textContent: "Drafts checked against 72 papers cost a third less with Haiku and a seventh less with Sonnet, with as many right answers." }),
  el("dt", { textContent: "It costs" }), el("dd", { textContent: "No money. But an AI can miss a passage that uses other words." }));
function offerSearch() {
  const close = () => $("#search").close();
  openWindow("search", el("h2", { id: "search-title", textContent: "Let your AI search?" }), searchFacts(),
    el("div", { className: "end" }, button("Turn it on", () => { close(); setSearch(true); }, "press"), button("Leave it off", close)));
}
function askingParts() {
  const isOn = state.made.has_search, copyButton = button("Copy the sentence", () => copy(copyButton, () => SEARCH_ASK));
  const flip = el("button", { type: "button", id: "switch", className: "switch", role: "switch", ariaChecked: String(isOn), ariaDisabled: String(state.isSwitching), onclick: () => (isOn ? setSearch(false) : offerSearch()) }, el("span", { textContent: state.isSwitching ? "Wait" : isOn ? "On" : "Off" }));
  flip.setAttribute("aria-labelledby", "asking-title");
  return [flip, el("div", {}, el("h2", { id: "asking-title", textContent: "Let your AI search your papers" }),
    isOn ? el("p", {}, "Used in folders with 20 or more papers. Begin your question with: ", el("q", { textContent: SEARCH_ASK }))
      : el("p", { textContent: "In folders with 20 or more papers it looks up passages instead of reading whole papers, and uses fewer tokens. For Claude Code and other AIs that work in folders on this computer." })), isOn && copyButton];
}
function libraryParts() {
  if (!hasPapers()) return [];
  const { made, jobs, find } = state, fits = (...words) => words.join(" ").toLowerCase().includes(find.toLowerCase());
  const total = made.groups.reduce((sum, group) => sum + group.papers.length, 0);
  let before = "";
  const next = (key) => { before = colourOf(key, before); return before; };
  const waiting = made.groups.find((group) => !group.is_saved);
  const added = [...jobs.filter((job) => job.state !== "done" && fits(job.name)).map((job) => jobCard(job, next(job.paper))), ...(waiting?.papers ?? []).filter((paper) => fits(paper.title, paper.by)).map((paper) => paperCard(paper, waiting, next(paper.sha)))];
  const folders = made.groups.filter((group) => group.is_saved).map((group) => {
    const cards = group.papers.filter((paper) => fits(paper.title, paper.by, paper.name)).map((paper) => paperCard(paper, group, next(paper.sha)));
    if (group.is_lost) return groupPart(group.name, `Not in ${group.label} any more. Was it moved or renamed?`, [button("Show where it is", trying(async () => { say("Choose the folder in the window that opened."); await post(`api/folders/${group.id}/find`); $("#toast").replaceChildren(); await refresh(); }), "press"), button("Take it off this page", trying(async () => { await post(`api/folders/${group.id}/forget`); await refresh(); }))], [], "lost");
    return cards.length > 0 && groupPart(group.name, group.label, [button("Open folder", trying(() => post(`api/folders/${group.id}/show`)))], cards);
  }).filter(Boolean);
  const search = el("input", { type: "search", id: "find", placeholder: "Find a paper", ariaLabel: "Find a paper", value: find, oninput: () => { const at = search.selectionStart; change({ find: search.value }); $("#find")?.setSelectionRange(at, at); } });
  return [el("div", { className: "title" }, el("h2", { textContent: "Your papers" }), (total >= FIND_FROM || find) && search),
    added.length > 0 && groupPart("Just added", made.place ? `Go to ${made.place} when they are read` : "Choose a folder above", [], added), ...folders,
    find && !added.length && !folders.length && el("p", { className: "none", textContent: "No paper with these words." })];
}
