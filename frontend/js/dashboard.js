function fill(id, items, render, emptyText) {
  const rows = items.map((item) => el("li", {}, ...render(item)));
  if (!rows.length) rows.push(el("li", { className: "muted", textContent: emptyText }));
  byId(id).replaceChildren(...rows);
}

function metric(label, value) {
  return el(
    "div",
    { className: "card" },
    el("div", { className: "muted", textContent: label }),
    el("div", { className: "metric", textContent: value }),
  );
}

run(null, async () => {
  const stats = await request("/stats");
  byId("metrics").replaceChildren(
    metric("Total documents", stats.total_documents),
    metric("Indexed documents", stats.indexed_documents),
    metric("Chat questions", stats.total_queries),
    metric("Storage used", formatSize(stats.storage_bytes)),
    metric("Knowledge base", stats.status),
  );
  fill(
    "documents",
    stats.recent_documents,
    (doc) => [`${doc.filename} `, badge(doc.status)],
    "No documents yet.",
  );
  fill(
    "activity",
    stats.recent_activity,
    (event) => [
      el("div", { textContent: event.text }),
      el("div", { className: "muted", textContent: formatTime(event.time) }),
    ],
    "No activity yet.",
  );
  fill(
    "conversations",
    stats.recent_conversations,
    (chat) => [el("a", { href: `chat.html?id=${chat.id}`, textContent: chat.title })],
    "No conversations yet.",
  );
}, "Loading...");