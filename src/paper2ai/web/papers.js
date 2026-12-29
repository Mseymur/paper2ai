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
const running = () => state.jobs.filter((job) => job.state === "running");
/* The papers added since nothing was left to do. One that was stopped does not count. */
function batchOf() {
  const jobs = state.jobs.filter((job) => state.batch.includes(job.id) && job.state !== "cancelled"), left = jobs.filter(isOpenJob).length;
  return { total: jobs.length, done: jobs.length - left, left };
}
const hasFinished = () => state.made.groups.some((group) => !group.is_saved);
const hasPapers = () => state.made.groups.length > 0 || state.jobs.some((job) => job.state !== "done");
const many = (word) => ({ "picture of text": "pictures of text", "unknown symbols": "unknown symbols", "hidden text": "hidden texts" })[word] ?? `${word}s`;
const count = (n, word) => `${n} ${n === 1 ? word : many(word)}`;

/* ---- Going in ---- */

const NO_READER = "First choose an AI in the first box, or “No AI at all”.";
/* What is chosen now, as it is sent with each paper, also when one is tried again. */
function choices() {
  const { reader, hasFigures, hasLog } = state, flag = (isOn) => (isOn ? "1" : "0");
  return { "X-Reader": reader.id, "X-Model": reader.model, "X-Figures": flag(hasFigures), "X-Log": flag(hasLog), "X-Cheaper": flag(isSaving()) };
}
let timesStopped = 0;
async function upload(files) {
  const before = timesStopped, problems = [];
  if (!files.length) return;
  if (!state.reader) return complain(NO_READER);
  complain("");
  const headers = choices();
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
    const open = jobs.filter(isOpenJob).map((job) => job.id), wasBusy = openJobs().length > 0;
    change({ jobs, batch: open.length ? [...new Set([...(wasBusy ? state.batch : []), ...open])] : state.batch });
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
  const now = running(), { total, done } = batchOf(), bar = $("#papers progress"), doing = $("#doing");
  if (bar) bar.value = (100 * done + now.reduce((sum, job) => sum + job.percent, 0)) / Math.max(total, 1);
  const lines = now.map((job) => [titleOf(job), job.message.match(/page \d+/i)?.[0].toLowerCase() ?? (job.percent === 100 ? "saving" : "starting")]);
  if (doing && doing.dataset.said !== String(lines)) {
    doing.dataset.said = String(lines);
    const isStart = now.length > 0 && now.every((job) => job.message === "Starting");
    doing.replaceChildren(...lines.map(([title, at]) => el("li", {}, el("b", { textContent: title }), el("span", { textContent: at }))),
      ...(isStart ? [el("li", { textContent: "The very first time, a model that finds tables and figures is downloaded (137 MB)." })] : []));
  }
  for (const job of now) $(`[data-key="${job.id}"]`)?.style.setProperty("--left", `${100 - job.percent}%`);
}

/* ---- One paper ---- */

const titleOf = (job) => job.name.replace(/\.pdf$/i, "");
const colourOf = (key, before) => { const at = parseInt(key.slice(0, 6), 16) % COLOURS.length; return COLOURS[at] === before ? COLOURS[(at + 1) % COLOURS.length] : COLOURS[at]; };
/* Without an AI every table and figure counts as "failed" in the report. That was chosen, so it is no doubt: `withoutAi` says what it means. */
const isChosen = (check) => /, no AI was used/.test(check);
const isDoubt = (check) => /^page \d+: .*? (doubtful|failed),/.test(check) && !isChosen(check);
const doubtsOf = (paper) => [...new Set(paper.checks.filter(isDoubt).map((check) => check.match(/^page (\d+)/)[1]))];

