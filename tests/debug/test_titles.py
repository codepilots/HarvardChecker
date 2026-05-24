#!/usr/bin/env python3
import re

test_refs = [
    ("Kim", "Kim, J., Hong, L. and Yoon, A. (2025) 'University students' self-assessment of data literacy: A validation study', PLOS ONE. doi: 10.1371/journal.pone.0322104"),
    ("Wang", "Wang, Y., Wang, H., Wang, S., Wind, S.A. and Gill, C. (2024) 'A systematic review and meta-analysis of self-determination-theory-based interventions in the education context', Learning and Motivation, 87, 102015. doi: 10.1016/j.lmot.2024.102015"),
    ("Seung", "Seung, Y. and Basham, J.D. (2024) 'Cognitive Offloading in the Age of Generative AI: What Does It Mean for Students With Learning Disabilities?', Journal of Learning Disabilities. doi: 10.1177/0731948726143913"),
]

# Current pattern
pattern = r"'([^']+)'\s*,\s+([A-Z][A-Za-z\s]+?)(?=\s*,\s*\d+\s*\(|\.\s*\(|\.\s+Available|\s+https?://|\s+doi:|\.$|$)"

for name, ref in test_refs:
    print(f"\n=== {name} ===")
    
    # Get what's after year
    year_match = re.search(r'\(\d{4}\)\s*', ref)
    if not year_match:
        print("No year found!")
        continue
    
    remaining = ref[year_match.end():]
    print(f"After year: {remaining[:70]}...")
    
    match = re.search(pattern, remaining)
    if match:
        print(f"TITLE: {match.group(1)[:40]}...")
        print(f"JOURNAL: {match.group(2).strip()}")
    else:
        print("NO MATCH")
        
        # Try simpler patterns
        simple = re.search(r"'([^']+)'\s*,\s+([A-Z][^,]+)", remaining)
        if simple:
            print(f"  Simple match: '{simple.group(1)[:30]}' -> '{simple.group(2).strip()}'")
