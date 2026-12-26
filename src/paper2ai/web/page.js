"use strict";
const $ = (id) => document.getElementById(id);
const OURS = { "X-Paper2AI": "1" };
const STATES = { waiting: "Waiting", running: "Converting", done: "Done", failed: "Could not convert", cancelled: "Cancelled" };
const POLL_MS = 700;
const FLASH_MS = 2000;
const SIGN_IN_MS = 2000;
const SIGN_IN_TRIES = 90;
const MAX_PROBLEMS = 5;
const MAX_OPEN_CHECKS = 3;
const isOpen = (job) => job.state === "waiting" || job.state === "running";

/* ---- Small helpers ---- */

function complain(message) {
  $("problem").textContent = message;
  $("problem").hidden = !message;
}

async function ask(path, options) {
  let reply;
  try {
    reply = await fetch(path, options);
  } catch {
    throw new Error("The program is not running any more. Start it again in the terminal.");
  }
  if (!reply.ok) throw new Error((await reply.json()).error);
  return reply;
}

function put(node, text) {
  if (node.textContent !== text) node.textContent = text;
}

/* What was pressed answers in its own place, then goes back. */
function flash(button, text) {
  button.dataset.label ??= button.textContent;
  button.textContent = text;
  $("news").textContent = text;
  setTimeout(() => { button.textContent = button.dataset.label; }, FLASH_MS);
}

function element(tag, text, href) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (href) Object.assign(node, { href, target: "_blank", rel: "noreferrer" });
  return node;
}

function line(...parts) {
  const node = element("p", "");
  node.append(...parts);
  return node;
}

/* ---- The sheet: its words get a box as far as the paper is read ---- */

let percentRead = 0;

function print(node, text = node.textContent) {
  if (node.textContent === text && node.firstElementChild) return;
  const words = text.split(" ").map((word) => Object.assign(element("span", word), { className: "word" }));
  node.replaceChildren(...words.flatMap((word) => [" ", word]).slice(1));
}

function drawBoxes() {
  const words = [...$("sheet").querySelectorAll(".word")].filter((word) => word.offsetParent);    // those on show
  const end = Math.ceil(words.length * percentRead / 100);
  const start = words.filter((word) => word.classList.contains("read")).length;
  words.forEach((word, i) => {
    word.style.setProperty("--turn", Math.max(0, i - start));
    word.classList.toggle("read", i < end);
  });
}

function showReading(job) {
  percentRead = job?.percent ?? 0;
  const page = job?.message.match(/page (\d+)/i)?.[1];
  put($("now"), job ? `Reading ${job.name}` : "One PDF, several, or a whole folder");
  put($("page"), page ? `page ${page}` : "");
  $("page").hidden = !page;
  drawBoxes();
}

function showTitle(isOver = false) {
  const offer = chosen();
  const isMore = $("jobs").childElementCount > 0;
  print($("title"), offer === LOOKING ? "Looking for AIs on this computer"
    : offer.state === "signed out" ? "Sign in first, then drop your papers"
    : !isUsable(offer) ? "Finish the setup first, then drop your papers"
    : isOver ? "Let go to convert them"
    : isMore ? "Drop more papers here" : "Drop your papers here");
  $("sheet").classList.toggle("over", isOver && isUsable(offer));
  drawBoxes();
}

/* ---- Who reads ---- */

const LOOKING = { id: "", name: "", state: "looking", models: [] };
const LOCAL = { id: "local", name: "A model on this computer (free and private, but slower)", state: "not set up", models: [] };
const NOBODY = { id: "none", name: "Nobody, stay private (tables as printed, figures as pictures)", state: "ready", models: [] };
const NEEDS = { "signed out": "not signed in", ready: "no model" };
const detail = $("detail");
let offers = [];

