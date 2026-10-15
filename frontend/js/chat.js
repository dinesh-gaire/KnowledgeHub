let conversationId = new URLSearchParams(location.search).get("id");
let view = 0; // changes when another chat is opened, so late replies are ignored

function setConversation(id) {
  conversationId = id;
  byId("delete-chat").hidden = !id;
  history.replaceState(null, "", id ? `chat.html?id=${id}` : "chat.html");
}

function answerActions(message) {
  const copy = el("button", {
    type: "button",
    className: "secondary",
    textContent: "Copy",
    onclick: () =>
      run(copy, async () => {
        if (!navigator.clipboard) throw new Error("Copying needs HTTPS or localhost.");
        await navigator.clipboard.writeText(message.content);
        copy.textContent = "Copied";
      }),
  });

  const votes = [["up", "Helpful"], ["down", "Not helpful"]].map(([rating, label]) => {
    const button = el("button", {
      type: "button",
      className: message.feedback === rating ? "" : "secondary",
      textContent: label,
      onclick: () =>
        run(button, async () => {
          await postJSON(`/messages/${message.id}/feedback`, { rating });
          votes.forEach((other) => (other.className = "secondary"));
          button.className = "";
        }),
    });
    return button;
  });

  return el("div", { className: "row" }, copy, ...votes);
}

function addMessage(message) {
  const card = el("div", { className: `card message ${message.role}` });
  if (message.role === "user") {
    card.append(el("p", { className: "text", textContent: message.content }));
  } else {
    const sources = sourceList(message.sources || []);
    card.append(citedText(message.content, sources.byNumber), sources.node);
    card.append(answerActions(message));
  }
  byId("messages").append(card);
  return card;
}

async function loadConversations() {
  const conversations = await request("/conversations");
  byId("conversations").replaceChildren(
    ...conversations.map((chat) =>
      el(
        "li",
        {},
        el("button", {
          className: chat.id === conversationId ? "" : "secondary",
          textContent: chat.title,
          onclick: () => openConversation(chat.id),
        }),
      ),
    ),
  );
}

function openConversation(id) {
  const current = ++view;
  setConversation(id);
  byId("messages").replaceChildren();
  run(
    null,
    async () => {
      if (id) {
        const conversation = await request(`/conversations/${id}`);
        if (current !== view) return;
        conversation.messages.forEach(addMessage);
      }
      await loadConversations();
    },
    "Loading...",
  );
}

async function loadFilter() {
  const documents = await request("/documents");
  byId("filter").replaceChildren(
    ...documents
      .filter((doc) => doc.status === "indexed")
      .map((doc) =>
        el("label", {}, el("input", { type: "checkbox", value: doc.id }), ` ${doc.filename}`),
      ),
  );
}

byId("ask").addEventListener("submit", (event) => {
  event.preventDefault();
  const input = byId("question");
  const question = input.value.trim();
  if (!question || byId("send").disabled) return;

  const current = view;
  const selected = [...document.querySelectorAll("#filter input:checked")];
  const pending = addMessage({ role: "user", content: question });

  run(
    byId("send"),
    async () => {
      let reply;
      try {
        reply = await postJSON("/chat", {
          question,
          conversation_id: conversationId,
          document_ids: selected.length ? selected.map((box) => box.value) : null,
        });
      } catch (error) {
        pending.remove(); // the question stays in the box, ready to retry
        throw error;
      }
      if (current === view) {
        setConversation(reply.conversation_id);
        input.value = "";
        if (reply.search_query !== question) {
          pending.append(
            el("div", { className: "muted", textContent: `Searched for: ${reply.search_query}` }),
          );
        }
        addMessage({
          role: "assistant",
          id: reply.message_id,
          content: reply.answer,
          sources: reply.sources,
        });
      }
      await loadConversations();
    },
    "Searching your documents...",
  );
});

byId("question").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    byId("ask").requestSubmit();
  }
});

byId("new-chat").addEventListener("click", () => openConversation(null));

byId("delete-chat").addEventListener("click", () => {
  if (!confirm("Delete this conversation?")) return;
  run(byId("delete-chat"), async () => {
    await request(`/conversations/${conversationId}`, { method: "DELETE" });
    openConversation(null);
  });
});

openConversation(conversationId);
run(null, loadFilter, "");