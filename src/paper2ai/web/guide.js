/* Two setups to choose from, compared line by line, and search, which works with either of them.
   The numbers are those of evaluation/RESULTS.md, 29 December 2026. */
"use strict";
const SETUPS = [
  { id: "best", need: "Best result", isCheaper: false, rows: [
    ["Reads", "Claude Sonnet reads every table and figure."],
    ["Right in our test", "All 209 facts of tables, 315 of 319 of figures."],
    ["Price", "$0.57 to $0.80 a paper at list prices. With a subscription, part of your allowance."],
    ["Choose it for", "Everything you will quote."]] },
  { id: "cheap", need: "Lower price", isCheaper: true, rows: [
    ["Reads", "Claude Haiku reads tables and formulas. Sonnet reads figures and what our check doubts."],
    ["Right in our test", "The same: all 209 facts of tables, 315 of 319 of figures."],
    ["Price", "$0.28 to $0.51 a paper at list prices."],
    ["Choose it for", "Many papers."]] },
];
const isInUse = ({ isCheaper }) => {
  const offer = state.offers?.find((one) => one.id === "claude");
  return state.reader?.id === "claude" && state.reader.model === offer?.recommended && state.hasFigures && state.isCheaper === isCheaper;
};

/* Sets everything as described. What is still missing, such as signing in, is then asked in the first box. */
function useSetup({ isCheaper }) {
  $("#guide").close();
  remember("figures", true);
  remember("cheaper", isCheaper);
  change({ way: "app", offer: "claude", base: "", effort: "", hasFigures: true, isCheaper, steps: null, result: null, problem: "" });
  goTo("reader");
  if (state.offers && isUsable(chosen())) connect(chosen());
}
function setupCard(setup) {
  return el("section", { className: `setup ${setup.id}` }, el("h3", { textContent: setup.need }),
    el("dl", {}, ...setup.rows.map(([name, value]) => el("div", {}, el("dt", { textContent: name }), el("dd", { textContent: value })))),
    isInUse(setup) ? el("p", { className: "now", textContent: "You use this one" }) : button("Use this", () => useSetup(setup), "press"));
}
function openGuide() {
  const isOn = state.made.has_search, turn = () => { $("#guide").close(); setSearch(!isOn); };
  openWindow("guide", el("h2", { id: "guide-title", textContent: "Compare setups" }),
    el("div", { className: "setups" }, ...SETUPS.map(setupCard),
      el("section", { className: "extra" }, el("h3", { textContent: "With either: let your AI search" }), searchFacts(), button(isOn ? "Turn search off" : "Turn search on", turn, "press second"))));
}
$("#to-guide").onclick = openGuide;
