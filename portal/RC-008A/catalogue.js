"use strict";
(() => {
  const panel = document.getElementById("rc-filters");
  if (!panel) return;
  const query = document.getElementById("rc-query");
  const topic = document.getElementById("rc-topic");
  const lifecycle = document.getElementById("rc-lifecycle");
  const evidence = document.getElementById("rc-evidence");
  const count = document.getElementById("rc-count");
  const empty = document.getElementById("rc-empty");
  const entries = Array.from(document.querySelectorAll(".rc-entry"));
  const normalize = value => value.toLowerCase().replace(/[\u2010-\u2015\u2212]/g, "-").replace(/\s+/g, " ").trim();
  const search = entries.map(entry => [entry, normalize(entry.textContent)]);
  function filter() {
    const terms = normalize(query.value).split(" ").filter(Boolean);
    let shown = 0;
    for (const [entry, haystack] of search) {
      const match = terms.every(term => haystack.includes(term)) &&
        (!topic.value || entry.dataset.topic === topic.value) &&
        (!lifecycle.value || entry.dataset.lifecycle === lifecycle.value) &&
        (!evidence.value || entry.dataset.evidence === evidence.value);
      entry.hidden = !match;
      if (match) shown++;
    }
    count.textContent = shown + " of " + entries.length + " references";
    empty.hidden = shown !== 0;
  }
  query.addEventListener("input", filter);
  for (const control of [topic, lifecycle, evidence]) control.addEventListener("change", filter);
  document.getElementById("rc-reset").addEventListener("click", () => {
    query.value = topic.value = lifecycle.value = evidence.value = "";
    filter();
    query.focus();
  });
  // An anchor can locate an edition even before filters are used.
  const target = document.getElementById(location.hash.slice(1));
  if (target && target.classList.contains("rc-entry")) {
    const details = target.querySelector("details");
    if (details) details.open = true;
  }
  panel.hidden = false;
  count.hidden = false;
  filter();
})();
