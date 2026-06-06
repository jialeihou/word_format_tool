import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { CheckCircle2, Download, FileText, Loader2, Save, Settings2, UploadCloud, XCircle } from "lucide-react";

import { downloadUrl, fetchSettings, formatFiles, saveSettings } from "./api.js";
import { flattenStyleRows, updateMargin, updateParagraph, updateStyle } from "./settings.js";
import "./styles.css";

function App() {
  const [settings, setSettings] = useState(null);
  const [settingsState, setSettingsState] = useState("idle");
  const [files, setFiles] = useState([]);
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const [isDragging, setIsDragging] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);

  useEffect(() => {
    fetchSettings()
      .then(setSettings)
      .catch((err) => setError(err.message));
  }, []);

  const styleRows = useMemo(() => flattenStyleRows(settings), [settings]);
  const canProcess = files.length > 0 && settings && !isProcessing;

  function addFiles(fileList) {
    const accepted = Array.from(fileList).filter((file) => /\.(docx|doc)$/i.test(file.name));
    setFiles((current) => [...current, ...accepted]);
    if (accepted.length !== fileList.length) {
      setError("已忽略非 .docx/.doc 文件。");
    } else {
      setError("");
    }
    setJob(null);
  }

  async function handleSaveSettings() {
    setSettingsState("saving");
    try {
      const saved = await saveSettings(settings);
      setSettings(saved);
      setSettingsState("saved");
      window.setTimeout(() => setSettingsState("idle"), 1200);
    } catch (err) {
      setSettingsState("idle");
      setError(err.message);
    }
  }

  async function handleProcess() {
    setIsProcessing(true);
    setError("");
    try {
      const result = await formatFiles(files);
      setJob(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsProcessing(false);
    }
  }

  return (
    <main className="app-shell">
      <section className="settings-panel">
        <div className="panel-heading">
          <div>
            <h1>Word 格式规范化</h1>
            <p>本机批量套用公文格式</p>
          </div>
          <Settings2 aria-hidden="true" />
        </div>

        {!settings ? (
          <div className="loading-line">
            <Loader2 className="spin" size={18} /> 正在读取规范
          </div>
        ) : (
          <>
            <div className="section-title">字体与行距</div>
            <div className="style-list">
              {styleRows.map((row) => (
                <div className="style-row" key={row.key}>
                  <label>{row.label}</label>
                  <input
                    value={row.font}
                    onChange={(event) => setSettings(updateStyle(settings, row.key, "font", event.target.value))}
                    aria-label={`${row.label}字体`}
                  />
                  <input
                    type="number"
                    min="5"
                    max="72"
                    value={row.size_pt}
                    onChange={(event) => setSettings(updateStyle(settings, row.key, "size_pt", event.target.value))}
                    aria-label={`${row.label}字号`}
                  />
                  {"line_spacing_pt" in row ? (
                    <input
                      type="number"
                      min="10"
                      max="80"
                      value={row.line_spacing_pt}
                      onChange={(event) => setSettings(updateStyle(settings, row.key, "line_spacing_pt", event.target.value))}
                      aria-label={`${row.label}行距`}
                    />
                  ) : (
                    <span className="muted-cell">-</span>
                  )}
                </div>
              ))}
            </div>

            <div className="section-title">段落设置</div>
            <div className="paragraph-grid">
              <label>
                <span>正文首行缩进 字符</span>
                <input
                  type="number"
                  step="0.5"
                  min="0"
                  max="8"
                  value={settings.paragraph?.first_line_indent_chars ?? 2}
                  onChange={(event) => setSettings(updateParagraph(settings, "first_line_indent_chars", event.target.value))}
                />
              </label>
            </div>

            <div className="section-title">页边距 cm</div>
            <div className="margin-grid">
              {[
                ["top", "上"],
                ["bottom", "下"],
                ["left", "左"],
                ["right", "右"],
              ].map(([key, label]) => (
                <label key={key}>
                  <span>{label}</span>
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    value={settings.margins_cm[key]}
                    onChange={(event) => setSettings(updateMargin(settings, key, event.target.value))}
                  />
                </label>
              ))}
            </div>

            <button className="primary-action" onClick={handleSaveSettings}>
              <Save size={18} />
              {settingsState === "saving" ? "保存中" : settingsState === "saved" ? "已保存" : "保存规范"}
            </button>
          </>
        )}
      </section>

      <section className="workspace">
        <div className="workspace-header">
          <div>
            <h2>批量处理</h2>
            <p>.doc 会先通过本机 LibreOffice 转换为 .docx</p>
          </div>
          {job?.job_id ? (
            <a className="download-button" href={downloadUrl(job.job_id)}>
              <Download size={18} /> 下载结果
            </a>
          ) : null}
        </div>

        <div
          className={`drop-zone ${isDragging ? "is-dragging" : ""}`}
          onDragOver={(event) => {
            event.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={(event) => {
            event.preventDefault();
            setIsDragging(false);
            addFiles(event.dataTransfer.files);
          }}
        >
          <UploadCloud size={34} />
          <strong>拖入 Word 文件</strong>
          <span>或点击选择多个 .docx / .doc 文档</span>
          <input type="file" multiple accept=".doc,.docx" onChange={(event) => addFiles(event.target.files)} />
        </div>

        {error ? <div className="error-banner">{error}</div> : null}

        <div className="queue-header">
          <span>文件队列</span>
          <button onClick={() => setFiles([])} disabled={!files.length || isProcessing}>
            清空
          </button>
        </div>

        <div className="file-list">
          {files.length === 0 ? (
            <div className="empty-state">尚未选择文件</div>
          ) : (
            files.map((file, index) => {
              const result = job?.files?.find((item) => item.name === file.name);
              return <FileRow file={file} key={`${file.name}-${index}`} result={result} />;
            })
          )}
        </div>

        <button className="process-button" disabled={!canProcess} onClick={handleProcess}>
          {isProcessing ? <Loader2 className="spin" size={18} /> : <FileText size={18} />}
          {isProcessing ? "正在处理" : "开始规范化"}
        </button>
      </section>
    </main>
  );
}

function FileRow({ file, result }) {
  const status = result?.status ?? "pending";
  return (
    <div className="file-row">
      <FileText size={20} />
      <div>
        <strong>{file.name}</strong>
        <span>{formatBytes(file.size)}</span>
        {result?.error ? <em>{result.error}</em> : null}
      </div>
      <StatusIcon status={status} />
    </div>
  );
}

function StatusIcon({ status }) {
  if (status === "completed") return <CheckCircle2 className="ok" size={20} />;
  if (status === "failed") return <XCircle className="bad" size={20} />;
  return <span className="pending-dot" />;
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

createRoot(document.getElementById("root")).render(<App />);
