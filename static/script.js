"use strict";

// Central UI state keeps mode changes and feedback tied to the latest response.
const state = {
  mode: "question",
  lastPrompt: "",
  lastMode: "",
  isLoading: false,
};

const elements = {
  form: document.querySelector("#promptForm"),
  input: document.querySelector("#promptInput"),
  promptLabel: document.querySelector("#promptLabel"),
  count: document.querySelector("#characterCount"),
  error: document.querySelector("#formError"),
  generateButton: document.querySelector("#generateButton"),
  modeCards: [...document.querySelectorAll(".mode-card")],
  summaryOptions: document.querySelector("#summaryOptions"),
  summaryStyle: document.querySelector("#summaryStyle"),
  creativeOptions: document.querySelector("#creativeOptions"),
  creativeType: document.querySelector("#creativeType"),
  responseSection: document.querySelector("#responseSection"),
  responseContent: document.querySelector("#responseContent"),
  responseMeta: document.querySelector("#responseMeta"),
  loadingState: document.querySelector("#loadingState"),
  feedbackRow: document.querySelector("#feedbackRow"),
  feedbackMessage: document.querySelector("#feedbackMessage"),
  feedbackButtons: [...document.querySelectorAll(".feedback-button")],
  copyButton: document.querySelector("#copyButton"),
  clearButton: document.querySelector("#clearChat"),
  historyList: document.querySelector("#historyList"),
  historyPanel: document.querySelector("#historyPanel"),
  openHistory: document.querySelector("#openHistory"),
  closeHistory: document.querySelector("#closeHistory"),
  overlay: document.querySelector("#overlay"),
  toast: document.querySelector("#toast"),
};

const modeConfig = {
  question: {
    label: "What would you like to understand?",
    placeholder: "Ask a question about science, technology, history, or any topic...",
  },
  summary: {
    label: "What would you like to make concise?",
    placeholder: "Paste an article, report, notes, or any long text to summarize...",
  },
  creative: {
    label: "What should we create together?",
    placeholder: "Describe a topic, mood, audience, or idea for your creative content...",
  },
};

function escapeHtml(value) {
  const node = document.createElement("div");
  node.textContent = value;
  return node.innerHTML;
}

// Supports modest Markdown-like emphasis while escaping all server content first.
function formatResponse(value) {
  return escapeHtml(value)
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.*?)\*/g, "<em>$1</em>");
}

function setMode(mode) {
  state.mode = mode;
  elements.modeCards.forEach((card) => {
    const active = card.dataset.mode === mode;
    card.classList.toggle("active", active);
    card.setAttribute("aria-selected", String(active));
  });
  elements.summaryOptions.classList.toggle("hidden", mode !== "summary");
  elements.creativeOptions.classList.toggle("hidden", mode !== "creative");
  elements.promptLabel.textContent = modeConfig[mode].label;
  elements.input.placeholder = modeConfig[mode].placeholder;
  elements.error.textContent = "";
  elements.input.focus();
}

function setLoading(loading) {
  state.isLoading = loading;
  elements.generateButton.disabled = loading;
  elements.generateButton.querySelector(".button-label").textContent = loading ? "Thinking" : "Generate";
  elements.responseSection.classList.remove("hidden");
  elements.loadingState.classList.toggle("hidden", !loading);
  elements.responseContent.classList.toggle("hidden", loading);
  elements.feedbackRow.classList.add("hidden");
  if (loading) {
    elements.responseMeta.textContent = "Selecting the best prompt strategy...";
    elements.responseSection.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
}

function showToast(message) {
  elements.toast.textContent = message;
  elements.toast.classList.add("show");
  window.clearTimeout(showToast.timeout);
  showToast.timeout = window.setTimeout(() => elements.toast.classList.remove("show"), 2400);
}

function resetFeedback() {
  elements.feedbackMessage.textContent = "";
  elements.feedbackButtons.forEach((button) => {
    button.disabled = false;
    button.classList.remove("selected");
  });
}

async function generate(event) {
  event.preventDefault();
  if (state.isLoading) return;

  const prompt = elements.input.value.trim();
  elements.error.textContent = "";
  if (!prompt) {
    elements.error.textContent = "Please enter a prompt before generating.";
    elements.input.focus();
    return;
  }
  if (prompt.length > 12000) {
    elements.error.textContent = "Please keep your prompt under 12,000 characters.";
    return;
  }

  setLoading(true);
  resetFeedback();
  state.lastPrompt = prompt;
  state.lastMode = state.mode;

  try {
    const response = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt,
        mode: state.mode,
        summary_style: elements.summaryStyle.value,
        creative_type: elements.creativeType.value,
      }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || !data.success) {
      throw new Error(data.error || "The server could not generate a response.");
    }

    elements.responseContent.innerHTML = formatResponse(data.response);
    elements.responseMeta.textContent = `${data.prompt_style} · ${data.engine}`;
    elements.feedbackRow.classList.remove("hidden");
    addHistoryItem(data.history_item, true);
  } catch (error) {
    elements.responseContent.textContent = error.message;
    elements.responseMeta.textContent = "Something interrupted the response";
    elements.error.textContent = "Please check the server and try again.";
  } finally {
    setLoading(false);
    elements.responseSection.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
}

