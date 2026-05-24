#!/usr/bin/env python3
ref = """Perkins, M., Furze, L., Roe, J. and MacVaugh, J. (2025) 'Reimagining the Artificial Intelligence Assessment Scale: a refined framework for educational assessment', Journal of University Teaching and Learning Practice. Available at: https://open-publishing.org/journals/index.php/jutlp/article/view/1707"""

import re

text_lower = ref.lower()

# Test the pattern we're looking for
pattern1 = r"'[^']+'\s*,\s+[A-Z][^.,]+\.\s+Available\s+at:"
print(f"Pattern: {pattern1}")
match1 = re.search(pattern1, ref)
print(f"Match result: {match1}")
if match1:
    print(f"Matched text: {repr(match1.group())}")

# The text doesn't have a . before Available at, it has comma
test_parts = ref.split(",")
print(f"\nAfter splitting by comma (first parts):")
for i, part in enumerate(test_parts[:4]):
    print(f"  {i}: {part[:60]}...")

