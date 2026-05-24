#!/usr/bin/env python3

# Test both references with the new pattern
refs = [
    "Zhou, X., Fang, L. and Rajaram, K. (2025) 'Exploring the digital divide among students of diverse demographic backgrounds: a survey of UG students in two private universities in the UK and Singapore', Discover Education. (Cited in SRHE Blog, March 2025.)",
    "Cachat-Rosset, G. and Klarsfeld, A. (2023) 'Diversity, equity, and inclusion in artificial intelligence: an evaluation of guidelines', Applied Artificial Intelligence, 37(1). Available at: https://doi.org/10.1080/08839514.2023.2176618"
]

import re

# The pattern we're using now
pattern = r"'(.*?)'\s*,\s*([A-Z][^.]+?)(?:\s*,?\s*\d+\s*\(|\s*,?\s*Available|\s+doi:|\s+https?://|$)"

for i, ref in enumerate(refs, 1):
    print(f"\n=== Reference {i} ===")
    print(f"Input: {ref[:80]}...")
    
    match = re.search(pattern, ref)
    if match:
        print(f"Match found!")
        print(f"  Group 1 (title): {repr(match.group(1)[:60])}...")
        print(f"  Group 2 (journal): {repr(match.group(2)[:60])}...")
    else:
        print(f"No match found!")
    
    # Try the old pattern
    old_pattern = r"'(.*?)'\s*,\s*([A-Z][^,]+?)"
    match2 = re.search(old_pattern, ref)
    if match2:
        print(f"Old pattern matches:")
        print(f"  Group 1: {repr(match2.group(1)[:40])}...")
        print(f"  Group 2: {repr(match2.group(2)[:40])}...")