async function sendFeedback(event) {
  const button = event.currentTarget;
  try {
    const response = await fetch("/feedback", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt: state.lastPrompt,
        mode: state.lastMode,
        feedback: button.dataset.feedback,
      }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || !data.success) throw new Error(data.error || "Could not save feedback.");

    elements.feedbackButtons.forEach((item) => {
      item.disabled = true;
      item.classList.toggle("selected", item === button);
    });
    elements.feedbackMessage.textContent = data.message;
  } catch (error) {
    showToast(error.message);
  }
}

function formatDate(timestamp) {
  const date = new Date(timestamp);
  if (Number.isNaN(date.getTime())) return "Recently";
  return date.toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
}

function addHistoryItem(item, prepend = false) {
  const empty = elements.historyList.querySelector(".history-empty");
  if (empty) empty.remove();

  const button = document.createElement("button");
  button.type = "button";
  button.className = "history-item";
  button.innerHTML = `<strong>${escapeHtml(item.prompt)}</strong><span>${escapeHtml(item.mode)} · ${formatDate(item.timestamp)}</span>`;
  button.addEventListener("click", () => {
    setMode(item.mode);
    elements.input.value = item.prompt;
    updateCharacterCount();
    closeHistory();
  });
  if (prepend) elements.historyList.prepend(button);
  else elements.historyList.append(button);

  while (elements.historyList.children.length > 50) {
    elements.historyList.lastElementChild.remove();
  }
}

async function loadHistory() {
  try {
    const response = await fetch("/history");
    const data = await response.json();
    if (!data.success || !data.history.length) return;
    elements.historyList.innerHTML = "";
    data.history.forEach((item) => addHistoryItem(item));
  } catch {
    // History is helpful but non-critical, so the main interface remains usable.
  }
}

function updateCharacterCount() {
  const length = elements.input.value.length;
  elements.count.textContent = length.toLocaleString();
  elements.count.parentElement.classList.toggle("near-limit", length > 10800);
}

function clearChat() {
  elements.input.value = "";
  elements.error.textContent = "";
  elements.responseSection.classList.add("hidden");
  elements.responseContent.textContent = "";
  state.lastPrompt = "";
  state.lastMode = "";
  updateCharacterCount();
  elements.input.focus();
}

async function copyResponse() {
  const text = elements.responseContent.textContent.trim();
  if (!text) return;
  try {
    await navigator.clipboard.writeText(text);
    elements.copyButton.innerHTML = "<span>✓</span> Copied";
    window.setTimeout(() => { elements.copyButton.innerHTML = "<span>□</span> Copy"; }, 1800);
  } catch {
    showToast("Copy is unavailable in this browser.");
  }
}

function openHistory() {
  elements.historyPanel.classList.add("open");
  elements.overlay.classList.add("show");
}

function closeHistory() {
  elements.historyPanel.classList.remove("open");
  elements.overlay.classList.remove("show");
}

elements.modeCards.forEach((card) => card.addEventListener("click", () => setMode(card.dataset.mode)));
elements.form.addEventListener("submit", generate);
elements.input.addEventListener("input", updateCharacterCount);
elements.clearButton.addEventListener("click", clearChat);
elements.copyButton.addEventListener("click", copyResponse);
elements.feedbackButtons.forEach((button) => button.addEventListener("click", sendFeedback));
elements.openHistory.addEventListener("click", openHistory);
elements.closeHistory.addEventListener("click", closeHistory);
elements.overlay.addEventListener("click", closeHistory);

document.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    elements.form.requestSubmit();
  }
  if (event.key === "Escape") closeHistory();
});

updateCharacterCount();
loadHistory();
