// credits.js: lists the credit for every measure, from /api/credits (built from data/sources.yaml,
// so the page always matches the data). All text is set with textContent, never as HTML.
(function () {
  "use strict";
  const list = document.getElementById("creditList");
  const LETTERS = { M: "M", O: "O", L: "L", E: "É" };

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  fetch("/api/credits")
    .then((res) => (res.ok ? res.json() : Promise.reject(new Error("unavailable"))))
    .then((body) => {
      for (const c of body.credits) {
        const li = el("li");
        const head = el("b");
        head.append(el("span", "credit-letter", LETTERS[c.letter] || c.letter), document.createTextNode(c.label));
        const line = el("span");
        const day = c.downloaded ? ` (downloaded ${c.downloaded})` : "";
        line.append(document.createTextNode(`${c.producer}. Via ${c.via}${day}, ${c.licence}. `));
        const link = el("a", "", "Source");
        link.href = c.url;
        line.appendChild(link);
        li.append(head, line);
        list.appendChild(li);
      }
    })
    .catch(() => {
      document.getElementById("creditNote").textContent =
        "The list of measures could not be loaded just now; DATA.md on GitHub has every source.";
    });
})();
