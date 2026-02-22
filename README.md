# 🧾 AI Invoice Extractor

Extract structured data from any invoice or receipt instantly using local AI.
**No API key. No cloud. 100% free and private.**

---

## What it does

Drop any invoice image or PDF → get clean structured data → export to Excel / CSV / JSON

Supports: JPG, PNG, PDF, handwritten, printed, any language, any format.

---

## Project Structure

```
invoice_extractor/
├── core/
│   └── extractor.py       # AI extraction engine (LLaVA vision model)
├── exports/
│   └── excel_export.py    # Excel + CSV export
├── api/
│   └── server.py          # FastAPI backend
├── ui/
│   └── index.html         # Web interface
├── cli.py                 # Command-line tool
└── requirements.txt
```

---

## Setup

### 1. Install Python dependencies
```powershell
pip install -r requirements.txt
```

### 2. Install Ollama + LLaVA (free vision AI)
```powershell
# Install Ollama from https://ollama.com/download/windows
# Then pull the vision model:
ollama pull llava
```

### 3. Run the web app

**Terminal 1 — Backend:**
```powershell
uvicorn api.server:app --reload --port 8000
```

**Terminal 2 — Open the UI:**
```
Open ui/index.html in your browser
```

---

## CLI Usage (no browser needed)

```powershell
# Print extracted data
python cli.py invoice.jpg

# Export to Excel
python cli.py invoice.jpg --format excel

# Export to CSV
python cli.py receipt.png --format csv

# Export to JSON
python cli.py invoice.pdf --format json
```

---

## How it works

```
Invoice Image / PDF
       ↓
  LLaVA Vision Model (local, free)
       ↓
  Structured JSON extraction
       ↓
  Excel / CSV / JSON export
```

LLaVA is a multimodal LLM that can read text from images — like a very smart OCR that also understands context and structure.

---

## Business Model (if you want to productize)

| Plan | Price | Limit |
|------|-------|-------|
| Free | $0 | 10 invoices/month |
| Pro | $9/month | Unlimited |
| Business | $49/month | API access + bulk |

Existing competitors charge $50–200/month for the same thing.