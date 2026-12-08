# Evaluation Note Drafter

Turns a pitch deck plus analyst notes into a first-draft **Venture Catalysts Evaluation Note** (.docx) in the house template: logo and snapshot table, numbered sections (Company Overview → Founding Team → Product & Technology → Market → Business Model & Traction → Commercial Strategy → Funding Rounds → Key Risks) and Investment Rationale last.

## Use
Open `index.html` (or the GitHub Pages site), then:
1. Enter the company name (website, location, sector and ask are optional).
2. Drop the deck (PDF works best: slides are read as images too) plus any DOCX/XLSX/CSV/TXT data room files, and paste call notes.
3. Pick a provider and paste its API key: **Google Gemini** (default `gemini-4-argon`), **OpenAI** (`gpt-6-sol`) or **Anthropic Claude** (`claude-sonnet-5-5`). The model name is editable. The key stays in your browser and is sent only to that provider's API. Optional web search uses each provider's own search tool (Google Search, OpenAI web search, Claude web search).
4. **Draft the note** → **Download .docx**. Use **Revise the draft** for follow-up changes.

The page also lists open diligence questions (not written into the Word file).

## Visuals
With *Add explanatory visuals* on (default), the draft includes 2–4 exhibits placed beside the text they explain: a **flow** (how the company creates value), **layers** (technology or business stack), **hub** (company and its stakeholders), **timeline** (milestones and roadmap) or **matrix** (competitive positioning). They're drawn in the house navy and rose colours and embedded in the .docx as images with numbered captions. To drop one, hover over it in the preview and click *Remove visual*.

## Style examples
The public build ships **without** past notes, because they hold confidential deal terms. For the closest match to house style, upload one or two past notes (.docx) under *Past notes as style examples* each time you draft.

## Build
```
cd tools
python3 build_assets.py . past_note_1.docx past_note_2.docx   # template.docx + exemplars.json (gitignored)
python3 assemble.py ../index.html --public                     # public build, no past notes
python3 assemble.py index.html                                 # private build with past notes embedded; do not commit
```
Everything runs in the browser (JSZip, pdf.js, SheetJS from cdnjs). The Word file is built by filling the original template's XML, so fonts, numbering, table styles and the logo match the team's notes.
