import re
from typing import Dict, Any, List
from backend.models.models import ATSIssue

# Safe ATS Fonts (common sans-serif and serif fonts that parsers handle well)
SAFE_FONTS = [
    "arial", "calibri", "timesnewroman", "times", "georgia", "helvetica",
    "cambria", "garamond", "bookantiqua", "trebuchet", "verdana", "courier",
    "dejavusans", "liberationsans", "roboto", "lato", "opensans"
]

def check_bimodal_layout(page_words: List[Dict[str, Any]]) -> bool:
    """
    Checks if there are parallel text segments overlapping in vertical (y) space
    but separated horizontally with a gutter in the middle, indicating a multi-column layout.
    """
    if len(page_words) < 30: # Too few words to reliably determine columns
        return False
        
    # Group words into vertical lines/bands by rounding their y0 coordinates to bands of 8px
    lines = {}
    for w in page_words:
        y_band = round(w["y0"] / 8) * 8
        if y_band not in lines:
            lines[y_band] = []
        lines[y_band].append(w)
        
    column_lines_count = 0
    for y_band, words in lines.items():
        if len(words) < 4: # Need at least 4 words to form parallel columns
            continue
            
        sorted_words = sorted(words, key=lambda w: w["x0"])
        
        # Find the maximum gap between adjacent words on the line
        max_gap = 0.0
        gap_idx = -1
        for i in range(len(sorted_words) - 1):
            gap = sorted_words[i+1]["x0"] - sorted_words[i]["x1"]
            if gap > max_gap:
                max_gap = gap
                gap_idx = i
                
        # If the largest gap is substantial (>35px) and leaves at least 2 words on either side
        if max_gap > 35.0 and gap_idx >= 1 and (len(sorted_words) - gap_idx - 1) >= 2:
            column_lines_count += 1
            
    # If we have 5 or more lines with side-by-side elements, it is a multi-column layout
    if column_lines_count >= 5:
        return True
        
    return False

