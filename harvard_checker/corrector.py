"""
Harvard Reference Corrector
Auto-corrects malformed references to proper Harvard format.
"""

import re
from typing import Optional
from .models import Reference, ReferenceType, Author


class ReferenceCorrector:
    """Auto-corrector for Harvard style references."""
    
    def __init__(self):
        self.fixes_applied: list = []
    
    def correct(self, ref: Reference) -> Reference:
        """
        Generate a corrected version of a reference.
        Returns a new Reference object with corrections applied.
        """
        self.fixes_applied = []
        
        # Create a copy to work with
        corrected = Reference(
            raw_text=ref.raw_text,
            ref_type=ref.ref_type,
            authors=ref.authors.copy(),
            year=ref.year,
            title=ref.title,
            publication=ref.publication,
            publisher=ref.publisher,
            place=ref.place,
            volume=ref.volume,
            issue=ref.issue,
            pages=ref.pages,
            doi=ref.doi,
            url=ref.url,
            access_date=ref.access_date,
            edition=ref.edition,
            editors=ref.editors.copy() if ref.editors else []
        )
        
        # Apply corrections
        self._correct_authors(corrected)
        self._correct_year(corrected)
        self._correct_punctuation(corrected)
        self._correct_formatting(corrected)
        
        # Generate corrected text
        corrected.raw_text = corrected.to_harvard()
        
        return corrected
    
    def _correct_authors(self, ref: Reference) -> None:
        """Fix author formatting issues."""
        if not ref.authors:
            return
        
        for author in ref.authors:
            # Capitalize surname
            if author.surname and author.surname[0].islower():
                author.surname = author.surname.capitalize()
                self.fixes_applied.append(f"Capitalized surname: {author.surname}")
            
            # Ensure initials format
            if author.forenames:
                words = author.forenames.split()
                initials = "".join([w[0] + "." for w in words if w[0].isalpha()])
                if initials and len(initials.replace(".", "")) > 2:
                    # Keep original format if already initials
                    pass
                elif len(words) > 1:
                    # Convert to initials
                    author.initials = initials
                    self.fixes_applied.append(f"Converted forenames to initials")
    
    def _correct_year(self, ref: Reference) -> None:
        """Fix year formatting."""
        if not ref.year:
            return
        
        # Standardize year format
        year_text = ref.year.lower()
        if year_text in ['n.d', 'nd']:
            ref.year = 'n.d.'
            self.fixes_applied.append("Standardized 'no date' to 'n.d.'")
        
        # Remove extra spaces in year
        if ' ' in ref.year:
            ref.year = ref.year.replace(' ', '')
            self.fixes_applied.append("Removed spaces from year")
    
    def _correct_punctuation(self, ref: Reference) -> None:
        """Fix punctuation issues."""
        # These are handled when regenerating the reference
        pass
    
    def _correct_formatting(self, ref: Reference) -> None:
        """Fix formatting based on reference type."""
        if ref.ref_type == ReferenceType.BOOK:
            self._correct_book_formatting(ref)
        elif ref.ref_type == ReferenceType.JOURNAL_ARTICLE:
            self._correct_journal_formatting(ref)
        elif ref.ref_type == ReferenceType.WEBSITE:
            self._correct_website_formatting(ref)
    
    def _correct_book_formatting(self, ref: Reference) -> None:
        """Fix book-specific formatting."""
        # Ensure edition is properly formatted
        if ref.edition:
            if not ref.edition.endswith('edn.') and not ref.edition.endswith('edn'):
                if re.match(r'^\d+$', ref.edition):
                    # Just a number, add suffix
                    suffix = self._get_ordinal_suffix(int(ref.edition))
                    ref.edition = f"{ref.edition}{suffix} edn."
                    self.fixes_applied.append(f"Formatted edition: {ref.edition}")
    
    def _correct_journal_formatting(self, ref: Reference) -> None:
        """Fix journal-specific formatting."""
        # Ensure pages have 'pp.' prefix if needed
        if ref.pages and not ref.pages.startswith('pp'):
            if '-' in ref.pages:
                ref.pages = ref.pages  # Keep as is, will be formatted in output
                self.fixes_applied.append("Standardized page format")
    
    def _correct_website_formatting(self, ref: Reference) -> None:
        """Fix website-specific formatting."""
        # Ensure access date is formatted
        if ref.access_date:
            # Try to standardize date format
            ref.access_date = self._standardize_date(ref.access_date)
    
    def _get_ordinal_suffix(self, n: int) -> str:
        """Get ordinal suffix for number."""
        if 11 <= n % 100 <= 13:
            return 'th'
        last = n % 10
        if last == 1:
            return 'st'
        if last == 2:
            return 'nd'
        if last == 3:
            return 'rd'
        return 'th'
    
    def _standardize_date(self, date_str: str) -> str:
        """Standardize date format to 'DD Month YYYY'."""
        # Try various formats
        date_patterns = [
            (r'(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})', 
             r'\1 \2 \3'),
            (r'(\d{4})-(\d{2})-(\d{2})', lambda m: f"{m.group(3)} {self._month_name(int(m.group(2)))} {m.group(1)}"),
        ]
        
        for pattern, replacement in date_patterns:
            match = re.search(pattern, date_str, re.IGNORECASE)
            if match:
                return re.sub(pattern, replacement, date_str, flags=re.IGNORECASE)
        
        return date_str
    
    def _month_name(self, month: int) -> str:
        """Convert month number to name."""
        months = ['January', 'February', 'March', 'April', 'May', 'June',
                  'July', 'August', 'September', 'October', 'November', 'December']
        return months[month - 1] if 1 <= month <= 12 else ''
    
    def get_fixes_applied(self) -> list:
        """Return list of fixes that were applied."""
        return self.fixes_applied
