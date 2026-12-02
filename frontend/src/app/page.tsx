import Converter from "@/components/converter";
import { ArrowDown, ArrowUpRight, Asterisk, Check, FileText } from "lucide-react";

export default function Home() {
  return (
    <div className="site-shell">
      <a href="#workspace" className="skip-link">Skip to converter</a>
      <header className="site-header">
        <a href="#" className="wordmark" aria-label="Pdf2Md home"><Asterisk size={30} strokeWidth={1.5} aria-hidden="true" /><span>Pdf<span className="wordmark-accent">2</span>Md <span className="wordmark-descriptor">PDF to Markdown</span></span></a>
        <nav aria-label="Main navigation"><a href="#how-it-works" className="quiet-link">How it works</a><a href="#workspace" className="header-cta">Open the studio <ArrowUpRight size={15} aria-hidden="true" /></a></nav>
      </header>
      <main>
        <section className="hero" aria-labelledby="hero-title">
          <div className="hero-copy">
            <p className="eyebrow"><span className="accent-dash" /> A little less format. A little more freedom.</p>
            <h1 id="hero-title">Your words.<br /><em>A new canvas.</em></h1>
            <p className="hero-description">Give your PDFs room to become something new. Transform documents into clean, editable Markdown, ready for your next idea.</p>
            <a href="#workspace" className="hero-link">Make room for your words <ArrowDown size={16} aria-hidden="true" /></a>
            <div className="hero-notes"><span><Check size={13} aria-hidden="true" /> No account needed</span><span><Check size={13} aria-hidden="true" /> Yours to edit & export</span></div>
          </div>
          <div className="document-art" aria-hidden="true">
            <span className="art-index">A STUDY IN SIMPLICITY / 001</span><div className="art-orbit" />
            <div className="paper-back"><span>PDF</span><div /><div /><div /><div /></div>
            <div className="paper-front">
              <div className="paper-top"><Asterisk size={21} strokeWidth={1} /><span>THE EDITABLE EDITION</span></div>
              <span className="paper-number">01 —</span><p>Good ideas<br />deserve<br /><em>open space.</em></p>
              <div className="paper-rule" /><span className="paper-code"># A fresh perspective<br /><br />Less friction.<br />More possibility.</span>
              <div className="paper-bottom"><span>PLAIN TEXT. POSSIBILITIES.</span><span>.md ↗</span></div>
            </div>
            <span className="art-caption">Same words. A different kind of possibility.</span>
          </div>
        </section>
        <div id="workspace" className="workspace-heading"><div><p className="eyebrow">THE WORKSPACE</p><h2>From page to possibility.</h2></div><p>One document. A fresh start.</p></div>
        <Converter />
        <section id="how-it-works" className="how-section" aria-labelledby="how-title">
          <div className="how-intro"><p className="eyebrow">A SIMPLE PROCESS</p><h2 id="how-title">Less between you<br />and your ideas.</h2></div>
          <div className="process-step"><span>01 /</span><h3>Bring your document</h3><p>Choose a PDF with selectable text. Up to 10 MiB and 50 pages.</p></div>
          <div className="process-step"><span>02 /</span><h3>Make it your own</h3><p>Review the conversion, refine the Markdown, and preview your changes.</p></div>
          <div className="process-step"><span>03 /</span><h3>Take it anywhere</h3><p>Copy or download your words. Ready for your notes, docs, or next project.</p></div>
        </section>
        <div className="limitation-note"><FileText size={17} aria-hidden="true" /><p>Made for text-based PDFs. Images are omitted, scanned pages need OCR, and complex layouts may need a little editing.</p></div>
      </main>
      <footer className="site-footer"><span>Pdf2Md <span className="footer-muted">A little space for your words.</span></span><span>PDF in. Possibility out.</span></footer>
    </div>
  );
}
