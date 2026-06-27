/* ─────────────────────────────────────────
   LexAI — Enhanced Frontend (app.js v2.0)
   Features: Auth, history, admin dashboard, bookmarks
───────────────────────────────────────── */

// ── Tab Switching ──────────────────────────────────────────────

function showTab(name) {
  document.querySelectorAll(".tab-section").forEach(s => s.classList.remove("active"));
  document.querySelectorAll(".pill").forEach(p => p.classList.remove("active"));
  document.getElementById(`tab-${name}`).classList.add("active");
  event.target.classList.add("active");
  
  // Load dynamic content
  if (name === "history") loadQueryHistory();
  if (name === "profile") loadUserProfile();
  if (name === "admin") loadAdminDashboard();
}

// ── Authentication & User Menu ──────────────────────────────────

async function checkAuth() {
  try {
    const user = await apiClient.getCurrentUser();
    document.getElementById("authButtons").style.display = "none";
    document.getElementById("userDropdown").style.display = "block";
    document.getElementById("userBtn").textContent = `👤 ${user.username}`;
    
    // Show history and admin tabs if available
    document.getElementById("historyTab").style.display = "inline-block";
    if (user.is_admin) {
      document.getElementById("adminTab").style.display = "inline-block";
    }
  } catch {
    document.getElementById("authButtons").style.display = "flex";
    document.getElementById("userDropdown").style.display = "none";
  }
}

function toggleUserMenu() {
  const menu = document.getElementById("userMenu");
  menu.style.display = menu.style.display === "none" ? "block" : "none";
}

function logout() {
  apiClient.logout();
}

// ── Fill sample question ──────────────────────────────────────

function fillSample(el) {
  document.getElementById("queryInput").value = el.textContent;
  document.getElementById("queryInput").focus();
}

// ── Ask Question ──────────────────────────────────────────────

async function askQuestion() {
  const query = document.getElementById("queryInput").value.trim();
  if (!query) { showToast("Please enter a question."); return; }

  if (!apiClient.accessToken) {
    showToast("Please sign in first");
    window.location.href = "pages/login.html";
    return;
  }

  setLoader(true);
  hideAnswer();

  try {
    const res = await apiClient.ask(query, 3);
    renderAnswer(res);
  } catch (err) {
    console.warn("Query failed:", err.message);
    showToast("Error: " + err.message);
  } finally {
    setLoader(false);
  }
}

// ── Render Answer ─────────────────────────────────────────────

function renderAnswer(data) {
  const card = document.getElementById("answerCard");
  const answerEl = document.getElementById("answerText");
  const sourcesEl = document.getElementById("sourcesList");

  answerEl.textContent = "";
  sourcesEl.innerHTML = "";

  typewrite(answerEl, data.answer || "No answer returned.", 18);

  (data.sources || []).forEach((src, i) => {
    const score = src.score ?? (0.92 - i * 0.08);
    const pct = Math.round(score * 100);

    const item = document.createElement("div");
    item.className = "source-item";
    item.innerHTML = `
      <div class="source-label">📌 Source ${i + 1} — ${escHtml(src.doc || "Legal Document")} ${src.page ? `· Page ${src.page}` : ""}</div>
      <div class="source-text">${escHtml(src.text || "")}</div>
      <div class="source-score">
        <div class="score-bar-bg">
          <div class="score-bar-fill" style="width:0%" data-pct="${pct}"></div>
        </div>
        <span class="score-label">${pct}% match</span>
      </div>
    `;
    sourcesEl.appendChild(item);
  });

  card.classList.remove("hidden");

  setTimeout(() => {
    document.querySelectorAll(".score-bar-fill").forEach(bar => {
      bar.style.width = bar.dataset.pct + "%";
    });
  }, 100);
}

// ── Typewriter ─────────────────────────────────────────────────

function typewrite(el, text, speed = 20) {
  el.textContent = "";
  let i = 0;
  const interval = setInterval(() => {
    el.textContent += text[i];
    i++;
    if (i >= text.length) clearInterval(interval);
  }, speed);
}

// ── Copy Answer ────────────────────────────────────────────────

function copyAnswer() {
  const text = document.getElementById("answerText").textContent;
  navigator.clipboard.writeText(text).then(() => showToast("Answer copied!"));
}

// ── File Upload ────────────────────────────────────────────────

let selectedFile = null;

function handleFile(event) {
  const file = event.target.files[0];
  if (file) setFile(file);
}

function handleDrop(event) {
  event.preventDefault();
  const file = event.dataTransfer.files[0];
  if (file) setFile(file);
  document.getElementById("dropZone").classList.remove("drag-over");
}

function setFile(file) {
  selectedFile = file;
  const info = document.getElementById("fileInfo");
  info.textContent = `✓ ${file.name}  (${formatBytes(file.size)})`;
  info.classList.remove("hidden");
}

async function ingestDocument() {
  if (!selectedFile) { showToast("Please select a file first."); return; }
  if (!apiClient.accessToken) { showToast("Please sign in first"); return; }

  const status = document.getElementById("ingestStatus");
  status.innerHTML = "⏳ Uploading and indexing document…";
  status.classList.remove("hidden");

  try {
    const data = await apiClient.uploadDocument(selectedFile);
    status.innerHTML = `
      ✅ <strong>Indexed successfully!</strong><br/>
      Chunks created: <span class="mono">${data.chunks_count}</span><br/>
      You can now query this document in the <em>Ask Law</em> tab.
    `;
    selectedFile = null;
    document.getElementById("fileInfo").classList.add("hidden");
    showToast("Document indexed!");
  } catch (err) {
    status.innerHTML = `❌ Error: ${err.message}`;
  }
}