function countsOf(paper) {
  return KINDS.flatMap((kind) => Object.entries(paper.counts).filter(([name]) => name.startsWith(`${kind} `)).map(([name, n]) => `${count(n, kind)} ${name.slice(kind.length + 1)}`)).join(", ");
}
function withoutAi(paper) {
  const sums = KINDS.map((kind) => [kind, Object.entries(paper.counts).filter(([name]) => name.startsWith(`${kind} `)).reduce((sum, [, n]) => sum + n, 0)]).filter(([kind, n]) => n && kind !== "hidden text");
  const tables = sums.find(([kind]) => kind === "table")?.[1], others = sums.filter(([kind]) => kind !== "table").map(([kind, n]) => count(n, kind));
  return ["Converted without an AI.", tables && `${count(tables, "table")} lined up as printed, not checked.`, others.length && `${others.join(", ")}: only the text that the PDF holds.`].filter(Boolean).join(" ");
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
  const said = { waiting: "Waiting", running: "Converting", cancelled: "Stopped", failed: "Not converted" }[job.state];
  const again = () => (state.reader ? post(`api/jobs/${job.id}/again`, "", choices()).then(poll) : complain(NO_READER));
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

/* "agy gemini-helium-low" is what the program calls it; people chose "Gemini Helium". In save mode two of them, ", then " between. */
function readerOf({ reader }) {
  return reader.split(", then ").map((one) => {
    const [, id, model] = one.match(/^(\S+) (\S+)/) ?? [], found = (state.offers ?? []).find((offer) => offer.id === id)?.models.find((other) => other.id === model);
    const [name, effort] = found ? [found.base, found.effort] : spelled(model ?? one);
    return `${name}${EFFORTS[effort] ? ` (${EFFORTS[effort].toLowerCase()} effort)` : ""}`;
  }).join(" and ");
}
/* A model that is not on the list any more: "claude-haiku-5-5:low" is Claude Haiku 5.5, low effort. */
function spelled(model) {
  const [name, effort] = model.split(":"), parts = name.split("-");
  return [`${parts.filter((part) => /\D/.test(part)).map((part) => part[0].toUpperCase() + part.slice(1)).join(" ")} ${parts.filter((part) => part && !/\D/.test(part)).join(".")}`.trim(), effort];
}
function openPaper(paper, group) {
  const close = () => $("#paper").close(), job = state.jobs.find((one) => one.paper === paper.sha && one.state === "done" && !one.log), copyButton = button("Copy the text", () => copy(copyButton, async () => (await ask(`api/papers/${paper.id}/text`)).text()));
  const doubts = paper.checks.filter(isDoubt), others = paper.checks.filter((check) => !isDoubt(check) && !isChosen(check));
  const isPlain = paper.reader === "none", counts = isPlain ? "" : countsOf(paper), used = Object.keys(WORDS).filter((word) => counts.includes(word));
  openWindow("paper",
    el("h2", { id: "paper-title", textContent: paper.title }),
    el("p", { className: "by", textContent: [paper.by, count(paper.pages, "page")].filter(Boolean).join(", ") }),
    doubts.length > 0 && el("div", { className: "look" }, el("p", { textContent: doubts.length === 1 ? "Look at this place yourself before you rely on it:" : "Look at these places yourself before you rely on them:" }), el("ul", {}, ...doubts.map((check) => el("li", { textContent: check })))),
    counts && el("p", { textContent: `${counts}.` }), others.length > 0 && el("p", { className: "small", textContent: `Good to know: ${others.join("; ")}.` }),
    used.length > 0 && el("details", {}, el("summary", { textContent: "What these words mean" }), el("dl", {}, ...used.flatMap((word) => [el("dt", { textContent: word }), el("dd", { textContent: WORDS[word] })]))),
    el("p", { textContent: isPlain ? withoutAi(paper) : `Converted by ${readerOf(paper)}.` }),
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
/* ---- Search: for the AI you ask later, not for converting. It belongs to no setup, so it has a place of its own ---- */

async function setSearch(isOn) {
  if (state.isSwitching) return;
  change({ isSwitching: true });
  try {
    await post(`api/search/${isOn ? "on" : "off"}`);
    await refresh();
    say(isOn ? "Search is on. It is used in folders with 20 or more papers." : "Search is off. Your papers did not change.");
  } catch (error) {
    complain(error.message);
  }
  change({ isSwitching: false });
}
/* Numbers of evaluation/RESULTS.md, 29 December 2026. */
const SEARCHED = [["", "Tokens", "Price", "Right, of 190"], ["Haiku, reading files", "408,000", "$0.018", "188"], ["Haiku, with search", "157,000", "$0.012", "188"], ["Sonnet, reading files", "276,000", "$0.31", "187"], ["Sonnet, with search", "211,000", "$0.27", "187"]];
function openSearch() {
  const [head, ...rows] = SEARCHED;
  openWindow("search", el("h2", { id: "search-title", textContent: "What search does" }),
    el("p", { textContent: "In a folder with 20 or more papers, your AI looks up the passages it needs instead of reading whole files. With fewer papers this saves nothing, so it is not used." }),
    el("p", { textContent: "It works with an AI that can run commands on this computer, such as Claude Code or Codex. For files you upload to a chat it does nothing." }),
    el("div", { className: "scroll" }, el("table", {}, el("caption", { textContent: "Asking an AI to check a draft against 72 papers, for each of 39 drafts" }),
      el("thead", {}, el("tr", {}, ...head.map((cell) => el(cell ? "th" : "td", { textContent: cell, scope: "col" })))),
      el("tbody", {}, ...rows.map(([name, ...cells]) => el("tr", {}, el("th", { textContent: name, scope: "row" }), ...cells.map((cell) => el("td", { textContent: cell }))))))),
    el("p", { textContent: "Prices are list prices. The risk: an AI can overlook a passage that uses other words than the question." }));
}
function askingParts() {
  const isOn = state.made.has_search;
  const flip = el("button", { type: "button", id: "switch", className: "switch", role: "switch", ariaChecked: String(isOn), ariaDisabled: String(state.isSwitching), onclick: () => setSearch(!isOn) }, el("span", { textContent: state.isSwitching ? "Wait" : isOn ? "On" : "Off" }));
  flip.setAttribute("aria-labelledby", "asking-title");
  return [flip, el("div", {}, el("h2", { id: "asking-title", textContent: "Search in large folders" }),
    el("p", { textContent: isOn ? "From 20 papers on, your AI looks up passages instead of reading whole files. This works by itself." : "Your AI reads whole files, also in folders with 20 or more papers. That takes more tokens." })),
  button("What it does", openSearch)];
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
    added.length > 0 && groupPart("Just added", made.place ? `Saved in ${made.place} when they are converted` : "Choose a folder above", [], added), ...folders,
    find && !added.length && !folders.length && el("p", { className: "none", textContent: "No paper with these words." })];
}
