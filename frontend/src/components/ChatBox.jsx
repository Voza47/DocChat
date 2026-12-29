import { useEffect, useRef, useState } from "react";

const STARTER_PROMPTS = [
  "Summarize the main points of this document.",
  "What are the key technologies or tools mentioned?",
  "What limits or constraints are specified?",
];

function renderInline(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return (
        <code key={idx} className="inline-code">
          {part.slice(1, -1)}
        </code>
      );
    }
    return part;
  });
}

function FormattedAnswer({ text }) {
  const lines = (text || "").split(/\r?\n/);
  const blocks = [];
  let listItems = [];
  let listType = null;

  const flushList = () => {
    if (listItems.length > 0) {
      const Tag = listType === "ol" ? "ol" : "ul";
      blocks.push(
        <Tag key={`list-${blocks.length}`} className="answer-list">
          {listItems.map((item, i) => (
            <li key={i}>{renderInline(item)}</li>
          ))}
        </Tag>
      );
      listItems = [];
      listType = null;
    }
  };

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      flushList();
      continue;
    }

    const bulletMatch = line.match(/^[-*•]\s+(.*)$/);
    const numMatch = line.match(/^\d+\.\s+(.*)$/);
    const headingMatch = line.match(/^#{1,3}\s+(.*)$/);

    if (headingMatch) {
      flushList();
      blocks.push(
        <h4 key={`h-${blocks.length}`} className="answer-heading">
          {renderInline(headingMatch[1])}
        </h4>
      );
    } else if (bulletMatch) {
      if (listType && listType !== "ul") flushList();
      listType = "ul";
      listItems.push(bulletMatch[1]);
    } else if (numMatch) {
      if (listType && listType !== "ol") flushList();
      listType = "ol";
      listItems.push(numMatch[1]);
    } else {
      flushList();
      blocks.push(
        <p key={`p-${blocks.length}`} className="answer-paragraph">
          {renderInline(line)}
        </p>
      );
    }
  }
  flushList();

  return <div className="answer-body">{blocks}</div>;
}

export default function ChatBox({
  onAsk,
  onClearChat,
  messages,
  isAsking,
  disabled,
  selectedCount,
}) {
  const [question, setQuestion] = useState("");
  const [expandedSources, setExpandedSources] = useState({});
  const [copiedIdx, setCopiedIdx] = useState(null);
  const endRef = useRef(null);

  useEffect(() => {
    if (messages.length > 0) {
      const lastIdx = messages.length - 1;
      setExpandedSources((prev) => ({ ...prev, [`${lastIdx}-0`]: true }));
    }
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isAsking]);

  const toggleSource = (key) => {
    setExpandedSources((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const toggleAllForMessage = (mIdx, count) => {
    const allOpen = Array.from({ length: count }, (_, i) => expandedSources[`${mIdx}-${i}`]).every(Boolean);
    const next = { ...expandedSources };
    for (let i = 0; i < count; i++) {
      next[`${mIdx}-${i}`] = !allOpen;
    }
    setExpandedSources(next);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || isAsking) return;
    onAsk(trimmed);
    setQuestion("");
  };

  const handleCopy = async (text, idx) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedIdx(idx);
      setTimeout(() => setCopiedIdx(null), 1500);
    } catch {
      // Clipboard unavailable in non-HTTPS contexts
    }
  };

  return (
    <section className="card chat-card">
      <div className="section-header chat-header">
        <div>
          <h2>Ask Your Documents</h2>
          <span className="hint-inline">
            {selectedCount > 0
              ? `Searching ${selectedCount} selected document(s)`
              : "Searching all uploaded documents"}
          </span>
        </div>
        {messages.length > 0 && (
          <button type="button" className="btn-ghost" onClick={onClearChat}>
            Clear chat
          </button>
        )}
      </div>

      <div className="messages">
        {messages.length === 0 && !isAsking && (
          <div className="empty-chat">
            <div className="empty-chat-icon" aria-hidden="true">💬</div>
            <h3>Ready to answer with citations</h3>
            <p className="muted">
              {disabled
                ? "Upload a PDF on the left to index it, then ask any question below."
                : "Ask a question below or try one of these starters:"}
            </p>
            {!disabled && (
              <div className="starter-chips">
                {STARTER_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    className="starter-chip"
                    onClick={() => onAsk(prompt)}
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {messages.map((msg, mIdx) => (
          <div key={mIdx} className="qa-block">
            <div className="question-bubble">
              <span className="role-tag">You</span>
              <span>{msg.question}</span>
            </div>
            <div className="answer-bubble">
              <div className="answer-header">
                <span className="role-tag assistant">DocChat</span>
                <button
                  type="button"
                  className="btn-copy"
                  onClick={() => handleCopy(msg.answer, mIdx)}
                >
                  {copiedIdx === mIdx ? "Copied!" : "Copy"}
                </button>
              </div>
              <FormattedAnswer
                text={msg.answer || "I could not find the answer in the provided documents."}
              />
              {msg.sources && msg.sources.length > 0 && (
                <div className="sources-section">
                  <div className="sources-header-row">
                    <span className="sources-label">
                      Retrieved Evidence ({msg.sources.length} passages)
                    </span>
                    <button
                      type="button"
                      className="btn-link"
                      onClick={() => toggleAllForMessage(mIdx, msg.sources.length)}
                    >
                      {Array.from(
                        { length: msg.sources.length },
                        (_, i) => expandedSources[`${mIdx}-${i}`]
                      ).every(Boolean)
                        ? "Collapse all"
                        : "Expand all"}
                    </button>
                  </div>
                  <div className="source-cards">
                    {msg.sources.map((src, sIdx) => {
                      const key = `${mIdx}-${sIdx}`;
                      const isOpen = Boolean(expandedSources[key]);
                      const pct = Math.max(0, Math.min(100, Math.round((src.score || 0) * 100)));
                      const tier =
                        pct >= 50
                          ? { cls: "high", label: "High match" }
                          : pct >= 25
                          ? { cls: "likely", label: "Likely" }
                          : { cls: "low", label: "Low" };
                      return (
                        <div key={key} className="source-card-wrap">
                          <button
                            type="button"
                            className={`source-card ${isOpen ? "active" : ""}`}
                            onClick={() => toggleSource(key)}
                          >
                            <span className="source-file">{src.filename}</span>
                            <span className="source-page">p.{src.page}</span>
                            {pct > 0 && (
                              <span className={`source-score ${tier.cls}`}>
                                {pct}% • {tier.label}
                              </span>
                            )}
                          </button>
                          {isOpen && (
                            <div className="source-snippet">
                              <p>{src.snippet}</p>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}

        {isAsking && (
          <div className="loading-banner">
            <span className="spinner" aria-hidden="true" />
            <span>Searching documents and generating answer...</span>
          </div>
        )}
        <div ref={endRef} />
      </div>

      <form className="ask-form" onSubmit={handleSubmit}>
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder={
            disabled
              ? "Upload a PDF first to ask questions..."
              : "Ask a question about your uploaded PDFs..."
          }
          disabled={isAsking}
        />
        <button type="submit" disabled={isAsking || !question.trim()}>
          {isAsking ? "Asking..." : "Ask"}
        </button>
      </form>
    </section>
  );
}
