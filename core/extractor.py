"""
core/extractor.py
-----------------
Invoice extractor using:
  1. Tesseract OCR  — fast, accurate text extraction from image
  2. Llama3.2       — structures the raw text into clean JSON

Much faster and more accurate than LLaVA on CPU.

Install Tesseract:
  Windows: https://github.com/UB-Mannheim/tesseract/wiki
  Then: pip install pytesseract
"""

import json
import re
import urllib.request
import urllib.error
from pathlib import Path
from PIL import Image
import io
from dataclasses import dataclass, field
import subprocess
import os

OLLAMA_BASE_URL = "http://localhost:11434"
TEXT_MODEL      = "llama3.2"
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


@dataclass
class LineItem:
    description: str
    quantity:    str
    unit_price:  str
    total:       str


@dataclass
class InvoiceData:
    vendor_name:     str = ""
    vendor_address:  str = ""
    vendor_phone:    str = ""
    vendor_email:    str = ""
    invoice_number:  str = ""
    invoice_date:    str = ""
    due_date:        str = ""
    customer_name:   str = ""
    customer_address:str = ""
    line_items:      list = field(default_factory=list)
    subtotal:        str = ""
    tax:             str = ""
    discount:        str = ""
    total:           str = ""
    currency:        str = ""
    payment_method:  str = ""
    notes:           str = ""
    confidence:      float = 0.0
    raw_text:        str = ""
    error:           str = ""


