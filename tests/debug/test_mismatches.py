#!/usr/bin/env python3
"""Test detailed mismatch detection."""

from harvard_checker.models import Reference, ReferenceType, Author
from harvard_checker.verifier import ReferenceVerifier

verifier = ReferenceVerifier()

# Test with multiple intentional errors
print("=== Test: Multiple mismatches ===")
ref = Reference(raw_text="test")
ref.ref_type = ReferenceType.JOURNAL_ARTICLE
ref.title = "Wrong Title Here"
ref.authors = [Author("Smith", "J.")]  # Wrong author
ref.publication = "Wrong Journal"
ref.year = "2020"  # Wrong year
ref.volume = "99"  # Wrong volume
ref.issue = "9"  # Wrong issue
ref.doi = "10.3389/feduc.2025.1596462"  # This is the Elshall 2025 paper

found, message, metadata = verifier.verify(ref)
print(f"Found: {found}")
print(f"Message: {message}")
print()

# Test with correct details
print("=== Test: Correct details ===")
ref2 = Reference(raw_text="test")
ref2.ref_type = ReferenceType.JOURNAL_ARTICLE
ref2.title = "Balancing AI-assisted learning and traditional assessment"
ref2.authors = [Author("Elshall", "A.")]
ref2.publication = "Frontiers in Education"
ref2.year = "2025"
ref2.volume = "10"
ref2.doi = "10.3389/feduc.2025.1596462"

found2, message2, metadata2 = verifier.verify(ref2)
print(f"Found: {found2}")
print(f"Message: {message2}")
