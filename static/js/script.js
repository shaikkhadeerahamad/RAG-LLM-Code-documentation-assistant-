(() => {
  const state = { conversationId: null, busy: false };
  const $ = (selector) => document.querySelector(selector);
  const chatForm = $("#chat-form");
  const chatInput = $("#chat-input");
  const messages = $("#messages");
  const welcome = $("#welcome");

  async function api(url, options = {}) {
    const response = await fetch(url, options);
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.error || `Request failed (${response.status}).`);
    return payload;
  }

  function toast(message, isError = false) {
    const item = document.createElement("div");
    item.className = `toast-message${isError ? " error" : ""}`;
    item.textContent = message;
    $("#toast-stack").append(item);
    window.setTimeout(() => item.remove(), 4200);
  }

  function safeMarkdown(markdown) {
    if (!window.marked || !window.DOMPurify) {
      const escaped = markdown.replace(/[&<>"']/g, (character) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
      })[character]);
      return `<pre>${escaped}</pre>`;
    }
    return DOMPurify.sanitize(marked.parse(markdown));
  }

  function renderMarkdown(container, markdown) {
    container.innerHTML = safeMarkdown(markdown);
    if (window.hljs) container.querySelectorAll("pre code").forEach((block) => hljs.highlightElement(block));
  }

  function addMessage(role, content, sources = []) {
    welcome.hidden = true;
    const message = document.createElement("article");
    message.className = `message ${role}`;
    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = role === "user" ? "Y" : "✳";
    const body = document.createElement("div");
    body.className = "message-body";
    const label = document.createElement("div");
    label.className = "message-role";
    label.textContent = role === "user" ? "You" : "DevDocs AI";
    const text = document.createElement("div");
    text.className = "markdown-content";
    renderMarkdown(text, content);
    body.append(label, text);
    if (role === "assistant" && sources.length) {
      const chips = document.createElement("div");
      chips.className = "source-chips";
      sources.forEach((source) => {
        const chip = document.createElement("span");
        chip.className = "source-chip";
        chip.textContent = `${source.label} · ${source.filename}${source.page ? ` · p. ${source.page}` : ""}`;
        chips.append(chip);
      });
      body.append(chips);
    }
    message.append(avatar, body);
    messages.append(message);
    message.scrollIntoView({ behavior: "smooth", block: "nearest" });
    return message;
  }

  function showThinking() {
    const item = document.createElement("article");
    item.className = "message assistant";
    item.innerHTML = '<div class="message-avatar">✳</div><div class="message-body"><div class="message-role">DevDocs AI</div><div class="typing">Reading your sources<span>.</span><span>.</span><span>.</span></div></div>';
    messages.append(item);
    item.scrollIntoView({ behavior: "smooth", block: "nearest" });
    return item;
  }

  async function loadDocuments() {
    const { documents } = await api("/api/documents");
    $("#document-count").textContent = documents.length;
    $("#source-count").textContent = documents.length;
    const list = $("#document-list");
    const sidebar = $("#sidebar-documents");
    list.replaceChildren();
    sidebar.replaceChildren();
    if (!documents.length) {
      const empty = document.createElement("p");
      empty.className = "empty-docs";
      empty.textContent = "No documents yet. Upload a file to begin.";
      list.append(empty);
      return;
    }
    documents.forEach((item) => {
      const row = document.createElement("div");
      row.className = "document-row";
      const type = item.filename.split(".").pop().toUpperCase();
      const badge = document.createElement("span");
      badge.className = "document-type";
      badge.textContent = type;
      const info = document.createElement("div");
      info.className = "document-info";
      const name = document.createElement("b");
      name.textContent = item.filename;
      const date = document.createElement("small");
      date.textContent = new Date(item.created_at).toLocaleDateString();
      info.append(name, date);
      const remove = document.createElement("button");
      remove.className = "delete-document";
      remove.type = "button";
      remove.setAttribute("aria-label", `Delete ${item.filename}`);
      remove.title = "Delete document";
      remove.textContent = "×";
      remove.addEventListener("click", async () => {
        if (!window.confirm(`Remove "${item.filename}" and its indexed content?`)) return;
        try {
          await api(`/api/documents/${encodeURIComponent(item.id)}`, { method: "DELETE" });
          await loadDocuments();
          toast("Document removed.");
        } catch (error) { toast(error.message, true); }
      });
      row.append(badge, info, remove);
      list.append(row);

      const sideRow = document.createElement("div");
      sideRow.className = "sidebar-document";
      const symbol = document.createElement("span");
      symbol.className = "file-symbol";
      symbol.textContent = "▤";
      const sideName = document.createElement("span");
      sideName.textContent = item.filename;
      sideName.title = item.filename;
      sideRow.append(symbol, sideName);
      sidebar.append(sideRow);
    });
  }

  async function loadHistory() {
    const { conversations } = await api("/api/conversations");
    const list = $("#chat-history");
    list.replaceChildren();
    conversations.forEach((conversation) => {
      const row = document.createElement("div");
      row.className = `history-item${state.conversationId === conversation.id ? " active" : ""}`;
      const open = document.createElement("button");
      open.className = "history-open";
      open.textContent = conversation.title;
      open.title = conversation.title;
      open.addEventListener("click", () => openConversation(conversation.id));
      const remove = document.createElement("button");
      remove.className = "history-delete";
      remove.type = "button";
      remove.textContent = "×";
      remove.title = "Delete conversation";
      remove.setAttribute("aria-label", `Delete ${conversation.title}`);
      remove.addEventListener("click", async () => {
        try {
          await api(`/api/conversations/${encodeURIComponent(conversation.id)}`, { method: "DELETE" });
          if (state.conversationId === conversation.id) newChat();
          await loadHistory();
          toast("Conversation deleted.");
        } catch (error) { toast(error.message, true); }
      });
      row.append(open, remove);
      list.append(row);
    });
  }

  async function openConversation(id) {
    try {
      const conversation = await api(`/api/conversations/${encodeURIComponent(id)}`);
      state.conversationId = conversation.id;
      messages.replaceChildren();
      welcome.hidden = conversation.messages.length > 0;
      conversation.messages.forEach((message) => addMessage(message.role, message.content, message.sources));
      await loadHistory();
    } catch (error) { toast(error.message, true); }
  }

  function newChat() {
    state.conversationId = null;
    messages.replaceChildren();
    welcome.hidden = false;
    chatInput.value = "";
    chatInput.focus();
    loadHistory().catch((error) => toast(error.message, true));
  }

  async function sendChat(question) {
    if (state.busy || !question.trim()) return;
    state.busy = true;
    chatInput.value = "";
    chatInput.style.height = "auto";
    addMessage("user", question);
    const thinking = showThinking();
    $(".send-btn").disabled = true;
    try {
      const result = await api("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, conversation_id: state.conversationId }),
      });
      state.conversationId = result.conversation_id;
      thinking.remove();
      addMessage("assistant", result.answer, result.sources || []);
      await loadHistory();
    } catch (error) {
      thinking.remove();
      addMessage("assistant", `I couldn't complete that request: ${error.message}`);
    } finally {
      state.busy = false;
      $(".send-btn").disabled = false;
      chatInput.focus();
    }
  }

  chatForm.addEventListener("submit", (event) => {
    event.preventDefault();
    sendChat(chatInput.value.trim());
  });
  chatInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      chatForm.requestSubmit();
    }
  });
  chatInput.addEventListener("input", () => {
    chatInput.style.height = "auto";
    chatInput.style.height = `${Math.min(chatInput.scrollHeight, 150)}px`;
  });
  $("#new-chat").addEventListener("click", newChat);
  $("#refresh-history").addEventListener("click", () => loadHistory().catch((error) => toast(error.message, true)));
  $("#upload-shortcut").addEventListener("click", () => $("#file-input").click());

  document.querySelectorAll(".nav-link").forEach((link) => {
    link.addEventListener("click", () => {
      document.querySelectorAll(".nav-link").forEach((item) => item.classList.remove("active"));
      document.querySelectorAll(".view-panel").forEach((panel) => panel.classList.remove("active"));
      link.classList.add("active");
      $(`#${link.dataset.view}`).classList.add("active");
      $("#section-name").textContent = link.textContent.trim();
      $("#sidebar").classList.remove("open");
    });
  });
  document.querySelectorAll(".suggestion").forEach((button) => {
    button.addEventListener("click", () => {
      chatInput.value = button.dataset.prompt;
      chatInput.focus();
    });
  });

  const uploadInput = $("#file-input");
  async function uploadFile(file) {
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    try {
      const result = await api("/api/documents", { method: "POST", body: form });
      await loadDocuments();
      toast(result.duplicate ? "That file is already in your library." : "Document uploaded and indexed.");
    } catch (error) { toast(error.message, true); }
    uploadInput.value = "";
  }
  uploadInput.addEventListener("change", () => uploadFile(uploadInput.files[0]));
  const dropzone = $("#dropzone");
  ["dragenter", "dragover"].forEach((name) => dropzone.addEventListener(name, (event) => {
    event.preventDefault();
    dropzone.classList.add("dragging");
  }));
  ["dragleave", "drop"].forEach((name) => dropzone.addEventListener(name, (event) => {
    event.preventDefault();
    dropzone.classList.remove("dragging");
  }));
  dropzone.addEventListener("drop", (event) => uploadFile(event.dataTransfer.files[0]));

  async function runTool(button, resultBox, endpoint, payload, defaultText) {
    button.disabled = true;
    button.textContent = "Working…";
    resultBox.hidden = false;
    resultBox.textContent = "Generating an explanation…";
    try {
      const result = await api(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      renderMarkdown(resultBox, result.answer);
    } catch (error) {
      resultBox.textContent = error.message || defaultText;
      toast(error.message || defaultText, true);
    } finally {
      button.disabled = false;
      button.textContent = defaultText;
    }
  }
  $("#explain-button").addEventListener("click", () => runTool(
    $("#explain-button"), $("#explain-result"), "/api/explain",
    { code: $("#code-input").value }, "Explain code →",
  ));
  $("#debug-button").addEventListener("click", () => runTool(
    $("#debug-button"), $("#debug-result"), "/api/debug",
    { error: $("#error-input").value, code: $("#debug-code-input").value }, "Analyze error →",
  ));
  $("#mobile-menu").addEventListener("click", () => $("#sidebar").classList.toggle("open"));

  Promise.all([loadDocuments(), loadHistory()]).catch((error) => toast(error.message, true));
})();
