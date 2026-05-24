#!/usr/bin/env python3
ref = """Perkins, M., Furze, L., Roe, J. and MacVaugh, J. (2025) 'Reimagining the Artificial Intelligence Assessment Scale: a refined framework for educational assessment', Journal of University Teaching and Learning Practice. Available at: https://open-publishing.org/journals/index.php/jutlp/article/view/1707"""

import re

# Simulating the detection logic step by step
text = ref
text_lower = text.lower()

# Check patterns in order
print("Checking patterns in order:")

# 1. STRONG Journal pattern
if re.search(r"['\"].*?['\"]\s*,\s*\*?[A-Z][^,]+['\"]?\s*,?\s*\d+\s*\(\s*\d+\s*\)", text):
    print("1. Strong journal pattern MATCH")
else:
    print("1. Strong journal pattern NO MATCH")

# 2. Book chapter
if re.search(r"'.*?',?\s+in\s+[A-Z][a-z]+,\s*[A-Z]", text_lower) and ('ed.' in text_lower or 'eds.' in text_lower):
    print("2. Book chapter pattern MATCH")
else:
    print("2. Book chapter pattern NO MATCH")

# 3. Online first journal  
if re.search(r"'[^']+'\s*,\s+[A-Z][^.,]+\.\s+Available\s+at:", text):
    has_doi = 'doi' in text_lower or re.search(r'10\.\d{4,}', text)
    if has_doi:
        print(f"3. Online first pattern MATCH (has_doi={has_doi})")
    else:
        print(f"3. Online first pattern MATCH but NO DOI (has_doi={has_doi})")
else:
    print("3. Online first pattern NO MATCH")

# 4. Available at website
if 'available at' in text_lower:
    has_journal_markers = re.search(r"'.+'\s*,\s+[A-Z]", text) is not None
    has_vol_issue = re.search(r'\d+\s*\(\s*\d+\s*\)', text) is not None
    has_pages = 'pp.' in text_lower
    
    if not (has_journal_markers and (has_vol_issue or has_pages)):
        print(f"4. Website pattern MATCH (journal={has_journal_markers}, vol={has_vol_issue}, pages={has_pages})")
    else:
        print(f"4. Website pattern NO MATCH (journal={has_journal_markers}, vol={has_vol_issue}, pages={has_pages})")
