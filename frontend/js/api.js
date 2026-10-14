// Shared helpers used by every page

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`/api/v1${path}`, options);
  } catch {
    throw new Error("Cannot reach the server.");
  }
  if (response.status === 204) return null;

  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error?.message || `Request failed (${response.status})`);
  }
  return body;
}

function postJSON(path, data) {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

// Text is always added as text, never as HTML, so a document or a model reply
// can't inject scripts into the page.
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  Object.assign(node, props);
  node.append(...children.filter(Boolean));
  return node;
}

const byId = (id) => document.getElementById(id);

function notify(text, isError = false) {
  const box = byId("notice");
  box.textContent = text;
  box.className = isError ? "notice error" : "notice";
}

// Disables a button while its task runs and shows any error
async function run(button, task, waiting = "Working...") {
  if (button) button.disabled = true;
  notify(waiting);
  try {
    await task();
    notify("");
  } catch (error) {
    notify(error.message, true);
  } finally {
    if (button) button.disabled = false;
  }
}

const formatTime = (value) => new Date(value).toLocaleString();

function formatSize(bytes) {
  if (bytes < 1024 * 1024) return `${Math.ceil(bytes / 1024)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

const badge = (status) => el("span", { className: `badge ${status}`, textContent: status });

// Source previews, plus a lookup so citations like [1] can open them
function sourceList(sources) {
  const byNumber = new Map();
  const node = el("div");
  for (const source of sources) {
    const title = `[${source.number}] ${source.filename} - page ${source.page_number}`;
    const item = el(
      "details",
      { className: "source" },
      el("summary", { textContent: title }),
      el("p", { className: "text muted", textContent: source.content }),
    );
    byNumber.set(source.number, item);
    node.append(item);
  }
  return { node, byNumber };
}

function citedText(text, byNumber) {
  const paragraph = el("p", { className: "text" });
  for (const part of text.split(/(\[\d+\])/)) {
    const item = byNumber.get(Number(part.match(/^\[(\d+)\]$/)?.[1]));
    if (!item) {
      paragraph.append(part);
      continue;
    }
    const open = () => {
      item.open = true;
      item.scrollIntoView({ behavior: "smooth", block: "nearest" });
    };
    paragraph.append(
      el("button", { type: "button", className: "cite", textContent: part, onclick: open }),
    );
  }
  return paragraph;
}

function renderNav() {
  const pages = [
    ["index.html", "Dashboard"],
    ["documents.html", "Documents"],
    ["chat.html", "Chat"],
    ["research.html", "Research"],
    ["agent.html", "Agent"],
  ];
  const current = location.pathname.split("/").pop() || "index.html";
  const links = pages.map(([href, label]) =>
    el("a", { href, textContent: label, className: href === current ? "active" : "" }),
  );
  document.body.prepend(
    el("header", {}, el("strong", { textContent: "KnowledgeHub AI" }), el("nav", {}, ...links)),
  );
}

renderNav();