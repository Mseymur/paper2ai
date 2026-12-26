/* The papers: going in, coming out. Uses what page.js defines, and starts the page. */
"use strict";

/* ---- Papers going in ---- */

let timesStopped = 0;

async function upload(files) {
  const offer = chosen(), before = timesStopped, problems = [];
  if (!files.length) return;
  if (!isUsable(offer)) return complain("First finish the steps for the AI you chose, or let nobody read the figures.");
  complain("");
  remember(offer);
  $("settings").open = false;
  const headers = { ...choice(), "X-Figures": $("figures").checked ? "1" : "0", "X-Log": $("log").checked ? "1" : "0" };    // for all of them, also if the choice changes meanwhile
  for (const file of files) {
    if (timesStopped !== before) break;
    try {
      await ask("api/jobs", { method: "POST", body: file, headers: { ...headers, "X-Name": encodeURIComponent(file.name) } });
    } catch (error) {
      problems.push(`${file.name}: ${error.message}`);
    }
    poll();
  }
  if (problems.length) complain([...problems.slice(0, MAX_PROBLEMS), ...(problems.length > MAX_PROBLEMS ? [`And ${problems.length - MAX_PROBLEMS} more.`] : [])].join("\n"));
}

const papersOf = (files) => files.filter((file) => /^[^.].*\.pdf$/i.test(file.name)).sort((a, b) => a.name.localeCompare(b.name));

/* All files of a dropped folder, also those in folders inside it. The browser gives a folder's entries in portions. */
async function filesIn(entry) {
  if (entry.isFile) return [await new Promise((resolve, reject) => entry.file(resolve, reject))];
  const reader = entry.createReader();
  const portion = () => new Promise((resolve, reject) => reader.readEntries(resolve, reject));
  let entries = [];
  for (let more = await portion(); more.length; more = await portion()) entries = [...entries, ...more];
  return (await Promise.all(entries.map(filesIn))).flat();
}

function addPapers(files) {
  const papers = papersOf(files);
  if (papers.length) upload(papers);
  else complain("There is no PDF file in this folder.");
}

function drop({ items, files }) {
  const entries = [...items].map((item) => item.webkitGetAsEntry?.()).filter(Boolean);
  if (!entries.some((entry) => entry.isDirectory)) return upload([...files]);
  return Promise.all(entries.map(filesIn)).then((found) => addPapers(found.flat()), (error) => complain(`The folder could not be read: ${error.message}`));
}

/* ---- Papers coming out ---- */

let nextPoll;

/* Safari copies only what is asked for at the click itself, so the clipboard gets the promise and not the text. */
async function copy(button, text) {
  try {
    const words = Promise.resolve(text()).then((value) => new Blob([value], { type: "text/plain" }));
    if (window.ClipboardItem) await navigator.clipboard.write([new ClipboardItem({ "text/plain": words })]);
    else await navigator.clipboard.writeText(await (await words).text());
    flash(button, "Copied");
  } catch {
    flash(button, "Not copied");
    complain("Your browser did not allow copying. Allow it in the browser, or use “Save with images” and open the .md file.");
  }
}

const change = (job, action, headers) => ask(`api/jobs/${job.id}/${action}`, { method: "POST", headers: { ...OURS, ...headers } }).then(poll, (error) => complain(error.message));

function rowFor(job) {
  const known = document.querySelector(`[data-id="${job.id}"]`);
  if (known) return known;
  const row = $("row").content.firstElementChild.cloneNode(true), at = (name) => row.querySelector(`.${name}`);
  row.dataset.id = job.id;
  at("name").textContent = job.name;
  row.querySelector("progress").setAttribute("aria-label", job.name);
  at("zip").href = `api/jobs/${job.id}/zip`;
  at("copy").onclick = () => copy(at("copy"), async () => (await ask(`api/jobs/${job.id}/text`)).text());
  // "Try again" takes the reader and model chosen now; a run with a log repeats the same ones.
  at("again").onclick = () => isUsable(chosen()) ? change(job, "again", choice()) : complain("First finish the steps for the AI you chose.");
  at("logged").onclick = () => change(job, "again", { "X-Log": "1" });
  at("cancel").onclick = () => { at("cancel").disabled = true; at("cancel").textContent = "Stopping"; change(job, "cancel"); };
  $("jobs").append(row);
  return row;
}

/* "agy gemini-helium-low" is what the program calls it; people chose "Google" and "Gemini Helium (Low)". */
function withNames(message, id) {
  const offer = offers.find(({ id: app, models }) => message.startsWith(`Read by ${app} ${id}`) && models.some((model) => model.id === id));
  return offer ? message.replace(`${offer.id} ${id}`, `${offer.name.split(" (")[0]}, ${modelName(offer, id)}`) : message;
}

