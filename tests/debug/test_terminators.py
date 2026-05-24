#!/usr/bin/env python3
import re

wang = "Wang, Y., Wang, H., Wang, S., Wind, S.A. and Gill, C. (2024) 'A systematic review and meta-analysis of self-determination-theory-based interventions in the education context', Learning and Motivation, 87, 102015. doi: 10.1016/j.lmot.2024.102015"

year_match = re.search(r'\(\d{4}\)\s*', wang)
remaining = wang[year_match.end():]

print("Current pattern in parser:")
current = r"'([^']+)'\s*,\s+([A-Z][A-Za-z\s]+?)(?=\s*,\s*\d+\s*\(|\.\s*\(|\.\s+Available|\s+https?://|\s+doi:|\.$|$)"

match = re.search(current, remaining)
print(f"Match: {match}")

# Why isn't it matching? Let's check terminators
print("\nChecking each terminator:")
terminators = [
    r"\s*,\s*\d+\s*\(",
    r"\.\s*\(",
    r"\.\s+Available",
    r"\s+https?://",
    r"\s+doi:",
    r"\.$",
    r"$"
]

for t in terminators:
    found = re.search(t, remaining)
    print(f"  {t}: {bool(found)}")
