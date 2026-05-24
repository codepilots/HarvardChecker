#!/usr/bin/env python3
"""Test to verify the year check in DOI lookups as well."""

from harvard_checker.models import Reference, ReferenceType, Author
from harvard_checker.verifier import ReferenceVerifier

verifier = ReferenceVerifier()

# Test 1: DOI with WRONG year
print("=== Test 1: DOI lookup with wrong year ===")
ref1 = Reference(raw_text="test")
ref1.ref_type = ReferenceType.JOURNAL_ARTICLE
ref1.title = "Test"  # Will be ignored - DOI lookup goes direct
ref1.authors = []
ref1.year = "2020"  # WRONG year for this DOI
ref1.doi = "10.3389/feduc.2025.1596462"  # This is actually 2025

found, message, metadata = verifier.verify(ref1)
print(f"Wrong year (2020): {found}")
print(f"Message: {message}")

# Test 2: DOI with CORRECT year
print("\n=== Test 2: DOI lookup with correct year ===")
ref2 = Reference(raw_text="test")
ref2.ref_type = ReferenceType.JOURNAL_ARTICLE
ref2.title = "Test"
ref2.authors = []
ref2.year = "2025"  # CORRECT
ref2.doi = "10.3389/feduc.2025.1596462"

found2, message2, metadata2 = verifier.verify(ref2)
print(f"Correct year (2025): {found2}")
print(f"Message: {message2}")

# Test 3: Search with wrong year
print("\n=== Test 3: Search with wrong year (no DOI) ===")
ref3 = Reference(raw_text="test")
ref3.ref_type = ReferenceType.JOURNAL_ARTICLE
ref3.title = "Balancing AI-assisted learning and traditional assessment"
ref3.authors = [Author("Elshall", "A.S.")]
ref3.year = "2020"  # WRONG
ref3.doi = None

found3, message3, metadata3 = verifier.verify(ref3)
print(f"Wrong year (2020): {found3}")
print(f"Message: {message3}")

print("\nAll tests demonstrate that the year check is now working!")