const chosen = () => offers.find((offer) => offer.id === document.querySelector("[name=reader]:checked")?.value) ?? LOOKING;
const isHere = (offer) => offer.id.startsWith("http");
const isUsable = (offer) => offer.state === "ready" && (offer.id === "none" || offer.models.length > 0);
const modelName = (offer, id) => offer.models.find((model) => model.id === id)?.name.split(": ")[0];    // "Claude Haiku, low effort: cheapest"
const choice = () => ({ ...OURS, "X-Reader": chosen().id, "X-Model": chosen().models.length ? $("model").value : "" });

function remember(offer) {
  localStorage.setItem("reader", offer.id);
  if (offer.models.length) localStorage.setItem(`model ${offer.id}`, $("model").value);
}

/* What still has to happen before this AI can read, in the order to do it. */
function nextSteps(offer) {
  if (offer.id === "local") return [$("local-steps").content.cloneNode(true)];
  if (offer.state === "not installed") {
    return [line("This app is not on your computer. ", element("a", "Get it from its maker", offer.page), ", then press “Check again”.")];
  }
  if (offer.state === "signed out") {
    return [line("You are not signed in. “Sign in” opens the company’s own page; this program never sees your password. If nothing opens, run ", element("code", offer.command), " in a terminal.")];
  }
  if (isHere(offer) && !offer.models.length) {
    return [line(`It runs, but none of its models can see pictures (${offer.blind} found). In Ollama, run `, element("code", "ollama pull qwen3-vl:8b"), ", then press “Check again”.")];
  }
  if (offer.id !== "none" && !offer.models.length) return [line("The app did not list its models. Update it, then press “Check again”.")];
  if (offer.recommended && !offer.models.some((model) => model.id === offer.recommended)) {
    return [line("The model we recommend is no longer offered. Pick another and try it on a test table.")];
  }
  return [];
}

function explain(offer) {
  const isNobody = offer.id === "none";
  const isDescribed = !isNobody && $("figures").checked;
  print($("privacy"), isNobody
    ? "Nothing leaves this computer. The text is exact, tables are lined up as printed, and figures stay images."
    : isHere(offer) || offer.id === "local"
      ? "Nothing leaves this computer."
      : `Pictures of tables, ${isDescribed ? "figures, " : ""}formulas, scanned pages and paragraphs with symbols the PDF cannot name, with their text, go to ${offer.name}.${isDescribed ? " With a figure go the title, the abstract and the sentences about it." : ""} The rest stays on this computer.`);
  const kinds = {
    Text: "copied from the PDF letter by letter",
    Tables: isNobody ? "lined up as printed" : "read by the AI, then compared with the printed words",
    Figures: isDescribed ? "described, with a ~ before estimates" : "stay pictures",
    Formulas: isNobody ? "stay as they are in the PDF" : "written out by the AI",
    Pages: "marked with the printed number, if there is one",
  };
  $("kinds").replaceChildren(...Object.entries(kinds).map(([kind, how]) => {
    const row = element("tr", "");
    row.append(Object.assign(element("th", kind), { scope: "row" }), element("td", how));
    [...row.children].forEach((cell) => print(cell));
    return row;
  }));
}

function showFold() {
  const offer = chosen(), [name] = offer.name.split(" (");
  const model = modelName(offer, $("model").value);
  const extras = (offer.id === "none" || $("figures").checked ? "" : " Figures stay pictures.") + ($("log").checked ? " A log is kept." : "");
  put($("chosen"), $("settings").open || offer === LOOKING ? "Who reads tables and figures"
    : !isUsable(offer) ? `${name} is not ready yet.`
    : (offer.id === "none" ? "Nobody reads tables and figures." : `${name} reads tables and figures, with ${model}.`) + extras);
}

