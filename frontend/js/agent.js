function toolList(calls) {
  const items = calls.map((call) =>
    el(
      "li",
      {},
      el("div", { textContent: `${call.succeeded ? "Done" : "Failed"}: ${call.tool}` }),
      el("div", { className: "muted", textContent: JSON.stringify(call.arguments) }),
    ),
  );
  if (!items.length) items.push(el("li", { textContent: "No tools were used." }));
  return el("ol", { className: "list" }, ...items);
}

byId("agent-form").addEventListener("submit", (event) => {
  event.preventDefault();
  byId("result").replaceChildren();
  run(
    byId("run"),
    async () => {
      const data = await postJSON("/agent/execute", { request: byId("request").value });
      const sources = sourceList(data.sources);
      byId("result").replaceChildren(
        el(
          "section",
          { className: "card" },
          el("h2", { textContent: "Steps taken" }),
          toolList(data.tool_calls),
        ),
        el(
          "section",
          { className: "card" },
          el("h2", { textContent: "Answer" }),
          citedText(data.answer, sources.byNumber),
          sources.node,
        ),
      );
    },
    "The agent is working. This can take a while...",
  );
});