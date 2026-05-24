#!/usr/bin/env python3
import re

wang = "Wang, Y., Wang, H., Wang, S., Wind, S.A. and Gill, C. (2024) 'A systematic review and meta-analysis of self-determination-theory-based interventions in the education context', Learning and Motivation, 87, 102015. doi: 10.1016/j.lmot.2024.102015"

year_match = re.search(r'\(\d{4}\)\s*', wang)
remaining = wang[year_match.end():]

print("Remaining after year:")
print(remaining)
print()

# Try patterns
patterns = [
    r"'([^']+)'\s*,\s+([A-Z][A-Za-z\s]+?)(?=,\s*\d|\.\s+doi:|\.$)",
    r"'([^']+)'\s*,\s+([A-Z][A-Za-z\s,]+)\s*,\s*\d+",
    r"'([^']+)'\s*,\s+([A-Z][^,]+)",
]

for i, p in enumerate(patterns, 1):
    match = re.search(p, remaining)
    print(f"Pattern {i}: {bool(match)}")
    if match:
        print(f"  Title: {match.group(1)[:50]}...")
        print(f"  Journal: {match.group(2).strip()[:50]}...")
    print()