// ── Query History ──────────────────────────────────────────────

async function loadQueryHistory() {
  try {
    const history = await apiClient.getQueryHistory();
    const historyList = document.getElementById("historyList");
    historyList.innerHTML = "";

    if (history.length === 0) {
      historyList.innerHTML = "<p style='color: var(--text-muted)'>No queries yet</p>";
      return;
    }

    history.forEach(q => {
      const item = document.createElement("div");
      item.className = "query-card glass-card";
      item.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: start; gap: 12px;">
          <div style="flex: 1;">
            <p style="color: var(--text-secondary); font-size: 0.9rem; margin-bottom: 8px;"><strong>Query:</strong> ${escHtml(q.query_text.substring(0, 100))}</p>
            <p style="color: var(--text-muted); font-size: 0.85rem;">${new Date(q.created_at).toLocaleString()}</p>
          </div>
          <button onclick="toggleHistoryBookmark('${q.id}')" style="padding: 6px 12px; background: ${q.is_bookmarked ? 'var(--gold-dim)' : 'rgba(255,255,255,0.04)'}; border: 1px solid var(--glass-border); color: var(--text-primary); border-radius: 6px; cursor: pointer;">
            ⭐ ${q.is_bookmarked ? 'Saved' : 'Save'}
          </button>
        </div>
      `;
      historyList.appendChild(item);
    });
  } catch (err) {
    console.error("Failed to load history:", err);
  }
}

async function toggleHistoryBookmark(queryId) {
  try {
    await apiClient.toggleBookmark(queryId);
    loadQueryHistory();
    showToast("Bookmark updated");
  } catch (err) {
    showToast("Error: " + err.message);
  }
}

// ── User Profile ───────────────────────────────────────────────

async function loadUserProfile() {
  try {
    const user = await apiClient.getCurrentUser();
    const docs = await apiClient.listDocuments(0, 5);
    
    const profileInfo = document.getElementById("profileInfo");
    profileInfo.innerHTML = `
      <div>
        <p style="color: var(--text-secondary);"><strong>Username:</strong> ${escHtml(user.username)}</p>
        <p style="color: var(--text-secondary);"><strong>Email:</strong> ${escHtml(user.email)}</p>
        <p style="color: var(--text-secondary);"><strong>Full Name:</strong> ${escHtml(user.full_name || "N/A")}</p>
        <p style="color: var(--text-secondary);"><strong>Status:</strong> ${user.is_active ? "✅ Active" : "❌ Inactive"}</p>
      </div>
      <div>
        <p style="color: var(--gold);"><strong>Your Documents (${docs.length})</strong></p>
        ${docs.map(d => `<div style="color: var(--text-muted); font-size: 0.9rem;">• ${escHtml(d.title)} (${d.chunks_count} chunks)</div>`).join("")}
      </div>
    `;
  } catch (err) {
    console.error("Failed to load profile:", err);
  }
}

// ── Admin Dashboard ────────────────────────────────────────────

async function loadAdminDashboard() {
  try {
    const stats = await apiClient.getSystemStats();
    
    const statsContent = document.getElementById("statsContent");
    statsContent.innerHTML = `
      <p><strong>Total Users:</strong> ${stats.users.total_users}</p>
      <p><strong>Total Documents:</strong> ${stats.documents.total_documents}</p>
      <p><strong>Indexed Chunks:</strong> ${stats.documents.total_chunks}</p>
      <p><strong>Total Queries:</strong> ${stats.queries.total_queries}</p>
      <p><strong>Avg Query Time:</strong> ${stats.queries.avg_execution_time_ms.toFixed(2)}ms</p>
    `;

    const docs = await apiClient.listAllDocuments(0, 5);
    const docsContent = document.getElementById("docsContent");
    docsContent.innerHTML = `
      ${docs.map(d => `<div style="margin-bottom: 8px;">
        <strong>${escHtml(d.title)}</strong> (${d.chunks_count} chunks) - ${d.status}
      </div>`).join("")}
    `;
  } catch (err) {
    console.error("Failed to load admin dashboard:", err);
  }
}

// ── UI Helpers ─────────────────────────────────────────────────

function setLoader(on) {
  document.getElementById("loader").classList.toggle("hidden", !on);
}
function hideAnswer() {
  document.getElementById("answerCard").classList.add("hidden");
}
function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  setTimeout(() => t.classList.add("hidden"), 2800);
}
function escHtml(str) {
  return str.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}
function formatBytes(bytes) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1048576) return (bytes/1024).toFixed(1) + " KB";
  return (bytes/1048576).toFixed(1) + " MB";
}

// ── Initialize ──────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
  // Check authentication
  checkAuth();
  
  const zone = document.getElementById("dropZone");
  if (zone) {
    zone.addEventListener("dragover", () => zone.classList.add("drag-over"));
    zone.addEventListener("dragleave", () => zone.classList.remove("drag-over"));
  }

  document.getElementById("queryInput")?.addEventListener("keydown", e => {
    if (e.key === "Enter" && e.ctrlKey) askQuestion();
  });
  
  // Close user menu when clicking outside
  document.addEventListener("click", (e) => {
    if (!e.target.closest("#userDropdown")) {
      document.getElementById("userMenu").style.display = "none";
    }
  });
});
