#!/usr/bin/env python3
import re

# The Kim reference with apostrophe in title
kim = "Kim, J., Hong, L. and Yoon, A. (2025) 'University students' self-assessment of data literacy: A validation study', PLOS ONE. doi: 10.1371/journal.pone.0322104"

year_match = re.search(r'\(\d{4}\)\s*', kim)
remaining = kim[year_match.end():]
print("Kim remaining after year:")
print(repr(remaining))
print()

# The pattern ([^']+) will stop at the first '
# So it grabs: 'University students'  (just that apostrophe)
# leaving:  self-assessment...'

# We need to match nested quotes - but that's hard in regex
# Instead, look for the pattern: '...', Journal
# The journal name is always capitalized and followed by a period or comma

# Better: find the last ', ' before a journal-like name
# Journal names contain words, optionally end with period

# Actually, let me look at what we're trying to find
# The pattern should be: 'everything up to ', Journal'
# Journal starts with capital, contains only letters/spaces, may have period at end

# Try: '([^']+(?:'[^']+)*)' - match with internal quotes
pattern1 = r"'([^']+(?:'[^']+)*)'\s*,\s+([A-Z][A-Za-z\s]+?)(?=\.\s+(?:doi|http)|,\s*\d+|\.\s*$|$)"
match = re.search(pattern1, remaining)
if match:
    print(f"Match with nested quote support:")
    print(f"  Title: {match.group(1)}")
    print(f"  Journal: {match.group(2)}")
else:
    print("No match with nested quotes")
    
    # Simpler: just grab everything between first ' and last ', Journal
    # Find the ', Pattern
    simpler = re.search(r"'(.+)'\s*,\s+([A-Z][A-Za-z\s]+)\s*\.?\s*(?=doi|http|$)", remaining)
    if simpler:
        print(f"Simpler match:")
        print(f"  Full: {simpler.group(0)[:60]}...")
        print(f"  Title: {simpler.group(1)[:60]}...")
        print(f"  Journal: {simpler.group(2).strip()}")
