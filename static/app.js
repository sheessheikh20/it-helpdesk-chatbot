// Frontend logic for IT Helpdesk Assistant

const chatMessages = document.getElementById("chat-messages");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const welcomeBox = document.getElementById("welcome-box");
const suggestionsGrid = document.getElementById("suggestions-grid");
const topicsUl = document.getElementById("topics-ul");
const statMessages = document.getElementById("stat-messages");
const statResolved = document.getElementById("stat-resolved");
const btnClear = document.getElementById("btn-clear");
const btnClearMobile = document.getElementById("btn-clear-mobile");
const btnExport = document.getElementById("btn-export");

let history = [];
let totalMessages = 0;
let resolvedCount = 0;

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

function formatBotText(text) {
    let safe = escapeHtml(text);
    safe = safe.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    safe = safe.replace(/`([^`]+)`/g, "<code>$1</code>");
    safe = safe.replace(/\n/g, "<br>");
    return safe;
}

function updateStats() {
    statMessages.textContent = totalMessages;
    const rate = totalMessages ? Math.round((resolvedCount / totalMessages) * 100) : 0;
    statResolved.textContent = `${rate}%`;
    btnExport.classList.toggle("d-none", history.length === 0);
}

function appendMessage(role, content, timestamp, intent = "") {
    welcomeBox.classList.add("d-none");

    const row = document.createElement("div");
    row.className = `msg-row ${role}`;

    const wrap = document.createElement("div");
    wrap.className = "msg-wrap";

    const bubble = document.createElement("div");
    bubble.className = `bubble ${role}`;
    bubble.innerHTML = role === "bot" ? formatBotText(content) : escapeHtml(content);

    const meta = document.createElement("div");
    meta.className = "msg-meta";
    meta.textContent = role === "bot" && intent ? `${timestamp} · ${intent}` : timestamp;

    wrap.appendChild(bubble);
    wrap.appendChild(meta);
    row.appendChild(wrap);
    chatMessages.appendChild(row);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function renderFollowUps(followUps) {
    const oldRow = document.getElementById("followup-row");
    if (oldRow) oldRow.remove();

    if (!followUps || followUps.length === 0) return;

    const row = document.createElement("div");
    row.id = "followup-row";
    row.className = "followup-row";

    followUps.forEach((text) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "followup-btn";
        btn.textContent = text;
        btn.addEventListener("click", () => sendMessage(text));
        row.appendChild(btn);
    });

    chatMessages.appendChild(row);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function sendMessage(text) {
    const trimmed = text.trim();
    if (!trimmed) return;

    const now = new Date().toTimeString().slice(0, 5);
    totalMessages += 1;
    appendMessage("user", trimmed, now);
    history.push({ role: "user", content: trimmed, timestamp: now });
    updateStats();

    try {
        const res = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: trimmed, history }),
        });
        const data = await res.json();

        if (!res.ok) {
            appendMessage("bot", data.error || "Something went wrong.", now);
            return;
        }

        appendMessage("bot", data.response, data.timestamp, data.intent);
        history.push({
            role: "assistant",
            content: data.response,
            intent: data.intent,
            response: data.response,
            timestamp: data.timestamp,
        });

        if (!["default", "greeting", "farewell", "thanks"].includes(data.intent)) {
            resolvedCount += 1;
        }

        updateStats();
        renderFollowUps(data.follow_ups);
    } catch {
        appendMessage("bot", "Could not reach the server. Please check if Flask is running.", now);
    }
}

async function loadInitialData() {
    const res = await fetch("/api/init");
    const data = await res.json();

    suggestionsGrid.innerHTML = "";
    data.suggestions.forEach((q) => {
        const col = document.createElement("div");
        col.className = "col-12 col-sm-6";
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "suggestion-btn";
        btn.textContent = q;
        btn.addEventListener("click", () => sendMessage(q));
        col.appendChild(btn);
        suggestionsGrid.appendChild(col);
    });

    if (topicsUl.children.length === 0) {
        data.topics.forEach((topic) => {
            const li = document.createElement("li");
            li.className = "py-1";
            li.textContent = `• ${topic}`;
            topicsUl.appendChild(li);
        });
    }
}

function clearChat() {
    history = [];
    totalMessages = 0;
    resolvedCount = 0;
    updateStats();

    const rows = chatMessages.querySelectorAll(".msg-row, #followup-row");
    rows.forEach((el) => el.remove());

    welcomeBox.classList.remove("d-none");
    loadInitialData();
}

function exportChat() {
    const lines = history.map((turn) => {
        const who = turn.role === "user" ? "You" : "Bot";
        return `[${turn.timestamp || ""}] ${who}: ${turn.content}`;
    });
    const blob = new Blob([lines.join("\n")], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "helpdesk_chat.txt";
    a.click();
    URL.revokeObjectURL(url);
}

chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const val = chatInput.value;
    chatInput.value = "";
    sendMessage(val);
});

btnClear.addEventListener("click", clearChat);
btnClearMobile.addEventListener("click", clearChat);
btnExport.addEventListener("click", exportChat);

loadInitialData();

