"use client";

import * as Tabs from "@radix-ui/react-tabs";
import { ArrowDownToLine, ArrowRight, ArrowUpRight, Check, Code2, Copy, FileText, LoaderCircle, ShieldCheck, UploadCloud, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

type Conversion = {
  filename: string;
  markdown: string;
  page_count: number;
  warnings: { code: string; pages: number[]; message: string }[];
};

export default function Converter() {
  const input = useRef<HTMLInputElement>(null);
  const running = useRef(false);
  const [file, setFile] = useState<File>();
  const [result, setResult] = useState<Conversion>();
  const [markdown, setMarkdown] = useState("");
  const [savedMarkdown, setSavedMarkdown] = useState("");
  const [busy, setBusy] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const unsaved = !!result && markdown !== savedMarkdown;
  const pagesWithoutText = new Set(result?.warnings.filter((warning) => warning.code === "NO_EXTRACTABLE_TEXT").flatMap((warning) => warning.pages)).size;

  useEffect(() => {
    if (!unsaved) return;
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [unsaved]);

  function mayDiscard() {
    return !unsaved || window.confirm("Discard your unexported Markdown edits? Copy or download them first to keep them.");
  }

  function clear() {
    if (running.current || !mayDiscard()) return;
    setFile(undefined);
    setResult(undefined);
    setMarkdown("");
    setSavedMarkdown("");
    setError("");
    setNotice("");
  }

  function choose(files: FileList | null) {
    if (running.current || !files?.length) return;
    const next = files[0];
    if (files.length !== 1 || !/\.pdf$/i.test(next.name)) {
      setError("Choose one PDF file.");
      return;
    }
    if (next.size === 0 || next.size > 10 * 1024 * 1024) {
      setError("Choose a nonempty PDF no larger than 10 MiB.");
      return;
    }
    if (!mayDiscard()) return;
    setResult(undefined);
    setMarkdown("");
    setSavedMarkdown("");
    setNotice("");
    setError("");
    setFile(next);
  }

  async function convert() {
    if (!file || running.current || !mayDiscard()) return;
    running.current = true;
    setBusy(true);
    setError("");
    setNotice("");
    // Keep the previous draft available if a retry fails.
    try {
      const body = new FormData();
      body.append("file", file);
      const response = await fetch("/api/v1/convert", {
        method: "POST", body, signal: AbortSignal.timeout(65000),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => null);
        setError(data?.error?.message ?? (response.status === 413
          ? "Choose a PDF no larger than 10 MiB."
          : "The server could not convert this file. Try again."));
        return;
      }
      const data: Conversion = await response.json();
      setResult(data);
      setMarkdown(data.markdown);
      setSavedMarkdown(data.markdown);
      setNotice("Markdown is ready. Review and edit before exporting.");
    } catch (cause) {
      setError(cause instanceof DOMException && cause.name === "TimeoutError"
        ? "Conversion timed out. Try a smaller PDF."
        : "Could not reach the converter. Check your connection and try again.");
    } finally {
      running.current = false;
      setBusy(false);
    }
  }

  async function copy() {
    if (!result) return;
    try {
      await navigator.clipboard.writeText(markdown);
      setSavedMarkdown(markdown);
      setNotice("Markdown copied.");
    } catch {
      setNotice("Clipboard unavailable. Switch to Edit source to select the Markdown.");
    }
  }

  function download() {
    if (!result) return;
    const url = URL.createObjectURL(new Blob([markdown], { type: "text/markdown;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = result.filename;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    setSavedMarkdown(markdown);
    setNotice("Markdown download started.");
  }

  return (
    <div className="converter-grid">
      <section aria-labelledby="upload-title" className="panel upload-panel">
        <div className="panel-heading"><div><span className="section-index">01 / THE ORIGINAL</span><h3 id="upload-title">Start with a PDF.</h3></div><UploadCloud size={21} strokeWidth={1.4} aria-hidden="true" /></div>
        <div
          onDragOver={(event) => { event.preventDefault(); if (!busy) setDragging(true); }}
          onDragLeave={(event) => { if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDragging(false); }}
          onDrop={(event) => { event.preventDefault(); setDragging(false); choose(event.dataTransfer.files); }}
          className={"dropzone" + (dragging ? " dragging" : "")}
        >
          <div className="upload-document" aria-hidden="true"><FileText size={30} strokeWidth={1.2} /><span>PDF</span></div>
          {file ? <div className="selected-file"><span title={file.name}>{file.name}</span><button type="button" className="icon-button" aria-label="Remove selected file" disabled={busy} onClick={clear}><X size={16} aria-hidden="true" /></button></div>
            : <p className="dropzone-title">A place for your pages.</p>}
          <p className="dropzone-description">{file ? `${(file.size / 1024).toFixed(1)} KiB · Ready to convert` : "Drag & drop a PDF, or browse your files."}</p>
          <input ref={input} type="file" accept=".pdf,application/pdf" hidden onChange={(event) => { choose(event.currentTarget.files); event.currentTarget.value = ""; }} />
          <button type="button" className="button button-secondary" disabled={busy} onClick={() => input.current?.click()}>{file ? "Change file" : "Browse files"}<ArrowUpRight size={14} aria-hidden="true" /></button>
          <span className="file-limits">PDF ONLY <span>·</span> 10 MiB MAX <span>·</span> 50 PAGES</span>
        </div>
        {error && <p role="alert" className="error-message">{error}</p>}
        <button type="button" disabled={!file || busy} className="button button-primary convert-button" onClick={convert}>{busy ? <><LoaderCircle size={17} className="motion-safe:animate-spin" aria-hidden="true" /> Converting…</> : <>Convert to Markdown <ArrowRight size={17} aria-hidden="true" /></>}</button>
        <p className="privacy-note"><ShieldCheck size={15} aria-hidden="true" /> Files are processed temporarily, then removed.</p>
      </section>
      <section aria-labelledby="output-title" className="panel output-panel" aria-busy={busy}>
        <div className="panel-heading"><div><span className="section-index">02 / THE NEW EDITION</span><h3 id="output-title">Your words, reimagined.</h3></div><span className={"status-badge" + (result ? " ready" : "")}>{busy ? "Processing" : result ? "Ready to review" : "Awaiting your PDF"}</span></div>
        {result ? <>
          <div className="result-summary"><span><Check size={14} aria-hidden="true" /> {result.page_count} source {result.page_count === 1 ? "page" : "pages"}</span><span>{result.page_count - pagesWithoutText} with text</span><span>{pagesWithoutText} without text</span></div>
          {result.warnings.map((warning) => <p key={warning.code} className="warning-message">{warning.code === "NO_EXTRACTABLE_TEXT" ? `No selectable text on pages ${warning.pages.join(", ")}. These may be blank or need OCR. Review the original PDF.` : warning.message}</p>)}
          <Tabs.Root defaultValue="preview">
            <div className="editor-toolbar"><Tabs.List aria-label="Output format" className="tabs-list"><Tabs.Trigger value="preview" className="tab">Preview</Tabs.Trigger><Tabs.Trigger value="source" className="tab"><Code2 size={14} aria-hidden="true" /> Edit source</Tabs.Trigger></Tabs.List><span className="edit-status">{unsaved ? "Unexported edits" : markdown !== result.markdown ? "Edits exported" : ".md / UTF-8"}</span></div>
            <Tabs.Content value="preview" className="preview output"><Markdown skipHtml disallowedElements={["img"]} remarkPlugins={[remarkGfm]} components={{ a: (props) => <a href={props.href} target="_blank" rel="noopener noreferrer">{props.children}</a> }}>{markdown}</Markdown></Tabs.Content>
            <Tabs.Content value="source"><label className="sr-only" htmlFor="markdown-editor">Edit Markdown</label><textarea id="markdown-editor" className="output source-editor" value={markdown} disabled={busy} spellCheck={false} onChange={(event) => { setMarkdown(event.target.value); setNotice(""); }} aria-describedby="memory-note" /></Tabs.Content>
          </Tabs.Root>
          <div className="output-actions"><button type="button" className="button button-secondary" disabled={busy} onClick={copy}><Copy size={15} aria-hidden="true" />Copy</button><button type="button" className="button button-primary" disabled={busy} onClick={download}><ArrowDownToLine size={15} aria-hidden="true" />Download .md</button></div>
          <p id="memory-note" className="memory-note">Kept in this browser tab only. Copy or download to keep your work before reloading.</p>
        </> : <div className="output-empty"><div className="empty-mark" aria-hidden="true">M<span>↓</span></div><p>Your next draft starts here.</p><span>Convert a document to preview, refine,<br />and take your words somewhere new.</span><div className="empty-caption"><span /><span>READY WHEN YOU ARE</span><span /></div></div>}
        <p role="status" className="notice">{busy ? "Conversion in progress. This can take a moment." : notice}</p>
      </section>
    </div>
  );
}
