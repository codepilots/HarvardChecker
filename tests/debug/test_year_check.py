#!/usr/bin/env python3
"""Test to verify the year check flaw."""

from harvard_checker.models import Reference, ReferenceType, Author
from harvard_checker.verifier import ReferenceVerifier

# Create a reference with WRONG year
ref = Reference(raw_text="test")
ref.ref_type = ReferenceType.JOURNAL_ARTICLE
ref.title = "Balancing AI-assisted learning and traditional assessment: the FACT assessment in environmental data science education"
ref.authors = [Author("Elshall", "A.S."), Author("Badir", "A.")]
ref.publication = "Frontiers in Education"
ref.year = "2020"  # WRONG - should be 2025
ref.doi = None  # Force search, not direct DOI lookup

verifier = ReferenceVerifier()
found, message, metadata = verifier.verify(ref)

print(f"Wrong year (2020 instead of 2025): {found}")
print(f"Message: {message}")
print(f"\nThis proves the issue: the verifier matched on title/author but didn't flag the year mismatch!")

# Now test with correct year
ref.year = "2025"
found2, message2, metadata2 = verifier.verify(ref)
print(f"\nCorrect year (2025): {found2}")
print(f"Message: {message2}")
