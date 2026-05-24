"""
Harvard Reference Validator
Validates Reference objects against Cite Them Right Harvard rules.
"""

import re
from typing import List, Tuple
from .models import Reference, ReferenceType, Author


class ReferenceValidator:
    """Validator for Harvard style references."""
    
    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []
    
    def validate(self, ref: Reference) -> Tuple[bool, List[str], List[str]]:
        """
        Validate a reference against Harvard rules.
        Returns: (is_valid, errors, warnings)
        """
        self.errors = []
        self.warnings = []
        
        if not ref.raw_text.strip():
            self.errors.append("Reference is empty")
            return False, self.errors, self.warnings
        
        # Common validations for all types
        self._validate_authors(ref)
        self._validate_year(ref)
        self._validate_punctuation(ref)
        
        # Type-specific validations
        if ref.ref_type == ReferenceType.BOOK:
            self._validate_book(ref)
        elif ref.ref_type == ReferenceType.JOURNAL_ARTICLE:
            self._validate_journal(ref)
        elif ref.ref_type == ReferenceType.WEBSITE:
            self._validate_website(ref)
        elif ref.ref_type == ReferenceType.BOOK_CHAPTER:
            self._validate_chapter(ref)
        
        is_valid = len(self.errors) == 0
        ref.errors = self.errors
        ref.warnings = self.warnings
        
        return is_valid, self.errors, self.warnings
    
    def _validate_authors(self, ref: Reference) -> None:
        """Validate author formatting."""
        if not ref.authors:
            self.errors.append("No authors found")
            return
        
        for i, author in enumerate(ref.authors):
            # Surname should be capitalized
            if author.surname and author.surname[0].islower():
                self.warnings.append(f"Author {i+1} surname not capitalized: '{author.surname}'")
            
            # Forenames should be in initials format (e.g., J.K.)
            if author.forenames and len(author.forenames) > 2:
                # Check if full names used instead of initials
                if ' ' in author.forenames and not author.initials:
                    self.warnings.append(f"Author {i+1} uses full names instead of initials: '{author.forenames}'")
        
        # Check for et al formatting
        raw_lower = ref.raw_text.lower()
        if 'et al' in raw_lower:
            if 'et al.' not in ref.raw_text:
                self.errors.append("'et al' missing period: should be 'et al.'")
        
        # Multiple authors: check 'and' appears before last author (for 2 authors)
        if len(ref.authors) == 2:
            if ' and ' not in ref.raw_text and ' & ' not in ref.raw_text:
                self.errors.append("Two authors should be separated by 'and'")
        elif len(ref.authors) >= 3:
            # For 3+ authors, 'and' should appear before the last author
            # Allow for 'and' or just comma before final author
            last_author_pos = self._find_last_author_position(ref)
            if last_author_pos > 0:
                text_before_last = ref.raw_text[:last_author_pos]
                if ' and ' not in text_before_last and ', ' not in text_before_last[-20:]:
                    self.warnings.append("Consider using 'and' before the last author")
        
        # Three or more authors: et al. is recommended but full list is acceptable
        # Cite Them Right allows up to 3 authors in full, then et al. for 4+
        # However, providing complete author lists is always valid
        if len(ref.authors) >= 4:
            # This is a suggestion, not an error
            if 'et al.' not in ref.raw_text and 'et al' not in ref.raw_text:
                self.warnings.append(f"{len(ref.authors)} authors listed; consider using 'et al.' after first author for brevity")
    
    def _find_last_author_position(self, ref: Reference) -> int:
        """Find the position where the last author starts in the raw text."""
        if not ref.authors:
            return 0
        
        last_author = ref.authors[-1]
        if last_author.surname:
            # Look for the last occurrence of the surname
            pos = ref.raw_text.rfind(last_author.surname)
            return pos
        return 0
    
    def _validate_year(self, ref: Reference) -> None:
        """Validate year formatting."""
        if not ref.year:
            self.warnings.append("No year found")
        else:
            # Year should be in parentheses
            if '(' + ref.year + ')' not in ref.raw_text.replace(' ', ''):
                # Allow for letters (2023a, etc)
                year_pattern = ref.year.replace('a', '').replace('b', '')
                if year_pattern.isdigit():
                    self.errors.append("Year should be in parentheses")
            
            # Check if year is reasonable
            try:
                year_int = int(re.sub('[a-z]', '', ref.year))
                if year_int < 1500:
                    self.warnings.append(f"Year {year_int} seems very old")
                if year_int > 2030:
                    self.warnings.append(f"Year {year_int} is in the future")
            except ValueError:
                pass
    
    def _validate_punctuation(self, ref: Reference) -> None:
        """Validate general punctuation rules."""
        text = ref.raw_text
        
        # Should end with full stop (except website maybe)
        if not text.rstrip().endswith('.') and ref.ref_type != ReferenceType.WEBSITE:
            self.errors.append("Reference should end with a full stop")
        
        # Check for missing spaces after commas
        if re.search(r'\w,\w', text) and not re.search(r'\d,\d{3}', text):
            self.errors.append("Missing space after comma")
        
        # Year in brackets/parentheses, not curly braces
        if '{' in text or '}' in text:
            self.errors.append("Use round parentheses ( ) for year, not curly brackets { }")
    
    def _validate_book(self, ref: Reference) -> None:
        """Validate book-specific rules."""
        # Book title should be in italics
        if ref.title and "*" not in ref.raw_text and "'" in ref.title:
            # Might be using quotes instead of italics
            pass  # Hard to detect in raw text
        
        # Book should have publisher
        if not ref.publisher:
            self.warnings.append("Book reference should include publisher")
        
        # Book should have place of publication
        if not ref.place:
            self.warnings.append("Book reference should include place of publication")
        
        # Edition should be indicated
        if ref.edition and not ref.edition.endswith('edn'):
            if not ref.raw_text.lower().endswith(' ed.') and not ref.raw_text.lower().endswith(' edn.'):
                self.warnings.append("Edition should be indicated with 'edn.' (e.g., 2nd edn.)")
    
    def _validate_journal(self, ref: Reference) -> None:
        """Validate journal article-specific rules."""
        # Article title should be in single quotes
        if ref.title and "'" + ref.title + "'" not in ref.raw_text:
            # Title might be in wrong format
            pass
        
        # Journal name should be in italics
        if ref.publication:
            pub_text = ref.publication.lower()
            if 'journal' in pub_text or 'review' in pub_text or 'letters' in pub_text:
                # Should be italicized
                if ref.publication not in ref.raw_text and "*" not in ref.raw_text:
                    self.warnings.append("Journal name should be in italics")
        
        # Should have volume number
        if not ref.volume:
            self.warnings.append("Journal article should include volume number")
        
        # Should have page numbers
        if not ref.pages:
            self.warnings.append("Journal article should include page numbers")
        else:
            # Page numbers should use 'pp.' or just numbers
            pass
        
        # DOI is recommended
        if not ref.doi and ref.ref_type == ReferenceType.JOURNAL_ARTICLE:
            self.warnings.append("DOI is recommended for journal articles")
    
    def _validate_website(self, ref: Reference) -> None:
        """Validate website-specific rules."""
        # Website needs URL
        if not ref.url:
            self.errors.append("Website reference must include URL")
        
        # Website should have access date
        if not ref.access_date:
            self.warnings.append("Website reference should include access date")
        
        # Title might be the page heading
        if not ref.title:
            self.warnings.append("Website reference should include a title")
        
        # Author or organisation should be present
        if not ref.authors and not ref.publisher:
            self.warnings.append("Website should have author or organisation")
    
    def _validate_chapter(self, ref: Reference) -> None:
        """Validate book chapter-specific rules."""
        # Chapter title in single quotes
        if ref.title and "'" + ref.title + "'" not in ref.raw_text:
            self.warnings.append("Chapter title should be in single quotes")
        
        # Book title in italics (after 'In:')
        if ref.publication and 'In:' not in ref.raw_text:
            self.warnings.append("Should use 'In:' before book title")
        
        # Should have editors
        if not ref.editors:
            self.warnings.append("Book chapter should list editors")
        
        # Should have page numbers
        if not ref.pages:
            self.warnings.append("Book chapter should include page numbers")
    
    def get_recommendation(self, ref: Reference) -> str:
        """Get a recommendation for fixing the reference."""
        if not ref.errors and not ref.warnings:
            return "Reference appears to be correctly formatted."
        
        recs = []
        if ref.errors:
            recs.append(f"Fix {len(ref.errors)} error(s)")
        if ref.warnings:
            recs.append(f"Consider addressing {len(ref.warnings)} warning(s)")
        
        return "; ".join(recs)
