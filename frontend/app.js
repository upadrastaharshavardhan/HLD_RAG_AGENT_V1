const API = window.location.origin + "/api";
let conversationId = null;
const sessionId = crypto.randomUUID();

const chatWindow = document.getElementById("chat-window");
const input = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const agentStatus = document.getElementById("agent-status");
const docStats = document.getElementById("doc-stats");

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 140) + "px";
});
input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); }
});
sendBtn.addEventListener("click", sendMessage);
document.querySelectorAll(".chip").forEach((b) =>
  b.addEventListener("click", () => { input.value = b.dataset.q; sendMessage(); })
);
document.getElementById("btn-refresh").addEventListener("click", loadStats);

function esc(s) {
  return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}

function addMessage(text, isUser=false, sources=[], localHits=[], latency=null) {
  const div = document.createElement("div");
  div.className = `message ${isUser ? "user" : "bot"}`;
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = isUser ? "👤" : "🤖";
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  let html = esc(text).replace(/\*\*(.+?)\*\*/g,"<strong>$1</strong>").replace(/\n/g,"<br>");
  bubble.innerHTML = `<p>${html}</p>`;
  if (sources?.length) {
    bubble.innerHTML += `<div class="meta"><strong>Sources:</strong> ${sources.map(esc).join(", ")}</div>`;
  }
  if (localHits?.length) {
    const names = localHits.map(h => h.filename || h.chunk_id).slice(0,5);
    bubble.innerHTML += `<div class="local-hits">Local hybrid hits: ${names.map(esc).join(", ")}</div>`;
  }
  if (latency != null && !isUser) {
    bubble.innerHTML += `<div class="meta">Latency: ${latency} ms · v2</div>`;
  }
  div.appendChild(avatar); div.appendChild(bubble);
  chatWindow.appendChild(div);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

function showTyping() {
  const d = document.createElement("div");
  d.className = "message bot typing"; d.id = "typing";
  d.innerHTML = `<div class="avatar">🤖</div><div class="bubble">Searching local registry + M365 agent…</div>`;
  chatWindow.appendChild(d);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}
function hideTyping() { document.getElementById("typing")?.remove(); }

async function sendMessage() {
  const text = input.value.trim();
  if (!text) return;
  input.value = ""; input.style.height = "auto";
  sendBtn.disabled = true;
  addMessage(text, true);
  showTyping();
  try {
    const res = await fetch(`${API}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question: text,
        session_id: sessionId,
        conversation_id: conversationId,
        user_id: "web-user",
        include_local_context: true,
      }),
    });
    const data = await res.json();
    hideTyping();
    if (data.conversation_id) conversationId = data.conversation_id;
    addMessage(data.answer || "No response", false, data.sources || [], data.local_hits || [], data.latency_ms);
  } catch (e) {
    hideTyping();
    addMessage("Backend unreachable. Is the server running?", false);
    console.error(e);
  }
  sendBtn.disabled = false;
  input.focus();
}

async function loadHealth() {
  try {
    const r = await fetch(`${API}/health`);
    const d = await r.json();
    if (d.agent_configured) {
      agentStatus.textContent = "● Agent Connected";
      agentStatus.className = "status-badge ok";
    } else {
      agentStatus.textContent = "● Agent Not Configured";
      agentStatus.className = "status-badge err";
    }
  } catch {
    agentStatus.textContent = "● Backend Offline";
    agentStatus.className = "status-badge err";
  }
}

async function loadStats() {
  try {
    const r = await fetch(`${API}/stats`);
    const d = await r.json();
    docStats.innerHTML = `
      <div><strong>${d.documents}</strong> documents</div>
      <div><strong>${d.chunks}</strong> chunks</div>
      <div><strong>${d.queries}</strong> queries</div>
      <div style="margin-top:6px;font-size:0.8rem">Systems: ${(d.systems||[]).slice(0,4).join(", ") || "—"}</div>
    `;
  } catch { docStats.textContent = "Unable to load stats"; }
}

loadHealth();
loadStats();
input.focus();