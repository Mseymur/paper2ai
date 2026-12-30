/* Below the papers: before the first one a real example, later the questions to ask, and what to tell an AI agent. Starts the page. */
"use strict";
const ASKS = [
  ["Review a paper", "Compare every number in the abstract and the conclusion with the tables. List each one that differs or that no table supports, with the page."],
  ["Write with sources", "Here is a paragraph of my text. Check every claim in it against the papers it cites, and give the sentence or table row and the page."],
  ["Analyse many papers", "Which of these studies measured cognitive load, with how many participants, and what did they find? Make a table and name paper and printed page for every value."],
];
const LINES = ["<!-- page 8, printed 2124 -->", "| Granola bars | High | Experimental group | 22 |", "| Granola bars | High | Control group | 9 |", "| Granola bars | Low | Experimental group | 3 |", "| Granola bars | Low | Control group | 16 |", "…", "As for the factors that affected participants’ choices, the quantity of the product in the package was considered more important (U = 202.5, p = 0.03) for participants in the control group …"];
const QUESTION = "For which product attribute did the AR group and the control group differ in importance?";
const TELL = `Use paper2ai to turn my PDFs into files you can read. Follow https://github.com/Mseymur/paper2ai/blob/main/docs/FOR-AI-AGENTS.md

Ask me first who may see the tables and figures, where the PDFs are, and where the results should go. Then convert them, and give the printed page for everything you quote.`;

function example() {
  return [
    el("h2", { textContent: "What comes out of a paper" }),
    el("div", { className: "three" },
      el("section", {}, el("h3", { textContent: "The printed page" }), el("div", { className: "print" }, el("img", { src: "example-table.webp", alt: "A table of the printed page 2124", width: 914, height: 355 }), el("img", { src: "example-text.webp", alt: "A paragraph of the same page", width: 590, height: 176 }))),
      el("section", {}, el("h3", { textContent: "The file your AI reads" }), el("pre", { textContent: LINES.join("\n") })),
      el("section", { className: "answer" }, el("h3", { textContent: QUESTION }), el("p", {}, "The attribute was the quantity of the product in the package: the control group rated it more important (mean rank 29.90) than the AR group (mean rank 21.10). ", el("b", { textContent: "Cite p. 2124." })))),
    el("p", { className: "credit" }, link("Pini et al. 2023", "https://doi.org/10.1007/s10055-023-00792-1"), ", ", link("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"), ", cropped. The answer was given by Claude Haiku 5.5 from the converted file, and is shortened."),
  ];
}
function questions() {
  return [
    el("h2", { textContent: "Now ask your AI" }),
    el("p", { className: "lead", textContent: "Open the folder in Claude Code or Codex. From two papers on it holds a guide that they read by themselves; tell any other AI to read 00-START-HERE.md first. Or upload a single file to a chat. Then ask, for example:" }),
    el("div", { className: "three" }, ...ASKS.map(([name, words]) => { const node = button("Copy the question", () => copy(node, () => words)); return el("section", {}, el("h3", { textContent: name }), el("p", { textContent: words }), node); })),
    el("p", { className: "credit", textContent: "Before you rely on an answer, look it up on the page the AI names." }),
  ];
}
function agentParts() {
  const node = button("Copy for my AI", () => copy(node, () => TELL), "press");
  return [
    el("div", {}, el("h2", { id: "agents-title", textContent: "Or let your AI do it" }),
      el("p", { textContent: "An AI agent such as Claude Code does not need this page. Give it this text: it installs paper2ai, asks you what it needs to know, and converts your papers." }),
      el("p", { textContent: "The papers it converts are listed on this page too." }), el("div", { className: "row" }, node)),
    el("pre", { textContent: TELL }),
  ];
}

/* ---- Without a terminal ---- */

$("#make-icon").onclick = trying(async () => { const { label } = await post("api/icon"); say(`The icon is in ${label}. Double-click it to open paper2ai, without a terminal.`); });
async function quit() {
  const left = openJobs().length;
  if (left && !window.confirm(`${count(left, "paper")} not finished yet. Quit anyway? You can add them again later; what was read is kept.`)) return;
  await post("api/quit");
  clearInterval(looking);
  clearTimeout(nextPoll);
  window.removeEventListener("focus", lookAgain);
  document.body.replaceChildren(el("main", { className: "closed" }, el("h1", { textContent: "paper2ai is closed" }), el("p", { textContent: "Your papers are saved. You can close this tab. To open paper2ai again, double-click its icon or run “paper2ai app”." })));
}
$("#quit").onclick = trying(quit);

/* ---- Start ---- */

$("#to-agents").onclick = (event) => { event.preventDefault(); $("#agents").scrollIntoView(); $("#agents").focus({ preventScroll: true }); };
document.addEventListener("dragover", (event) => { event.preventDefault(); if (state.reader) document.body.classList.add("over"); });
document.addEventListener("dragleave", (event) => { if (!event.relatedTarget) document.body.classList.remove("over"); });
document.addEventListener("drop", (event) => { event.preventDefault(); document.body.classList.remove("over"); drop(event.dataTransfer); });
const lookAgain = () => { if (!document.hidden && !state.isMoving) refresh().catch(() => null); };
window.addEventListener("focus", lookAgain);
const looking = setInterval(lookAgain, LOOK_AGAIN_MS);

change({ open: state.reader ? "papers" : "reader" });
trying(async () => {
  await Promise.all([refresh(), poll()]);
  if (state.reader && needsPlace()) change({ open: "place" });
})();
trying(findReaders)();
