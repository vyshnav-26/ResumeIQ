import io
import fitz  # PyMuPDF
import pdfplumber
from typing import Dict, Any, List

def parse_pdf(file_bytes: bytes) -> Dict[str, Any]:
    """
    Parses a PDF using PyMuPDF and pdfplumber to extract text, layout details, 
    font names, embedded images, and link annotations.
    """
    results = {
        "text": "",
        "has_tables": False,
        "image_count": 0,
        "fonts": set(),
        "links": [],
        "pages_word_positions": [], # List of list of word coordinate dicts per page
        "raw_text_by_page": []
    }
    
    # 1. PyMuPDF Processing for text, fonts, images, and links
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        for page_idx, page in enumerate(doc):
            # Text extraction
            page_text = page.get_text()
            results["raw_text_by_page"].append(page_text)
            
            # Embedded images count
            results["image_count"] += len(page.get_images(full=True))
            
            # Link annotations check
            page_links = page.get_links()
            for l in page_links:
                if l.get("uri"):
                    # Attempt to extract text within link rect
                    link_text = ""
                    rect = l.get("from")
                    if rect:
                        link_text = page.get_text("text", clip=rect).strip()
                    results["links"].append({
                        "uri": l["uri"],
                        "text": link_text
                    })
            
            # Font extraction and Word positions
            text_dict = page.get_text("dict")
            word_positions = []
            for block in text_dict.get("blocks", []):
                if "lines" in block:
                    for line in block["lines"]:
                        for span in line["spans"]:
                            font_name = span.get("font", "")
                            if font_name:
                                results["fonts"].add(font_name)
                            
                            # Re-construct words with positions if possible
                            # We can also use page.get_text("words") for word positions
                            
            # Get word details for bimodal check
            # format: (x0, y0, x1, y1, "word", block_no, line_no, word_no)
            words = page.get_text("words")
            page_words = []
            for w in words:
                page_words.append({
                    "x0": w[0],
                    "y0": w[1],
                    "x1": w[2],
                    "y1": w[3],
                    "text": w[4]
                })
            results["pages_word_positions"].append(page_words)
            
        results["text"] = "\n".join(results["raw_text_by_page"])
        results["fonts"] = list(results["fonts"])
        doc.close()
    except Exception as e:
        raise ValueError(f"PyMuPDF failed to parse PDF: {e}")
        
    # 2. pdfplumber Processing for table detection
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                tables = page.find_tables()
                if tables:
                    results["has_tables"] = True
                    break
    except Exception as e:
        # If pdfplumber fails, log and continue (fail gracefully)
        print(f"pdfplumber failed to extract tables: {e}")
        
    return results
