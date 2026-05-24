#!/usr/bin/env python3
ref = """Zhou, X., Fang, L. and Rajaram, K. (2025) 'Exploring the digital divide among students of diverse demographic backgrounds: a survey of UG students in two private universities in the UK and Singapore', Discover Education. (Cited in SRHE Blog, March 2025.)"""

import re
text_lower = ref.lower()

# Check patterns
print('Has year in parens:', bool(re.search(r'\(\d{4}\)', ref)))
print('Has quoted title:', bool(re.search(r"'[^']+'", ref)))

# Check what comes after the title
title_match = re.search(r"'([^']+)'\s*,\s+(.+)$", ref)
if title_match:
    print(f"After title: {repr(title_match.group(2)[:50])}")
    
    # Is it just a journal name ending with a period?
    remainder = title_match.group(2).strip()
    print(f"Remainder ends with period: {remainder.endswith('.')}")
    
    # Check if it looks like a journal name (Capitalized Words, perhaps with Education/Review/Journal/etc)
    journal_like = re.search(r'^[A-Z][a-zA-Z\s]+(Education|Review|Journal|Studies|Science)', remainder)
    print(f"Looks journal-like: {bool(journal_like)}")

# The pattern: Author (Year) 'Title', Journal Name.
# No volume, no issue, no DOI, no "Available at" - just a journal name
print()
print('Pattern: Author (Year) "Quoted Title", Journal Name.')
print('This is likely an online-first article with only basic info')