def check_ollama() -> bool:
    try:
        urllib.request.urlopen(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        return True
    except Exception:
        return False


def list_models() -> list:
    try:
        with urllib.request.urlopen(f"{OLLAMA_BASE_URL}/api/tags", timeout=5) as r:
            return [m["name"] for m in json.loads(r.read()).get("models", [])]
    except Exception:
        return []


def call_llama(prompt: str) -> str:
    url  = f"{OLLAMA_BASE_URL}/api/generate"
    body = json.dumps({
        "model":   TEXT_MODEL,
        "prompt":  prompt,
        "stream":  False,
        "options": {"temperature": 0.0}
    }).encode()
    req = urllib.request.Request(url, data=body,
                                  headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return json.loads(resp.read())["response"]
    except urllib.error.URLError:
        raise ConnectionError("Ollama not running. Run: ollama serve")


def preprocess_image(image: Image.Image) -> Image.Image:
    """
    Preprocess image for better OCR accuracy.
    Handles colored backgrounds, low contrast, small text.
    """
    from PIL import ImageEnhance, ImageFilter

    # Convert to RGB first
    if image.mode != "RGB":
        image = image.convert("RGB")

    # Upscale small images
    w, h = image.size
    if max(w, h) < 1200:
        scale = 1200 / max(w, h)
        image = image.resize((int(w*scale), int(h*scale)), Image.LANCZOS)

    # Convert to grayscale — removes colored backgrounds
    image = image.convert("L")

    # Increase contrast so text stands out
    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(2.5)

    # Sharpen text edges
    enhancer = ImageEnhance.Sharpness(image)
    image = enhancer.enhance(2.0)

    # Light denoise
    image = image.filter(ImageFilter.MedianFilter(size=1))

    return image


def ocr_image(image: Image.Image) -> str:
    try:
        import pytesseract
        if TESSERACT_CMD != "tesseract":
            pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

        # Preprocess for better accuracy
        processed = preprocess_image(image)

        # Try multiple PSM modes and pick the longest result
        results = []
        for psm in [6, 4, 3]:
            try:
                text = pytesseract.image_to_string(processed, config=f"--psm {psm} --oem 3")
                results.append(text.strip())
            except Exception:
                pass

        # Return the most text-rich result
        return max(results, key=len) if results else ""

    except ImportError:
        return _ocr_subprocess(preprocess_image(image))
    except Exception:
        return _ocr_subprocess(preprocess_image(image))

def fix_ocr_errors(text: str) -> str:
    text = re.sub(r'\b(\d{2})1(\d{2})1(\d{4})\b', r'\1/\2/\3', text)
    text = re.sub(r'\bOUE\b', 'DUE', text)
    text = re.sub(r'\bPoe\b|\bSas\b', '', text)
    return text


@dataclass
class InvoiceData:
    vendor_name:     str = ""
    vendor_address:  str = ""
    vendor_phone:    str = ""
    vendor_email:    str = ""
    invoice_number:  str = ""
    invoice_date:    str = ""
    due_date:        str = ""
    customer_name:   str = ""
    customer_address:str = ""
    line_items:      list = field(default_factory=list)
    subtotal:        str = ""
    tax:             str = ""
    discount:        str = ""
    total:           str = ""
    currency:        str = ""
    payment_method:  str = ""
    notes:           str = ""
    confidence:      float = 0.0
    raw_text:        str = ""
    error:           str = ""


def check_ollama() -> bool:
    try:
        urllib.request.urlopen(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        return True
    except Exception:
        return False


def list_models() -> list:
    try:
        with urllib.request.urlopen(f"{OLLAMA_BASE_URL}/api/tags", timeout=5) as r:
            return [m["name"] for m in json.loads(r.read()).get("models", [])]
    except Exception:
        return []


def call_llama(prompt: str) -> str:
    url  = f"{OLLAMA_BASE_URL}/api/generate"
    body = json.dumps({
        "model":   TEXT_MODEL,
        "prompt":  prompt,
        "stream":  False,
        "options": {"temperature": 0.0}
    }).encode()
    req = urllib.request.Request(url, data=body,
                                  headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return json.loads(resp.read())["response"]
    except urllib.error.URLError:
        raise ConnectionError("Ollama not running. Run: ollama serve")


def preprocess_image(image: Image.Image) -> Image.Image:
    """
    Preprocess image for better OCR accuracy.
    Handles colored backgrounds, low contrast, small text.
    """
    from PIL import ImageEnhance, ImageFilter

    # Convert to RGB first
    if image.mode != "RGB":
        image = image.convert("RGB")

    # Upscale small images
    w, h = image.size
    if max(w, h) < 1200:
        scale = 1200 / max(w, h)
        image = image.resize((int(w*scale), int(h*scale)), Image.LANCZOS)

    # Convert to grayscale — removes colored backgrounds
    image = image.convert("L")

    # Increase contrast so text stands out
    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(2.5)

    # Sharpen text edges
    enhancer = ImageEnhance.Sharpness(image)
    image = enhancer.enhance(2.0)

    # Light denoise
    image = image.filter(ImageFilter.MedianFilter(size=1))

    return image


def ocr_image(image: Image.Image) -> str:
    try:
        import pytesseract
        if TESSERACT_CMD != "tesseract":
            pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

        # Preprocess for better accuracy
        processed = preprocess_image(image)

        # Try multiple PSM modes and pick the longest result
        results = []
        for psm in [6, 4, 3]:
            try:
                text = pytesseract.image_to_string(processed, config=f"--psm {psm} --oem 3")
                results.append(text.strip())
            except Exception:
                pass

        # Return the most text-rich result
        return max(results, key=len) if results else ""

    except ImportError:
        return _ocr_subprocess(preprocess_image(image))
    except Exception:
        return _ocr_subprocess(preprocess_image(image))

def fix_ocr_errors(text: str) -> str:
    text = re.sub(r'\b(\d{2})1(\d{2})1(\d{4})\b', r'\1/\2/\3', text)
    text = re.sub(r'\bOUE\b', 'DUE', text)
    text = re.sub(r'\bPoe\b|\bSas\b', '', text)
    return text
def _ocr_subprocess(image: Image.Image) -> str:
    import tempfile
    if image.mode != "RGB":
        image = image.convert("RGB")
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        image.save(f.name)
        tmp_in = f.name
    tmp_out = tmp_in.replace(".png", "_out")
    try:
        subprocess.run([TESSERACT_CMD, tmp_in, tmp_out, "--psm", "6"],
                       capture_output=True, timeout=30)
        out = tmp_out + ".txt"
        if os.path.exists(out):
            with open(out, "r", encoding="utf-8") as f:
                return f.read().strip()
        raise RuntimeError(
            "Tesseract not found!\n"
            "Install from: https://github.com/UB-Mannheim/tesseract/wiki\n"
            "Then run: pip install pytesseract"
        )
    finally:
        for p in [tmp_in, tmp_out + ".txt"]:
            try: os.unlink(p)
            except: pass

def build_prompt(raw_text: str) -> str:
    return f"""Extract invoice data from this text. Return ONLY JSON, nothing else.

TEXT:
{raw_text}

JSON:
{{
  "vendor_name": "",
  "vendor_address": "",
  "vendor_phone": "",
  "vendor_email": "",
  "invoice_number": "",
  "invoice_date": "",
  "due_date": "",
  "customer_name": "",
  "customer_address": "",
  "line_items": [{{"description":"","quantity":"","unit_price":"","total":""}}],
  "subtotal": "",
  "tax": "",
  "discount": "",
  "total": "",
  "currency": "",
  "payment_method": "",
  "notes": "",
  "confidence": 0.9
}}"""


class InvoiceExtractor:

    def extract_from_image(self, image: Image.Image) -> InvoiceData:
        print("  [1/2] Running OCR...")
        try:
            raw_text = ocr_image(image)
        except RuntimeError as e:
            return InvoiceData(error=str(e))

        if len(raw_text.strip()) < 10:
            return InvoiceData(error="OCR got very little text. Check image quality.", confidence=0.1)

        print(f"  [1/2] OCR done — {len(raw_text)} chars")
        print("\n── OCR RAW TEXT ──────────────────────\n")
        raw_text = fix_ocr_errors(raw_text)
        print(raw_text)
        print("\n──────────────────────────────────────\n")
        print("  [2/2] Structuring with Llama3.2...")

        try:
            raw_json = call_llama(build_prompt(raw_text))
        except ConnectionError as e:
            return InvoiceData(error=str(e), raw_text=raw_text)

        try:
            cleaned = raw_json.strip()
            if "```" in cleaned:
                cleaned = "\n".join(l for l in cleaned.split("\n") if not l.strip().startswith("```"))
            start = cleaned.find("{")
            end   = cleaned.rfind("}") + 1
            if start != -1 and end > start:
                cleaned = cleaned[start:end]
            data = json.loads(cleaned)

            line_items = [
                LineItem(
                    description=i.get("description",""),
                    quantity=   i.get("quantity",""),
                    unit_price= i.get("unit_price",""),
                    total=      i.get("total",""),
                )
                for i in data.get("line_items", [])
            ]
            print("  [2/2] Done!")

            return InvoiceData(
                vendor_name     =data.get("vendor_name",""),
                vendor_address  =data.get("vendor_address",""),
                vendor_phone    =data.get("vendor_phone",""),
                vendor_email    =data.get("vendor_email",""),
                invoice_number  =data.get("invoice_number",""),
                invoice_date    =data.get("invoice_date",""),
                due_date        =data.get("due_date",""),
                customer_name   =data.get("customer_name",""),
                customer_address=data.get("customer_address",""),
                line_items      =line_items,
                subtotal        =data.get("subtotal",""),
                tax             =data.get("tax",""),
                discount        =data.get("discount",""),
                total           =data.get("total",""),
                currency        =data.get("currency",""),
                payment_method  =data.get("payment_method",""),
                notes           =data.get("notes",""),
                confidence      =float(data.get("confidence",0.8)),
                raw_text        =raw_text,
            )
        except json.JSONDecodeError:
            return InvoiceData(raw_text=raw_text,
                               error="Could not parse JSON — raw text saved",
                               confidence=0.3)

    def extract_from_bytes(self, file_bytes: bytes, filename: str) -> InvoiceData:
        suffix = Path(filename).suffix.lower()
        if suffix in [".jpg",".jpeg",".png",".webp",".bmp"]:
            return self.extract_from_image(Image.open(io.BytesIO(file_bytes)))
        elif suffix == ".pdf":
            return self._pdf_bytes(file_bytes)
        return InvoiceData(error=f"Unsupported file: {suffix}")

    def extract_from_file(self, path: str) -> InvoiceData:
        suffix = Path(path).suffix.lower()
        if suffix in [".jpg",".jpeg",".png",".webp",".bmp"]:
            return self.extract_from_image(Image.open(path))
        elif suffix == ".pdf":
            with open(path,"rb") as f:
                return self._pdf_bytes(f.read())
        return InvoiceData(error=f"Unsupported file: {suffix}")

    def _pdf_bytes(self, pdf_bytes: bytes) -> InvoiceData:
        try:
            from pdf2image import convert_from_bytes
            images = convert_from_bytes(pdf_bytes, first_page=1, last_page=1, dpi=200)
            if images:
                return self.extract_from_image(images[0])
            return InvoiceData(error="Could not render PDF")
        except ImportError:
            try:
                import PyPDF2
                reader   = PyPDF2.PdfReader(io.BytesIO(pdf_bytes))
                raw_text = "\n".join(p.extract_text() for p in reader.pages)
                raw_json = call_llama(build_prompt(raw_text))
                cleaned  = raw_json.strip().strip("```json").strip("```")
                data     = json.loads(cleaned)
                return InvoiceData(**{k:v for k,v in data.items()
                                      if k in InvoiceData.__dataclass_fields__})
            except Exception as e:
                return InvoiceData(error=f"PDF failed: {e}")