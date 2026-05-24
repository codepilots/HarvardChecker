#!/usr/bin/env python3
# Test the Pfannkuch reference
ref = """Pfannkuch, M. and Wild, C.J. (2004) 'Towards an understanding of statistical thinking', in Ben-Zvi, D. and Garfield, J. (eds.) The challenge of developing statistical literacy, reasoning and thinking. Dordrecht: Springer, pp. 17–46. Available at: https://doi.org/10.1007/1-4020-2278-6_2"""

import re
text = ref
text_lower = text.lower()

print("Testing book chapter patterns:")

# Pattern 1: "in" before editor with "ed."
p1 = re.search(r"'.*?',?\s+in\s+[A-Z][a-z]+,\s*[A-Z]", text_lower) is not None
print(f"  Pattern 1 (in + editor): {p1}")

# Pattern 2: "ed." or "eds."
p2 = 'ed.' in text_lower or 'eds.' in text_lower
print(f"  Has 'ed.' or 'eds.': {p2}")

# Pattern 3: (ed.) before book title
p3 = re.search(r"\(ed[s]?\.\)", text_lower) is not None
print(f"  Has (ed.) or (eds.): {p3}")

# The full check
chapter_check = re.search(r"'.*?',?\s+in\s+[A-Z][a-z]+,\s*[A-Z]", text_lower) and ('ed.' in text_lower or 'eds.' in text_lower)
print(f"\n  Book chapter detected: {chapter_check}")

# Check what triggers WEBSITE first
print("\nWhat triggers WEBSITE first?")
if 'available at' in text_lower:
    has_journal_markers = re.search(r"'.+'\s*,\s+[A-Z]", text) is not None
    has_vol_issue = re.search(r'\d+\s*\(\s*\d+\s*\)', text) is not None
    has_pages = 'pp.' in text_lower
    
    print(f"  Website check: journal_markers={has_journal_markers}, vol_issue={has_vol_issue}, pages={has_pages}")
    print(f"  Would return WEBSITE: {not (has_journal_markers and (has_vol_issue or has_pages))}")

# Check the online first pattern
if re.search(r"'[^']+'\s*,\s+[A-Z][^.,]+\.\s+Available\s+at:", text):
    print(f"  Online first pattern matched: True")
    has_doi = 'doi' in text_lower or re.search(r'10\.\d{4,}', text)
    has_journal_url = re.search(r'/journals?/', text_lower) or re.search(r'journal|article', text_lower)
    print(f"  has_doi={has_doi}, has_journal_url={has_journal_url}")
else:
    print(f"  Online first pattern matched: False")

from harvard_checker.parser import ReferenceParser
p = ReferenceParser()
result = p.parse(ref)
print(f"\n  Final detected type: {result.ref_type}")