def analyze_ats(parser_results: Dict[str, Any]) -> Dict[str, Any]:
    text = parser_results["text"]
    fonts = parser_results["fonts"]
    has_tables = parser_results["has_tables"]
    image_count = parser_results["image_count"]
    links = parser_results["links"]
    pages_words = parser_results["pages_word_positions"]
    
    issues: List[ATSIssue] = []
    deductions = 0
    
    # 1. Tables check
    if has_tables:
        issues.append(ATSIssue(
            issue_type="Tables Detected",
            detected="Table structures were found in the document.",
            why_problem="Many ATS parsers read tables left-to-right across cell boundaries rather than cells individually, leading to mangled sentences and scrambled content.",
            how_to_fix="Remove tables from the layout. Use simple lists, bold titles, and standard line breaks to separate columns or data."
        ))
        deductions += 15
        
    # 2. Images check
    if image_count > 0:
        issues.append(ATSIssue(
            issue_type="Embedded Images",
            detected=f"Found {image_count} embedded image(s) in the PDF.",
            why_problem="ATS systems cannot parse text embedded inside images (such as progress bars, skill diagrams, or photos). Additionally, profile pictures can trigger automated bias filters.",
            how_to_fix="Delete all images, shapes, charts, and icons. Represent all information (including skills and proficiency) using plain text."
        ))
        deductions += 10
        
    # 3. Two-column layout check
    two_column = False
    for words in pages_words:
        if check_bimodal_layout(words):
            two_column = True
            break
            
    if two_column:
        issues.append(ATSIssue(
            issue_type="Multi-column Layout",
            detected="A bimodal horizontal distribution of text coordinates was detected, indicating multiple columns.",
            why_problem="Many popular ATS systems read PDFs from left to right, scanning straight across columns. This causes paragraphs from column 1 and column 2 to merge into incoherent strings.",
            how_to_fix="Format your resume as a single-column document where text flows sequentially from top to bottom."
        ))
        deductions += 25
        
    # 4. Non-safe fonts check
    non_safe_detected = []
    for font in fonts:
        cleaned_font = "".join(font.split("+")[-1].split("-")[-1]).lower()
        is_safe = False
        for safe in SAFE_FONTS:
            if safe in cleaned_font:
                is_safe = True
                break
        if not is_safe and cleaned_font not in ["", "none", "symbol", "wingdings"]:
            non_safe_detected.append(font)
            
    if non_safe_detected:
        issues.append(ATSIssue(
            issue_type="Exotic/Non-standard Fonts",
            detected=f"Detected non-standard font names: {', '.join(non_safe_detected[:3])}...",
            why_problem="ATS systems rely on standard operating system fonts. Custom, exotic, or decorative web fonts often fail to decode, translating your words into gibberish or symbols.",
            how_to_fix="Convert all text to a universal, ATS-safe font family such as Arial, Calibri, Georgia, Times New Roman, or Helvetica."
        ))
        deductions += 10
        
    # 5. Icons/symbols check
    # Check for symbol/wingdings font families or common icon character sets
    has_symbols = False
    for font in fonts:
        if any(x in font.lower() for x in ["symbol", "wingdings", "webdings", "awesome", "icon"]):
            has_symbols = True
            break
    # Or search for common emoji/unicode symbols in the text
    # e.g. phone receiver, envelope, location marker, github icon
    symbol_matches = re.findall(r"[\u2600-\u27BF\uE000-\uF8FF\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F900-\U0001F9FF]", text)
    if has_symbols or len(symbol_matches) > 3:
        issues.append(ATSIssue(
            issue_type="Icons or Symbols used as Content",
            detected="Symbols or icon-specific fonts were found in the text.",
            why_problem="Icon fonts and symbols are frequently converted into unreadable control characters or wildcards. If you use a phone icon without the word 'Phone', the parser might fail to categorize the number.",
            how_to_fix="Replace graphical icons (like email/phone symbols) with plain text labels such as 'Email:' and 'Phone:'."
        ))
        deductions += 5
        
    # 6. Contact Information check
    has_email = bool(re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text))
    has_phone = bool(re.search(r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b", text))
    
    if not has_email or not has_phone:
        missing_pieces = []
        if not has_email: missing_pieces.append("Email Address")
        if not has_phone: missing_pieces.append("Phone Number")
        
        issues.append(ATSIssue(
            issue_type="Missing Contact Information",
            detected=f"Could not reliably extract: {', '.join(missing_pieces)}.",
            why_problem="If the parser fails to find your email or phone number in the expected formats, recruiters cannot contact you, and the application might be auto-rejected.",
            how_to_fix="Add your email and phone number in standard formats near the very top of your resume."
        ))
        deductions += 20
        
    # 7. Missing portfolio links check
    has_portfolio_link = False
    # Check text
    if any(x in text.lower() for x in ["github.com", "linkedin.com", "portfolio", "behance", "dribbble", "gitlab.com"]):
        has_portfolio_link = True
    # Check link objects
    for link in links:
        uri = link.get("uri", "").lower()
        if any(x in uri for x in ["github.com", "linkedin.com", "portfolio", "behance", "dribbble", "gitlab.com"]):
            has_portfolio_link = True
            break
            
    if not has_portfolio_link:
        issues.append(ATSIssue(
            issue_type="No Live Professional Links",
            detected="No active portfolio links (LinkedIn, GitHub, or personal site) were detected.",
            why_problem="ATS systems screen for social signals and project proof. Candidate profiles without live, clickable links are rated significantly lower in technical roles.",
            how_to_fix="Add a text hyperlink to your LinkedIn profile and/or GitHub repository directly in the contact section."
        ))
        deductions += 10
        
    # 8. Bad section ordering check
    # Check positions of standard section keywords
    keywords = {
        "summary": ["summary", "profile", "objective"],
        "experience": ["experience", "work history", "employment history"],
        "skills": ["skills", "technical skills", "core competencies"],
        "education": ["education", "academic history"]
    }
    
    keyword_positions = {}
    text_lower = text.lower()
    for key, aliases in keywords.items():
        min_pos = len(text_lower)
        for alias in aliases:
            # Match word boundary
            match = re.search(r'\b' + re.escape(alias) + r'\b', text_lower)
            if match:
                min_pos = min(min_pos, match.start())
        if min_pos < len(text_lower):
            keyword_positions[key] = min_pos
            
    # Check order: summary -> experience -> skills -> education
    # Or summary -> skills -> experience -> education.
    # Bad order: education before experience (for experienced candidates) or skills buried at the very bottom (after education).
    # Let's check if experience is after education
    if "education" in keyword_positions and "experience" in keyword_positions:
        if keyword_positions["education"] < keyword_positions["experience"]:
            # Check if candidate has significant experience (we can guess by word count or length of text, 
            # but let's assume they are experienced enough that education should go at the bottom)
            issues.append(ATSIssue(
                issue_type="Non-standard Section Order",
                detected="Education section was placed before the Professional Experience section.",
                why_problem="Standard parser workflows parse experience first to calculate years of relevant work. Placing education first can confuse the chronological analysis of the parser.",
                how_to_fix="Move the Education section to the bottom of the resume, below your Professional Experience section."
            ))
            deductions += 10

    ats_score = max(100 - deductions, 0)
    
    return {
        "ats_score": float(ats_score),
        "ats_issues": issues
    }
