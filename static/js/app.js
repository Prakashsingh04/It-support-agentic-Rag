/*
 * Frontend adapter for the LangGraph ask(question) workflow.
 *
 * Expected backend contract:
 *   POST /api/ask
 *   JSON body: { "question": "..." }
 *   JSON response: {
 *     "answer": "...",
 *     "source_used": "private_kb | web_search | direct | insufficient_evidence",
 *     "trace": ["Router → KB", "..."],
 *     "citations": [{ "title": "...", "url": "", "type": "private_kb | web" }]
 *   }
 *
 * Change API_ENDPOINT to match the route exposed by your FastAPI application.
 */
// const API_ENDPOINT = "/api/ask";
const API_ENDPOINT = "/api/chat";

const form = document.getElementById("questionForm");
const input = document.getElementById("questionInput");
const sendButton = document.getElementById("sendButton");
const conversation = document.getElementById("conversation");
const welcomePanel = document.getElementById("welcomePanel");
const newChatButton = document.getElementById("newChatButton");
const detailsState = document.getElementById("detailsState");
const sourceIndicator = document.getElementById("sourceIndicator");
const sourceTitle = document.getElementById("sourceTitle");
const sourceDescription = document.getElementById("sourceDescription");
const traceList = document.getElementById("traceList");
const traceCount = document.getElementById("traceCount");
const citationList = document.getElementById("citationList");
const citationCount = document.getElementById("citationCount");
const liveStatus = document.getElementById("liveStatus");

const SOURCE_META = {
  private_kb: {
    title: "Private knowledge base",
    description: "Generated from internal company knowledge base evidence.",
    className: "private"
  },
  web_search: {
    title: "External web search",
    description: "Internal evidence was insufficient. Validate external guidance with IT before changing managed systems.",
    className: "web"
  },
  web: {
    title: "External web search",
    description: "Information returned from external search.",
    className: "web"
  },
  direct: {
    title: "Direct response",
    description: "A conversational response was generated without knowledge retrieval.",
    className: "direct"
  },
  insufficient_evidence: {
    title: "Insufficient evidence",
    description: "The available evidence was not sufficient to answer confidently.",
    className: "insufficient"
  }
};

function setBusy(busy) {
  sendButton.disabled = busy;
  input.disabled = busy;
  sendButton.querySelector("span").textContent = busy ? "Sending" : "Send";
  if (busy) detailsState.textContent = "RUNNING";
  liveStatus.textContent = busy ? "Your question is being processed." : "Processing complete.";
}

function addMessage(role, text) {
  const wrapper = document.createElement("article");
  wrapper.className = `message ${role}`;
  const label = document.createElement("p");
  label.className = "message-label";
  label.textContent = role === "user" ? "You" : "IT assistant";
  const body = document.createElement("div");
  body.className = "message-body";
  body.textContent = text;
  wrapper.append(label, body);
  conversation.appendChild(wrapper);
  wrapper.scrollIntoView({ behavior: "smooth", block: "nearest" });
  return body;
}

function addError(text) {
  const error = document.createElement("div");
  error.className = "error-message";
  error.textContent = text;
  conversation.appendChild(error);
  error.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function renderAnswer(container, answer) {
  // Render plain text safely. Preserve paragraphs and simple numbered/bullet lists.
  container.replaceChildren();
  const lines = String(answer || "No answer was returned.").split(/\r?\n/);
  let list = null;
  let listType = null;

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      list = null;
      listType = null;
      continue;
    }
    const numbered = line.match(/^\d+[.)]\s+(.+)/);
    const bulleted = line.match(/^[-*]\s+(.+)/);
    if (numbered || bulleted) {
      const nextType = numbered ? "ol" : "ul";
      if (!list || listType !== nextType) {
        list = document.createElement(nextType);
        container.appendChild(list);
        listType = nextType;
      }
      const item = document.createElement("li");
      item.textContent = (numbered || bulleted)[1];
      list.appendChild(item);
      continue;
    }
    list = null;
    listType = null;
    const paragraph = document.createElement("p");
    paragraph.textContent = line;
    container.appendChild(paragraph);
  }
}

function renderSource(sourceUsed) {
  const meta = SOURCE_META[sourceUsed] || {
    title: sourceUsed ? String(sourceUsed).replaceAll("_", " ") : "Source not specified",
    description: "The backend returned an unrecognized source label.",
    className: "neutral"
  };
  sourceIndicator.className = `source-indicator ${meta.className}`;
  sourceTitle.textContent = meta.title;
  sourceDescription.textContent = meta.description;
}

function renderTrace(trace) {
  const steps = Array.isArray(trace) ? trace : [];
  traceList.replaceChildren();
  traceCount.textContent = `${steps.length} ${steps.length === 1 ? "step" : "steps"}`;
  if (!steps.length) {
    const empty = document.createElement("li");
    empty.className = "trace-empty";
    empty.textContent = "No trace information was returned.";
    traceList.appendChild(empty);
    return;
  }
  steps.forEach((step) => {
    const item = document.createElement("li");
    item.textContent = typeof step === "string" ? step : JSON.stringify(step);
    traceList.appendChild(item);
  });
}