function showChoice() {
  const offer = chosen(), title = (model) => model.id === offer.recommended ? `${model.name} (recommended)` : model.name;
  document.querySelector(".reader:has(input:checked)")?.append(detail);
  detail.hidden = offer.id === "none";
  $("model").replaceChildren(...offer.models.map((model) => new Option(title(model), model.id)));
  const last = localStorage.getItem(`model ${offer.id}`);
  if (offer.models.some((model) => model.id === last)) $("model").value = last;
  $("models").hidden = !offer.models.length;
  $("help").replaceChildren(...nextSteps(offer));
  $("help").hidden = !$("help").childNodes.length;
  $("signin").hidden = offer.state !== "signed out";
  $("check").hidden = isUsable(offer);
  $("try").hidden = !isUsable(offer) || offer.id === "none";
  $("trial").hidden = true;
  $("figures").disabled = offer.id === "none";
  $("files").disabled = $("folder").disabled = !isUsable(offer);
  $("sheet").classList.toggle("off", !isUsable(offer));
  if (!isUsable(offer)) $("settings").open = true;
  showFold();
  explain(offer);
  showTitle();
}

function readerRow(offer) {
  const row = $("reader").content.firstElementChild.cloneNode(true);
  const [name, who = ""] = offer.name.replace(/\)$/, "").split(" (");
  row.querySelector("strong").textContent = name;
  row.querySelector(".who").textContent = who;
  row.querySelector(".need").textContent = isUsable(offer) ? "" : NEEDS[offer.state] ?? offer.state;
  row.querySelector("input").value = offer.id;
  row.querySelector("input").onchange = () => { localStorage.setItem("reader", offer.id); showChoice(); };
  return row;
}

/* The one chosen before. A model on this computer that is not running now must never turn into a company's AI. */
function startWith(wanted) {
  const wasHere = wanted === "local" || wanted?.startsWith("http");
  const same = offers.find((offer) => offer.id === wanted) ?? offers.find((offer) => wasHere && (isHere(offer) || offer.id === "local"));
  const start = same ?? offers.find(isUsable);
  return start.id === "none" && !wanted ? offers[0] : start;
}

async function findReaders() {
  const found = await (await ask("api/readers")).json();
  const isFirst = !offers.length;
  const wanted = isFirst ? localStorage.getItem("reader") : chosen().id;    // after the wait: the choice may have changed
  const next = [...found, ...(found.some(isHere) ? [] : [LOCAL]), NOBODY];
  if (JSON.stringify(next) === JSON.stringify(offers)) return false;       // rows stay, and with them the keyboard's place
  offers = next;
  const start = startWith(wanted), hadFocus = $("readers").contains(document.activeElement);
  $("readers").replaceChildren(...offers.map(readerRow));
  const radio = [...document.getElementsByName("reader")].find((input) => input.value === start.id);
  radio.checked = true;
  if (isFirst) $("settings").open = !wanted;
  showChoice();
  if (hadFocus) radio.focus();
  for (const row of $("jobs").children) row.dataset.shown = "";             // they can name their reader now
  poll();
  return true;
}

const checkReaders = () => findReaders().catch((error) => complain(error.message));
const checkAgain = async () => await checkReaders() === false && flash($("check"), "Nothing new yet");

async function signIn() {
  const offer = chosen();
  $("signin").disabled = true;
  try {
    await ask(`api/readers/${offer.id}/sign-in`, { method: "POST", headers: OURS });
    for (let i = 0; i < SIGN_IN_TRIES && chosen().id === offer.id && chosen().state === "signed out"; i++) {
      $("signin").textContent = "Waiting for you to sign in";
      await new Promise((resolve) => setTimeout(resolve, SIGN_IN_MS));
      await findReaders();
    }
  } catch (error) {
    complain(error.message);
  }
  $("signin").disabled = false;
  $("signin").textContent = "Sign in";
}

async function tryIt() {
  const button = $("try"), report = (state, message) => { $("trial").className = state; $("trial").textContent = message; };
  button.disabled = true;
  $("trial").hidden = false;
  report("", "Reading a made-up table");
  try {
    const result = await (await ask("api/try", { method: "POST", headers: choice() })).json();
    report(result.state, result.message);
  } catch (error) {
    report("failed", error.message);
  }
  button.disabled = false;
}
