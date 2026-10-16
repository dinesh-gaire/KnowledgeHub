const TASKS = {
  compare: { label: "Comparison topic", field: "comparison_topic" },
  extract: { label: "What should be extracted?", field: "instruction" },
  report: { label: "Report topic", field: "topic" },
};

function findings(title, items, byNumber) {
  const card = el("section", { className: "card" }, el("h2", { textContent: title }));
  if (!items.length) {
    card.append(el("p", { className: "muted", textContent: "Nothing found." }));
  }
  for (const item of items) {
    const marks = item.source_numbers.map((number) => `[${number}]`).join("");
    card.append(citedText(`- ${item.text} ${marks}`, byNumber));
  }
  return card;
}

function table(data, byNumber) {
  const rows = data.items.map((item) =>
    el(
      "tr",
      {},
      el("td", { textContent: item.name }),
      el("td", { textContent: item.details }),
      el("td", {}, citedText(item.source_numbers.map((n) => `[${n}]`).join(""), byNumber)),
    ),
  );
  const head = el(
    "tr",
    {},
    ...["Name", "Details", "Sources"].map((text) => el("th", { textContent: text })),
  );
  const copy = el("button", {
    type: "button",
    className: "secondary",
    textContent: "Copy JSON",
    onclick: () =>
      run(copy, async () => {
        if (!navigator.clipboard) throw new Error("Copying needs HTTPS or localhost.");
        await navigator.clipboard.writeText(JSON.stringify(data.items, null, 2));
        copy.textContent = "Copied";
      }),
  });
  const warning = data.truncated
    ? el("p", { className: "notice error", textContent: "Some document text did not fit." })
    : null;
  return el(
    "section",
    { className: "card table-wrap" },
    warning,
    el("table", {}, el("thead", {}, head), el("tbody", {}, ...rows)),
    el("div", { className: "row" }, copy),
  );
}

function render(task, data) {
  const sources = sourceList(data.sources);
  const map = sources.byNumber;
  let cards;
  if (task === "compare") {
    cards = [
      findings("Common points", data.common, map),
      findings("Differences", data.differences, map),
      findings("Unique findings", data.unique, map),
    ];
  } else if (task === "extract") {
    cards = [table(data, map)];
  } else {
    cards = [
      el(
        "section",
        { className: "card" },
        el("h2", { textContent: data.title }),
        el("p", { className: "text", textContent: data.executive_summary }),
      ),
      findings("Main findings", data.findings, map),
      findings("Recommendations", data.recommendations, map),
    ];
  }
  const evidence = el(
    "section",
    { className: "card" },
    el("h2", { textContent: "Supporting evidence" }),
    sources.node,
  );
  byId("result").replaceChildren(...cards, evidence);
}

async function loadPicker() {
  const documents = await request("/documents");
  const options = documents
    .filter((doc) => doc.status === "indexed")
    .map((doc) =>
      el("label", {}, el("input", { type: "checkbox", value: doc.id }), ` ${doc.filename}`),
    );
  if (!options.length) {
    options.push(el("p", { className: "muted", textContent: "No indexed documents yet." }));
  }
  byId("picker").replaceChildren(...options);
}

byId("task").addEventListener("change", (event) => {
  byId("prompt-label").textContent = TASKS[event.target.value].label;
  byId("result").replaceChildren();
});

byId("task-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const task = byId("task").value;
  const ids = [...document.querySelectorAll("#picker input:checked")].map((box) => box.value);

  if (task === "compare" && (ids.length < 2 || ids.length > 5)) {
    return notify("Select 2 to 5 documents to compare.", true);
  }
  if (task === "extract" && (ids.length < 1 || ids.length > 5)) {
    return notify("Select 1 to 5 documents.", true);
  }

  byId("result").replaceChildren();
  run(
    byId("run"),
    async () => {
      const body = { [TASKS[task].field]: byId("prompt").value };
      // A report with nothing selected searches every document
      body.document_ids = ids.length ? ids : null;
      render(task, await postJSON(`/research/${task}`, body));
    },
    "Reading your documents...",
  );
});

run(null, loadPicker, "Loading...");