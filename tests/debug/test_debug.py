#!/usr/bin/env python3
ref = """Perkins, M., Furze, L., Roe, J. and MacVaugh, J. (2025) 'Reimagining the Artificial Intelligence Assessment Scale: a refined framework for educational assessment', Journal of University Teaching and Learning Practice. Available at: https://open-publishing.org/journals/index.php/jutlp/article/view/1707"""

import re

# Check patterns
p1 = bool(re.search(r"['\"].*?['\"]\s*,\s*\*?[A-Z][^,]+['\"]?\s*,?\s*\d+\s*\(\s*\d+\s*\)", ref))
p2 = bool(re.search(r"'.+'\s*,\s+[A-Z][^.,]+\.\s+Available\s+at:", ref))
p3 = bool(re.search(r"10\.\d+", ref))

print(f"Pattern 1 (strong journal): {p1}")
print(f"Pattern online first: {p2}")
print(f"Has DOI-ish: {p3}")
print(f"Has available at: {'available at' in ref.lower()}")

from harvard_checker.parser import ReferenceParser
p = ReferenceParser()
result = p.parse(ref)
print(f"Type: {result.ref_type}")
print(f"Title: {repr(result.title)}")
print(f"Publication: {repr(result.publication)}")
