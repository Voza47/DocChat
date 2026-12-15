import { useRef, useState } from "react";

export default function UploadArea({ onUpload, isUploading }) {
  const inputRef = useRef(null);
  const [dragOver, setDragOver] = useState(false);

  const handleFiles = (files) => {
    const file = files?.[0];
    if (!file) return;
    onUpload(file);
  };

  return (
    <section className="card">
      <div className="section-header">
        <h2>Upload PDF</h2>
        <span className="pill-muted">Max 10 MB</span>
      </div>
      <div
        className={`upload-zone ${dragOver ? "drag-over" : ""} ${isUploading ? "uploading" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          handleFiles(e.dataTransfer.files);
        }}
        onClick={() => !isUploading && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            inputRef.current?.click();
          }
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          hidden
          onChange={(e) => {
            handleFiles(e.target.files);
            e.target.value = "";
          }}
        />
        <div className="upload-icon" aria-hidden="true">
          {isUploading ? "⏳" : "📄"}
        </div>
        {isUploading ? (
          <p className="upload-title">Uploading &amp; indexing PDF...</p>
        ) : (
          <>
            <p className="upload-title">
              Drop a PDF here or <strong>click to browse</strong>
            </p>
            <span className="hint">Text is extracted per page &amp; indexed locally</span>
          </>
        )}
      </div>
    </section>
  );
}