function renderCitations(citations) {
  const items = Array.isArray(citations) ? citations : [];
  citationList.replaceChildren();
  citationCount.textContent = String(items.length);
  if (!items.length) {
    const empty = document.createElement("p");
    empty.className = "muted-empty";
    empty.textContent = "No citations were returned for this response.";
    citationList.appendChild(empty);
    return;
  }

  items.forEach((citation) => {
    const title = citation && (citation.title || citation.url) || "Untitled source";
    const url = citation && citation.url;
    const isExternal = typeof url === "string" && /^https?:\/\//i.test(url);
    const item = isExternal ? document.createElement("a") : document.createElement("div");
    item.className = "citation-item";
    if (isExternal) {
      item.href = url;
      item.target = "_blank";
      item.rel = "noopener noreferrer";
    }
    const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    icon.setAttribute("viewBox", "0 0 20 20");
    icon.innerHTML = '<path d="M7 4H4.5A1.5 1.5 0 0 0 3 5.5v10A1.5 1.5 0 0 0 4.5 17h10a1.5 1.5 0 0 0 1.5-1.5V13M10 3h7v7m0-7-8 8"/>';
    const textWrap = document.createElement("span");
    textWrap.append(document.createTextNode(title));
    const type = document.createElement("small");
    type.className = "citation-type";
    type.textContent = citation.type === "private_kb" ? "Private knowledge base" : "External source";
    textWrap.appendChild(type);
    item.append(icon, textWrap);
    citationList.appendChild(item);
  });
}

function normalizeResponse(payload) {
  // Supports both a direct LangGraph state response and a wrapped { result: ... } response.
  const data = payload && payload.result && typeof payload.result === "object"
    ? payload.result
    : payload;
  if (!data || typeof data !== "object") {
    throw new Error("The server returned an unexpected response.");
  }
  return {
    answer: extractAnswer(data.answer),
    source_used: data.source_used,
    trace: data.trace,
    citations: data.citations
  };
}

function extractAnswer(answer) {
    if (typeof answer === "string") {
        return answer;
    }

    if (Array.isArray(answer)) {
        return answer.map(item => {
            if (typeof item === "string") return item;

            if (item.text) return item.text;

            if (typeof item.content === "string") {
                return item.content;
            }

            if (Array.isArray(item.content)) {
                return item.content
                    .map(block => block.text || "")
                    .join("\n");
            }

            return "";
        }).filter(Boolean).join("\n\n");
    }

    return "";
}
async function submitQuestion(question) {
  const cleanQuestion = question.trim();
  if (!cleanQuestion) return;

  if (welcomePanel && welcomePanel.isConnected) welcomePanel.remove();
  addMessage("user", cleanQuestion);
  const answerContainer = addMessage("assistant", "Working through the request...");
  answerContainer.classList.add("loading-message");
  renderSource("");
  renderTrace([]);
  renderCitations([]);
  detailsState.textContent = "RUNNING";
  setBusy(true);

  try {
    const response = await fetch(API_ENDPOINT, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({ question: cleanQuestion })
    });

    const contentType = response.headers.get("content-type") || "";
    const payload = contentType.includes("application/json")
      ? await response.json()
      : { detail: await response.text() };

    if (!response.ok) {
      const detail = payload.detail || payload.message || `Request failed with status ${response.status}.`;
      throw new Error(detail);
    }

    const result = normalizeResponse(payload);
    answerContainer.classList.remove("loading-message");
    renderAnswer(answerContainer, result.answer);
    renderSource(result.source_used);
    renderTrace(result.trace);
    renderCitations(result.citations);
    detailsState.textContent = "COMPLETE";
  } catch (error) {
    answerContainer.remove();
    addError(`Unable to reach the IT support service. ${error.message} Check that the backend is running and API_ENDPOINT in app.js matches your FastAPI route.`);
    detailsState.textContent = "ERROR";
    sourceIndicator.className = "source-indicator insufficient";
    sourceTitle.textContent = "Service unavailable";
    sourceDescription.textContent = "No answer source was returned.";
    liveStatus.textContent = "The request failed.";
  } finally {
    setBusy(false);
    input.disabled = false;
    sendButton.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = input.value;
  if (!question.trim() || sendButton.disabled) return;
  input.value = "";
  resizeInput();
  submitQuestion(question);
});

document.querySelectorAll(".suggestion").forEach((button) => {
  button.addEventListener("click", () => {
    input.value = button.dataset.question || "";
    resizeInput();
    input.focus();
  });
});

newChatButton.addEventListener("click", () => {
  conversation.replaceChildren();
  const panel = document.createElement("div");
  panel.className = "welcome-panel";
  panel.innerHTML = `
    <div class="welcome-icon" aria-hidden="true">
      <svg viewBox="0 0 24 24"><path d="M4 5.5h16v11H9l-5 3v-3z"/><path d="M8 9h8M8 12.5h5"/></svg>
    </div>
    <h2>Start with a question</h2>
    <p>Your request is checked against the internal knowledge base first. External search is used only when internal evidence is insufficient.</p>
    <div class="suggestion-list" aria-label="Example questions">
      <button class="suggestion" type="button" data-question="How do I reset my company password?"><span><strong>Password reset</strong><small>Account access and recovery</small></span><span aria-hidden="true">→</span></button>
      <button class="suggestion" type="button" data-question="I cannot connect to the company VPN. How can I troubleshoot it?"><span><strong>VPN troubleshooting</strong><small>Connectivity and remote access</small></span><span aria-hidden="true">→</span></button>
      <button class="suggestion" type="button" data-question="What should I do if my MFA authentication is not working?"><span><strong>MFA assistance</strong><small>Authentication and security</small></span><span aria-hidden="true">→</span></button>
    </div>`;
  conversation.appendChild(panel);
  panel.querySelectorAll(".suggestion").forEach((button) => {
    button.addEventListener("click", () => {
      input.value = button.dataset.question || "";
      resizeInput();
      input.focus();
    });
  });
  renderSource("");
  renderTrace([]);
  renderCitations([]);
  detailsState.textContent = "IDLE";
  input.focus();
});

function resizeInput() {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 180)}px`;
}
input.addEventListener("input", resizeInput);
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});
