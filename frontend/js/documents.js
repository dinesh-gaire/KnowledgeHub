let timer;

function actions(doc) {
  const busy = doc.status === "uploaded" || doc.status === "processing";
  const button = (label, className, task) =>
    el("button", {
      className,
      textContent: label,
      disabled: busy,
      onclick: (event) => run(event.target, task),
    });

  return el(
    "div",
    { className: "row" },
    button("Reprocess", "secondary", async () => {
      await request(`/documents/${doc.id}/reprocess`, { method: "POST" });
      await loadDocuments();
    }),
    button("Delete", "danger", async () => {
      if (!confirm(`Delete ${doc.filename}?`)) return;
      await request(`/documents/${doc.id}`, { method: "DELETE" });
      await loadDocuments();
    }),
  );
}

function row(doc) {
  const cell = (...children) => el("td", {}, ...children);
  const error = doc.error_message
    ? el("div", { className: "notice error", textContent: doc.error_message })
    : null;
  return el(
    "tr",
    {},
    cell(doc.filename),
    cell(badge(doc.status), error),
    cell(String(doc.page_count ?? "-")),
    cell(formatSize(doc.file_size)),
    cell(formatTime(doc.created_at)),
    cell(actions(doc)),
  );
}

async function loadDocuments() {
  clearTimeout(timer);
  const documents = await request("/documents");
  byId("rows").replaceChildren(...documents.map(row));

  // Keep refreshing while something is still being processed
  if (documents.some((doc) => ["uploaded", "processing"].includes(doc.status))) {
    timer = setTimeout(() => run(null, loadDocuments, ""), 2000);
  }
}

byId("upload").addEventListener("submit", (event) => {
  event.preventDefault();
  const form = new FormData();
  form.append("file", byId("file").files[0]);
  run(
    byId("upload-button"),
    async () => {
      await request("/documents/upload", { method: "POST", body: form });
      byId("upload").reset();
      await loadDocuments();
    },
    "Uploading...",
  );
});

run(null, loadDocuments, "Loading...");