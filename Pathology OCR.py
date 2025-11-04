import re
import pdfplumber
import pytesseract
from pdf2image import convert_from_path
import pandas as pd
from pathlib import Path

def extract_text(pdf_path):
    text = ""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for p in pdf.pages:
                txt = p.extract_text()
                if txt:
                    text += txt + "\n"
    except:
        pass

    if not text.strip():  # fallback to OCR
        for img in convert_from_path(pdf_path):
            text += pytesseract.image_to_string(img)
    return text

def clean_text(t):
    t = t.lower()
    t = re.sub(r'[\r\n]+', '\n', t)
    t = re.sub(r'\s{2,}', ' ', t)
    return t

def extract_blocks_and_stains(text):
    """
    Extract multiple blocks and their stains.
    Returns a list of dicts.
    """

    # Identify case number
    case_match = re.search(r'(?:case|study id|accession number)[\s#:]*([a-z0-9-]+)', text)
    case_no = case_match.group(1).strip() if case_match else None

    # Tissue type
    tissue_match = re.search(r'(?:tissue|specimen\s*type)[:\s]*(.+?)(?:\n|$)', text)
    tissue_type = tissue_match.group(1).strip() if tissue_match else None

    # --- Extract all block IDs ---
    blocks = re.findall(r'(?:\bblock\b(?!s))[\s#:]*([a-z0-9-]+)', text)

    # --- Extract stains with associated blocks ---
    stains_section = re.findall(r'(?:stain|ihc|h[&and]*e|special stains?)[:\s]*(.+?)(?:\n\n|$)', text, re.DOTALL)
    stain_text = " ".join(stains_section)

    # Normalize stain terms
    stains_found = re.findall(r'\b(h[&and]*e|ihc|unstained|trichrome|pas|gms|cd\d+|ck\d+)\b', stain_text, re.IGNORECASE)
    stains = sorted(set([s.upper() for s in stains_found]))

    # If multiple blocks, assume same stains unless specified
    results = []
    for blk in blocks or ["N/A"]:
        results.append({
            "case_number": case_no,
            "block_id": blk,
            "stains": ", ".join(stains) if stains else "N/A",
            "tissue_type": tissue_type
        })
    return results


pdf_dir = Path("pathology/file/path")
records = []
for pdf in pdf_dir.glob("*.pdf"):
    txt = clean_text(extract_text(pdf))
    block_data = extract_blocks_and_stains(txt)
    for item in block_data:
        item["file"] = pdf.name
        records.append(item)

df = pd.DataFrame(records)
df.to_csv("multi_block_stain_extraction.csv", index=False)
print(df.head())
