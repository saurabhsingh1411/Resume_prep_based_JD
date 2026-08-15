"""ATS-safe, single-column resume CSS (embedded in the generated HTML)."""

RESUME_CSS = """
:root { color-scheme: light; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
.resume {
  max-width: 720px;
  margin: 0 auto;
  padding: 28px 40px;
  font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  font-size: 10.5pt;
  line-height: 1.38;
  color: #111;
  background: #fff;
}
.rv-head { text-align: center; margin-bottom: 10px; }
.rv-head h1 {
  font-size: 19pt;
  margin: 0 0 2px;
  letter-spacing: 0.2px;
}
.rv-contact { font-size: 9.5pt; color: #333; }
.rv-section { margin: 8px 0 0; }
.rv-section h2 {
  font-size: 11pt;
  text-transform: uppercase;
  letter-spacing: 0.6px;
  border-bottom: 1.2px solid #111;
  padding-bottom: 2px;
  margin: 0 0 5px;
}
.rv-section p { margin: 2px 0; }
.rv-section ul { margin: 3px 0 4px; padding-left: 18px; }
.rv-section li { margin: 1px 0; }
.rv-exp { margin: 6px 0; }
.rv-exp-head { font-weight: 600; }
.rv-exp-head .rv-right { float: right; font-weight: 400; color: #333; }
.rv-exp-head::after { content: ""; display: block; clear: both; }
@media print {
  body { background: #fff; }
  .resume { max-width: none; padding: 0; }
  .rv-exp-head .rv-right { float: right; }
}
"""
