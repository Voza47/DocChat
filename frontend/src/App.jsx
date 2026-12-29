import { useEffect, useState } from "react";
import { askQuestion, deleteDocument, getHealth, listDocuments, uploadDocument } from "./api.js";
import ChatBox from "./components/ChatBox.jsx";
import DocumentList from "./components/DocumentList.jsx";
import HomePage from "./components/HomePage.jsx";
import UploadArea from "./components/UploadArea.jsx";

export default function App() {
  const [view, setView] = useState("home");
  const [documents, setDocuments] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [messages, setMessages] = useState([]);
  const [health, setHealth] = useState(null);
  const [isWaking, setIsWaking] = useState(true);
  const [isLoadingDocs, setIsLoadingDocs] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [isAsking, setIsAsking] = useState(false);
  const [error, setError] = useState("");
  const [theme, setTheme] = useState(() => localStorage.getItem("docchat-theme") || "light");

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("docchat-theme", theme);
  }, [theme]);

  const checkHealth = async () => {
    try {
      const h = await getHealth();
      if (h?.status === "ok") {
        setHealth(h);
        setIsWaking(false);
        return true;
      }
    } catch {
      // Backend still waking up or unreachable
    }
    return false;
  };

  const refreshData = async () => {
    setIsLoadingDocs(true);
    try {
      const [docs, healthData] = await Promise.all([
        listDocuments(),
        getHealth().catch(() => null),
      ]);
      setDocuments(docs);
      if (healthData?.status === "ok") {
        setHealth(healthData);
        setIsWaking(false);
      } else {
        setHealth((prev) => prev || { status: "ok", model_loaded: true, indexed_chunks: docs.length });
        setIsWaking(false);
      }
    } catch (err) {
      if (view === "workspace" && !isWaking) {
        setError(err.message || "Failed to load documents.");
      }
    } finally {
      setIsLoadingDocs(false);
    }
  };

  // Pre-warm backend on load; poll every 4s while waking (Render free tier cold start ~30-60s), then every 15s if offline
  useEffect(() => {
    refreshData();
    const startedAt = Date.now();
    const timer = setInterval(async () => {
      const ok = await checkHealth();
      if (ok) {
        clearInterval(timer);
      } else if (Date.now() - startedAt > 75000) {
        setIsWaking(false);
      }
    }, 4000);
    return () => clearInterval(timer);
  }, []);

  const markOnlineAndSync = () => {
    setIsWaking(false);
    setHealth((prev) => prev || { status: "ok", model_loaded: true, indexed_chunks: documents.length });
    checkHealth();
  };

  const handleUpload = async (file) => {
    setError("");
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Only PDF files are supported.");
      return;
    }
    setIsUploading(true);
    try {
      const created = await uploadDocument(file);
      setDocuments((prev) => [created, ...prev]);
      markOnlineAndSync();
    } catch (err) {
      setError(err.message || "Upload failed.");
    } finally {
      setIsUploading(false);
    }
  };

  const handleDelete = async (docId) => {
    setError("");
    setDeletingId(docId);
    try {
      await deleteDocument(docId);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
      setSelectedIds((prev) => prev.filter((id) => id !== docId));
      markOnlineAndSync();
    } catch (err) {
      setError(err.message || "Delete failed.");
    } finally {
      setDeletingId(null);
    }
  };

  const handleToggleSelect = (docId) => {
    setSelectedIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  };

  const handleAsk = async (question) => {
    setError("");
    setIsAsking(true);
    try {
      const result = await askQuestion(question, selectedIds.length ? selectedIds : null);
      setMessages((prev) => [
        ...prev,
        { question, answer: result.answer, sources: result.sources || [] },
      ]);
      markOnlineAndSync();
    } catch (err) {
      setError(err.message || "Failed to get answer.");
    } finally {
      setIsAsking(false);
    }
  };

  const toggleTheme = () => setTheme((t) => (t === "light" ? "dark" : "light"));

  const statusClass =
    health?.status === "ok" ? "online" : isWaking ? "warming" : "offline";
  const statusText =
    health?.status === "ok"
      ? `Online • ${health.indexed_chunks} chunks`
      : isWaking
      ? "Waking up backend..."
      : "Backend offline";

  if (view === "home") {
    return (
      <HomePage
        onLaunch={() => {
          setError("");
          setView("workspace");
          refreshData();
        }}
        health={health}
        theme={theme}
        onToggleTheme={toggleTheme}
      />
    );
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <div className="brand-logo" aria-hidden="true">D</div>
          <div>
            <h1>DocChat</h1>
            <p className="subtitle">Local-first PDF Q&amp;A Assistant with Citations</p>
          </div>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className="btn-theme"
            onClick={() => setView("home")}
          >
            ← Overview
          </button>
          <span
            className={`status-pill ${statusClass}`}
            onClick={checkHealth}
            title="Click to refresh backend status"
            style={{ cursor: "pointer" }}
          >
            <span className="status-dot" />
            {statusText}
          </span>
          <button
            type="button"
            className="btn-theme"
            onClick={toggleTheme}
            title="Toggle light/dark theme"
          >
            {theme === "light" ? "🌙 Dark" : "☀️ Light"}
          </button>
        </div>
      </header>

      {error && (
        <div className="error-banner" role="alert">
          <span>{error}</span>
          <button type="button" onClick={() => setError("")} aria-label="Dismiss error">
            ×
          </button>
        </div>
      )}

      <main className="layout">
        <aside className="sidebar">
          <UploadArea onUpload={handleUpload} isUploading={isUploading} />
          <DocumentList
            documents={documents}
            selectedIds={selectedIds}
            onToggleSelect={handleToggleSelect}
            onClearSelection={() => setSelectedIds([])}
            onDelete={handleDelete}
            deletingId={deletingId}
            isLoading={isLoadingDocs}
          />
        </aside>

        <section className="main-pane">
          <ChatBox
            onAsk={handleAsk}
            onClearChat={() => setMessages([])}
            messages={messages}
            isAsking={isAsking}
            disabled={documents.length === 0}
            selectedCount={selectedIds.length}
          />
        </section>
      </main>
    </div>
  );
}
