#!/usr/bin/env python3
import re

refs = [
    ("Kim", "Kim, J., Hong, L. and Yoon, A. (2025) 'University students' self-assessment of data literacy: A validation study', PLOS ONE. doi: 10.1371/journal.pone.0322104"),
    ("Wang", "Wang, Y., Wang, H., Wang, S., Wind, S.A. and Gill, C. (2024) 'A systematic review and meta-analysis of self-determination-theory-based interventions in the education context', Learning and Motivation, 87, 102015. doi: 10.1016/j.lmot.2024.102015"),
    ("Seung", "Seung, Y. and Basham, J.D. (2024) 'Cognitive Offloading in the Age of Generative AI: What Does It Mean for Students With Learning Disabilities?', Journal of Learning Disabilities. doi: 10.1177/0731948726143913"),
]

# From _detect_type - the patterns that should match
patterns = [
    ("Volume/issue", r'[A-Z][a-zA-Z\s]+"?\,?\s*\d+\s*\(\s*\d+\s*\)'),
    ("Quote+Journal+Vol", r"['\"].*?['\"]\s*,\s*\*?[A-Z][^,]+['\"]?\s*,?\s*\d+\s*\(\s*\d+\s*\)"),
    ("Online first DOI", r"'[^']+'\s*,\s+[A-Z][^.,]+\.\s+Available\s+at:"),
    ("Online first URL", r"'[^']+'\s*,\s+[A-Z][^.,]+\.\s+https?://"),
]

for name, ref in refs:
    print(f"\n=== {name} ===")
    print(f"Input: {ref[:80]}...")
    
    for pat_name, pattern in patterns:
        match = re.search(pattern, ref, re.IGNORECASE)
        print(f"  {pat_name}: {bool(match)}")
        if match:
            print(f"    Matched: {match.group(0)[:50]}...")
    
    # Check for simple journal signals
    has_year = bool(re.search(r'\(\d{4}\)', ref))
    has_quoted_title = "'" in ref
    has_comma_after_title = bool(re.search(r"'[^']+'\s*,", ref))
    
    print(f"  Basics: year={has_year}, quoted_title={has_quoted_title}, comma_after={has_comma_after_title}")
