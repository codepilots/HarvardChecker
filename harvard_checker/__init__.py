"""
Harvard Reference Checker - Cite Them Right 12th Edition Validator

A tool to parse, validate, correct, and verify Harvard style references.
"""

__version__ = "1.0.0"
__author__ = "Hermes Agent / VerdantFamiliar"

from .models import Reference, Author, ReferenceType
from .parser import ReferenceParser
from .validator import ReferenceValidator
from .corrector import ReferenceCorrector
from .verifier import ReferenceVerifier

__all__ = [
    "Reference",
    "Author", 
    "ReferenceType",
    "ReferenceParser",
    "ReferenceValidator",
    "ReferenceCorrector",
    "ReferenceVerifier",
]
