export default function DocumentList({
  documents,
  selectedIds,
  onToggleSelect,
  onClearSelection,
  onDelete,
  deletingId,
  isLoading,
}) {
  return (
    <section className="card">
      <div className="section-header">
        <h2>Documents ({documents.length})</h2>
        {selectedIds.length > 0 && (
          <button
            type="button"
            className="btn-link"
            onClick={onClearSelection}
          >
            Clear filter ({selectedIds.length})
          </button>
        )}
      </div>

      {isLoading ? (
        <div className="skeleton-list">
          <div className="skeleton-item" />
          <div className="skeleton-item" />
        </div>
      ) : documents.length === 0 ? (
        <p className="muted empty-docs">
          No documents uploaded yet. Add a PDF above to start asking questions.
        </p>
      ) : (
        <ul className="doc-list">
          {documents.map((doc) => {
            const checked = selectedIds.includes(doc.id);
            return (
              <li key={doc.id} className={`doc-item ${checked ? "selected" : ""}`}>
                <label className="doc-check">
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => onToggleSelect(doc.id)}
                  />
                  <div className="doc-meta">
                    <span className="doc-name" title={doc.filename}>
                      {doc.filename}
                    </span>
                    <span className="doc-stats">
                      {doc.page_count} {doc.page_count === 1 ? "page" : "pages"} •{" "}
                      {doc.chunk_count} {doc.chunk_count === 1 ? "chunk" : "chunks"}
                    </span>
                  </div>
                </label>
                <button
                  type="button"
                  className="btn-danger"
                  disabled={deletingId === doc.id}
                  onClick={() => onDelete(doc.id)}
                  title="Delete document and rebuild index"
                >
                  {deletingId === doc.id ? "Deleting..." : "Delete"}
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
