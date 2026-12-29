export default function HomePage({ onLaunch, health, theme, onToggleTheme }) {
  const isReady = health?.status === "ok";

  return (
    <div className="home-shell">
      <nav className="home-nav">
        <div className="brand">
          <div className="brand-logo" aria-hidden="true">D</div>
          <span className="brand-name">DocChat</span>
        </div>
        <div className="header-actions">
          <span className={`status-pill ${isReady ? "online" : "warming"}`}>
            <span className="status-dot" />
            {isReady ? "Engine Ready" : "Waking up backend..."}
          </span>
          <button
            type="button"
            className="btn-theme"
            onClick={onToggleTheme}
            title="Toggle light/dark theme"
          >
            {theme === "light" ? "🌙 Dark" : "☀️ Light"}
          </button>
        </div>
      </nav>

      <header className="hero">
        <span className="hero-eyebrow">Local-First • Free • Citation-Backed RAG</span>
        <h1>Turn Dense PDFs into Instant, Cited Answers.</h1>
        <p className="hero-sub">
          DocChat extracts, embeds, and searches your PDFs locally with{" "}
          <strong>all-MiniLM-L6-v2</strong> and <strong>FAISS</strong>—giving you
          grounded answers with page-level evidence and confidence scores, without paid APIs.
        </p>
        <div className="hero-cta">
          <button type="button" className="btn-primary-lg" onClick={onLaunch}>
            Open Workspace →
          </button>
          <span className="cta-note">
            {isReady
              ? `Backend warm • ${health.indexed_chunks} chunks indexed`
              : "Warming up the ML model in the background while you read..."}
          </span>
        </div>
      </header>

      <section className="pitch-grid">
        <article className="pitch-card">
          <h3>The Problem</h3>
          <p>
            Finding exact answers inside 30+ page manuals, job notifications, or research
            papers is slow—and generic chatbots hallucinate without telling you which page
            a claim came from.
          </p>
        </article>
        <article className="pitch-card">
          <h3>How DocChat Solves It</h3>
          <p>
            Every PDF is split into focused 250-token passages, indexed locally in FAISS, and
            queried using hybrid semantic + keyword scoring so paraphrased questions still
            find the right passage.
          </p>
        </article>
        <article className="pitch-card">
          <h3>Verified Grounding</h3>
          <p>
            Every response shows the exact retrieved passages, page numbers, and match
            confidence (High, Likely, or Weak). If the answer isn&apos;t in the PDF, DocChat
            says so instead of guessing.
          </p>
        </article>
      </section>

      <section className="pipeline-card">
        <h2>Under the Hood</h2>
        <div className="pipeline-steps">
          <div className="step-box">
            <span className="step-num">1</span>
            <strong>Ingest</strong>
            <span>pypdf + SQLite metadata</span>
          </div>
          <span className="step-arrow" aria-hidden="true">→</span>
          <div className="step-box">
            <span className="step-num">2</span>
            <strong>Embed &amp; Search</strong>
            <span>MiniLM-L6-v2 + FAISS hybrid</span>
          </div>
          <span className="step-arrow" aria-hidden="true">→</span>
          <div className="step-box">
            <span className="step-num">3</span>
            <strong>Synthesize</strong>
            <span>Groq / Ollama + LRU cache</span>
          </div>
          <span className="step-arrow" aria-hidden="true">→</span>
          <div className="step-box">
            <span className="step-num">4</span>
            <strong>Cite</strong>
            <span>Page snippets &amp; match %</span>
          </div>
        </div>
        <div className="metrics-row">
          <span><strong>100%</strong> Top-5 Retrieval Hit Rate (20-Q eval)</span>
          <span><strong>94%</strong> Backend Test Coverage (22 tests)</span>
          <span><strong>\$0</strong> Cost (Groq Free Tier / Local Ollama)</span>
        </div>
      </section>
    </div>
  );
}
