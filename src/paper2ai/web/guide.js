/* Two setups for converting, compared line by line. The AI that is asked later is another matter: see search in papers.js.
   The numbers are those of evaluation/RESULTS.md, 29 December 2026. */
"use strict";
const SETUPS = [
  { id: "best", need: "Standard", isCheaper: false, rows: [
    ["AI", "Claude Sonnet reads everything."],
    ["Correct in the file", "209 of 209 facts in tables, 315 of 319 in figures."],
    ["Tokens a paper", "276,000 to 335,000"],
    ["Price a paper", "$0.57 to $0.80"],
    ["Choose it", "To be on the safe side. Most of our tests used it."]] },
  { id: "cheap", need: "Save mode", isCheaper: true, rows: [
    ["AI", "Claude Haiku reads tables and formulas. Sonnet reads the figures and what our check doubts."],
    ["Correct in the file", "209 of 209 facts in tables, 315 of 319 in figures."],
    ["Tokens a paper", "Sonnet 112,000 to 240,000, Haiku 112,000 to 195,000"],
    ["Price a paper", "$0.28 to $0.51"],
    ["Choose it", "For many papers."]] },
];
const CLAUDES = ["claude", "anthropic-key"];                                   // through the app, or with a key
const isInUse = ({ isCheaper }) => {
  const offer = state.offers?.find((one) => one.id === state.reader?.id);
  return CLAUDES.includes(offer?.id) && state.reader.model === offer.recommended && state.hasFigures && state.isCheaper === isCheaper;
};

/* Sets everything as described. What is still missing, such as signing in, is then asked in the first box. */
function useSetup({ isCheaper }) {
  const offer = CLAUDES.includes(state.reader?.id) ? state.reader.id : "claude";
  $("#guide").close();
  remember("figures", true);
  remember("cheaper", isCheaper);
  change({ way: offer === "claude" ? "app" : "key", offer, base: "", effort: "", hasFigures: true, isCheaper, steps: null, result: null, problem: "" });
  goTo("reader");
  if (state.offers && isUsable(chosen())) connect(chosen());
}
function setupCard(setup) {
  return el("section", { className: `setup ${setup.id}` }, el("h3", { textContent: setup.need }),
    el("dl", {}, ...setup.rows.map(([name, value]) => el("div", {}, el("dt", { textContent: name }), el("dd", { textContent: value })))),
    isInUse(setup) ? el("p", { className: "now", textContent: "You use this one" }) : button("Use this", () => useSetup(setup), "press"));
}
function openGuide() {
  openWindow("guide", el("h2", { id: "guide-title", textContent: "Compare setups" }),
    el("p", { textContent: "Two ways to convert a paper with Claude, once for each paper. Which AI you ask about it later does not depend on this." }),
    el("div", { className: "setups" }, ...SETUPS.map(setupCard)),
    el("p", { textContent: "Measured on 16 papers in December 2026. Papers with many figures cost most. Prices are list prices, for an API key; a subscription costs nothing extra, but the tokens use up part of its allowance. How much a token of each model takes from it, we do not know." }));
}
$("#to-guide").onclick = openGuide;
