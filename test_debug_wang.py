#!/usr/bin/env python3
import re

wang = "Wang, Y., Wang, H., Wang, S., Wind, S.A. and Gill, C. (2024) 'A systematic review and meta-analysis of self-determination-theory-based interventions in the education context', Learning and Motivation, 87, 102015. doi: 10.1016/j.lmot.2024.102015"

year_match = re.search(r'\(\d{4}\)\s*', wang)
remaining = wang[year_match.end():]

# The current pattern
pattern = r"'([^']+)'\s*,\s+([A-Z][A-Za-z\s]+?)(?=\s*,\s*\d+\s*\(|\.\s*\(|\.\s+Available|\s+https?://|\s+doi:|\.$|$)"

# Let me manually check what the regex engine sees
print("Input:")
print(f"  {repr(remaining)}")
print()

# Check base pattern without lookahead
base = r"'([^']+)'\s*,\s+([A-Z][A-Za-z\s]+)"
match = re.search(base, remaining)
if match:
    print(f"Base match works:")
    print(f"  Full match: {repr(match.group(0))}")
    print(f"  Title: {repr(match.group(1))}")
    print(f"  Journal: {repr(match.group(2))}")
    
    # Now check where the match ends
    end_pos = match.end()
    print(f"\nRemaining after base match: {repr(remaining[end_pos:end_pos+30])}")
    
    # The lookahead expects one of these immediately after the journal
    # But in our string, we have: "Learning and Motivation, 87, 102015. doi: ..."
    # After "Learning and Motivation" there's ", 87" not " doi:"
    
    # The pattern is: ([A-Z][A-Za-z\s]+?)
    # The ? makes it non-greedy, so it should stop at the first terminator
    # Journal "Learning and Motivation" matches up to comma
    
    # But the first terminator is: ,\s*\d+\s*\(
    # We have: , 87, 102015. doi
    # No ( after the number...
    
    print("\nLooking for what's after journal...")
    after = remaining[match.end():]
    print(f"  Next 50 chars: {repr(after[:50])}")

# Try fixed pattern with comma+number terminator
fixed = r"'([^']+)'\s*,\s+([A-Z][A-Za-z\s]+?)(?=,\s*\d+|\.\s+doi:|\.$)"
match2 = re.search(fixed, remaining)
print(f"\nFixed pattern (added comma+number): {bool(match2)}")
if match2:
    print(f"  Journal: {repr(match2.group(2).strip())}")