function show(job) {
  const row = rowFor(job), at = (name) => row.querySelector(`.${name}`), now = JSON.stringify(job);
  if (row.dataset.shown === now) return;
  row.dataset.shown = now;
  const isDone = job.state === "done", hasFailed = job.state === "failed";
  if (row.className !== job.state) {
    if (row.className) $("news").textContent = `${job.name}: ${STATES[job.state]}`;
    row.className = job.state;
    Object.assign(at("cancel"), { disabled: false, textContent: "Cancel" });
  }
  const lines = isDone ? job.message.split("\n") : [], checks = lines.filter((text) => text.startsWith("  check "));
  put(at("state"), job.state === "running" ? `${job.percent}%` : STATES[job.state]);
  put(at("message"), job.state === "waiting" || job.state === "cancelled" ? ""
    : job.message === "Starting" ? "Starting. The very first time, this downloads a model (137 MB)."
    : isDone ? withNames(lines.filter((text) => !checks.includes(text)).join("\n"), job.model) : job.message.replace(/`([^`]+)`/g, "“$1”"));
  at("look").hidden = !checks.length;
  at("look").open = checks.length <= MAX_OPEN_CHECKS;
  at("look").firstElementChild.textContent = checks.length === 1 ? "Look at this place before you rely on it" : `Look at these ${checks.length} places before you rely on them`;
  at("look").lastElementChild.replaceChildren(...checks.map((text) => element("li", text.replace("  check ", ""))));
  row.querySelector("progress").value = job.percent;
  row.querySelector("progress").hidden = job.state !== "running";
  at("cancel").hidden = !isOpen(job);
  at("again").hidden = !hasFailed && job.state !== "cancelled";
  at("copy").hidden = !isDone;
  at("zip").hidden = !isDone && !(hasFailed && job.log);
  put(at("zip"), hasFailed ? "Save the log" : job.log ? "Save with images and log" : "Save with images");
  at("logged").hidden = isOpen(job) || job.log || job.state === "cancelled";
}

let failedBefore = 0;

function showPapers(jobs) {
  jobs.forEach(show);
  const count = (state) => jobs.filter((job) => job.state === state).length;
  const done = count("done"), failed = count("failed");
  if (failed > failedBefore && offers.length) checkReaders();               // perhaps the AI is signed out now, and the settings can say so
  failedBefore = failed;
  put($("count"), `${done} of ${jobs.length} done${failed ? `, ${failed} could not be converted` : ""}`);
  $("count").hidden = jobs.length < 2;
  $("all").hidden = done < 2;
  $("rest").hidden = jobs.filter(isOpen).length < 2;
  $("ask").hidden = !done;
  $("empty").hidden = jobs.length > 0;
  $("keep").hidden = !done;
  $("words").hidden = !jobs.some((job) => job.state === "done" && job.message.startsWith("Read by"));
  $("jobs").classList.toggle("many", done > 1);
  $("desk").classList.toggle("some", jobs.length > 0);
  showReading(jobs.find((job) => job.state === "running"));
  showTitle($("sheet").classList.contains("over"));
}

async function poll() {
  try {
    const jobs = await (await ask("api/jobs")).json();
    showPapers(jobs);
    clearTimeout(nextPoll);
    if (jobs.some(isOpen)) nextPoll = setTimeout(poll, POLL_MS);
  } catch (error) {
    complain(error.message);
  }
}

/* The last ones first, so that none of them starts while the others are cancelled. */
function cancelRest() {
  timesStopped += 1;
  [...document.querySelectorAll("#jobs :is(.waiting, .running) .cancel")].reverse().forEach((button) => button.click());
}

/* ---- Start ---- */

$("model").onchange = () => { remember(chosen()); $("trial").hidden = true; };
$("signin").onclick = signIn;
$("check").onclick = checkAgain;
$("try").onclick = tryIt;
$("rest").onclick = cancelRest;
$("settings").ontoggle = showFold;
$("figures").onchange = () => { explain(chosen()); drawBoxes(); };
$("files").onchange = (event) => { upload([...event.target.files]); event.target.value = ""; };
$("folder").onchange = (event) => { addPapers([...event.target.files]); event.target.value = ""; };
for (const button of document.querySelectorAll(".job button")) button.onclick = () => copy(button, () => button.parentElement.querySelector("blockquote").textContent);
document.addEventListener("dragover", (event) => { event.preventDefault(); showTitle(true); });
document.addEventListener("dragleave", (event) => { if (!event.relatedTarget) showTitle(); });
document.addEventListener("drop", (event) => { event.preventDefault(); showTitle(); drop(event.dataTransfer); });
for (const node of document.querySelectorAll(".print h2, caption")) print(node);
showTitle();
poll();
checkReaders();
