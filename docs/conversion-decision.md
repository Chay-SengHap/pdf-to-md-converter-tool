# Conversion engine

The first release uses [pdfplumber](https://github.com/jsvine/pdfplumber) 0.11.11.
Its MIT license and access to line positions, font sizes, and ruled tables fit
the app's selectable-text workflow. PyMuPDF was considered for direct Markdown
output. Its AGPL or commercial licensing makes pdfplumber the default until the
project has a distribution plan that accommodates those terms.

The worker estimates headings and paragraph breaks from font sizes and spacing,
recognizes basic lists, and emits GitHub Flavored Markdown for detected tables.
Table cell text is removed from the surrounding text stream to prevent duplication.
Synthetic fixtures verify headings, Western European characters, lists, table
order, blank pages and invalid inputs. Column order, PDF hyperlink annotations,
complex tables, and fonts without usable character maps may lose fidelity.
Image export and OCR are separate milestones.

The current checks are suitable for local use. Before a public release, test a
wider corpus including multilingual and multicolumn PDFs, measure latency and
peak memory on the target host, and verify the production proxy, quotas and
container limits. The Compose file is for local integration.
