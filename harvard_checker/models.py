"""
Harvard Reference Checker
A tool to validate, correct, and verify Cite Them Right Harvard style references.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum


class ReferenceType(Enum):
    BOOK = "book"
    JOURNAL_ARTICLE = "journal_article"
    WEBSITE = "website"
    BOOK_CHAPTER = "book_chapter"
    REPORT = "report"
    DISSERTATION = "dissertation"
    CONFERENCE_PAPER = "conference_paper"
    UNKNOWN = "unknown"


@dataclass
class Author:
    """Represents an author name."""
    surname: str
    forenames: str = ""
    initials: str = ""
    is_organisation: bool = False
    
    def __str__(self) -> str:
        if self.is_organisation:
            return self.surname
        if self.forenames:
            caps = [c for c in self.forenames if c.isupper()]
            if caps:
                return f"{self.surname}, {'.'.join(caps)}."
            return f"{self.surname}, {self.forenames}"
        if self.initials:
            return f"{self.surname}, {self.initials}"
        return self.surname
    
    def full_name(self) -> str:
        """Return full name for verification."""
        if self.is_organisation:
            return self.surname
        if self.forenames:
            return f"{self.forenames} {self.surname}"
        return self.surname


@dataclass
class Reference:
    """Represents a Harvard style reference."""
    raw_text: str
    ref_type: ReferenceType = ReferenceType.UNKNOWN
    authors: List[Author] = field(default_factory=list)
    year: Optional[str] = None
    title: str = ""
    publication: str = ""  # Journal name, book title, etc.
    publisher: str = ""
    place: str = ""
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    doi: Optional[str] = None
    url: Optional[str] = None
    access_date: Optional[str] = None
    edition: Optional[str] = None
    editors: List[Author] = field(default_factory=list)
    
    # Validation results
    errors: List[str] = field(default_factory=list, repr=False)
    warnings: List[str] = field(default_factory=list, repr=False)
    
    def __str__(self) -> str:
        return self.raw_text
    
    def to_harvard(self) -> str:
        """Generate properly formatted Harvard reference."""
        if self.ref_type == ReferenceType.BOOK:
            return self._format_book()
        elif self.ref_type == ReferenceType.JOURNAL_ARTICLE:
            return self._format_journal()
        elif self.ref_type == ReferenceType.WEBSITE:
            return self._format_website()
        elif self.ref_type == ReferenceType.BOOK_CHAPTER:
            return self._format_chapter()
        return self.raw_text
    
    @staticmethod
    def _ordinal_suffix(n: int) -> str:
        """Ordinal suffix for an edition number (1 -> st, 2 -> nd, ...)."""
        if 11 <= n % 100 <= 13:
            return 'th'
        return {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')

    def _format_edition(self) -> str:
        """Format the edition clause per Cite Them Right (e.g. ' 2nd edn.')."""
        if not self.edition:
            return ""
        e = str(self.edition).strip()
        if e.isdigit():
            return f" {e}{self._ordinal_suffix(int(e))} edn."
        if 'edn' in e.lower() or 'ed.' in e.lower():
            return f" {e}"
        return f" {e} edn."

    def _format_book(self) -> str:
        """Format as Cite Them Right book reference.

        Surname, Initials. (Year) *Title*. Edn. Place: Publisher.
        """
        author_str = self._format_authors()
        year = self.year or "n.d."
        title = f"*{self.title}*" if self.title else ""
        edn = self._format_edition()
        place = f"{self.place}: " if self.place else ""
        publisher = self.publisher or ""
        return f"{author_str} ({year}) {title}.{edn} {place}{publisher}."
    
    def _format_journal(self) -> str:
        """Format as Harvard journal article reference."""
        author_str = self._format_authors()
        year = self.year or "n.d."
        title = f"'{self.title}'" if self.title else ""
        journal = f"*{self.publication}*" if self.publication else ""
        vol = f"{self.volume}" if self.volume else ""
        issue = f"({self.issue})" if self.issue else ""
        pages = f", pp. {self.pages}" if self.pages else ""
        doi = f" doi: {self.doi}" if self.doi else ""
        return f"{author_str} ({year}) {title}, {journal}, {vol}{issue}{pages}.{doi}"
    
    def _format_website(self) -> str:
        """Format as Harvard website reference."""
        author_str = self._format_authors() if self.authors else self.publisher or "Anon"
        year = self.year or "n.d."
        title = f"*{self.title}*" if self.title else ""
        url = f"Available at: {self.url}" if self.url else ""
        access = f"(Accessed: {self.access_date})" if self.access_date else ""
        return f"{author_str} ({year}) {title}. {url} {access}"
    
    def _format_chapter(self) -> str:
        """Format as Cite Them Right book chapter reference.

        Author, A. and Author, B. (Year) 'Chapter Title', in E. Editor
        and F. Editor (eds) *Book Title*. Place: Publisher, pp. X-Y.
        """
        author_str = self._format_authors()
        year = self.year or "n.d."
        
        # Start with author and year
        result = f"{author_str} ({year})"
        
        # Add chapter title (in single quotes)
        if self.title:
            result += f" '{self.title}'"
        
        # Add editors and book title
        editors_str = self._format_editors()
        if self.publication:
            if editors_str:
                ed_label = "eds" if len(self.editors) > 1 else "ed."
                result += f", in {editors_str} ({ed_label}) *{self.publication}*"
            else:
                result += f", *{self.publication}*"
        
        # Add place and publisher
        if self.place or self.publisher:
            result += ", "
            if self.place:
                result += f"{self.place}: "
            if self.publisher:
                result += self.publisher
        
        # Add pages
        if self.pages:
            result += f", pp. {self.pages}"
        
        result += "."
        
        # Add DOI
        if self.doi:
            result += f" doi: {self.doi}"
        
        return result
    
    def _format_authors(self) -> str:
        """Format author list per Cite Them Right rules.
        
        Cite Them Right 12th edition:
        - 1 author: show full
        - 2 authors: show both (Author1 and Author2)
        - 3 authors: show all three
        - 4+ authors: first author + et al.
        """
        if not self.authors:
            return "Anon"
        
        n = len(self.authors)
        
        if n == 1:
            return str(self.authors[0])
        
        if n == 2:
            return f"{self.authors[0]} and {self.authors[1]}"
        
        if n == 3:
            return f"{self.authors[0]}, {self.authors[1]} and {self.authors[2]}"
        
        # 4+ authors: use et al.
        return f"{self.authors[0]} et al."
    
    def _format_editors(self) -> str:
        """Format editor list as 'Initials. Surname' per Cite Them Right.

        In the 'in ...' clause Cite Them Right gives editors in
        Initial(s). Surname order (the reverse of the author-list
        order), e.g. 'in S.M. Smith and J. Jones (eds)'.
        """
        if not self.editors:
            return ""

        def fmt(e: Author) -> str:
            if e.is_organisation:
                return e.surname
            caps = [c for c in e.forenames if c.isupper()] if e.forenames else []
            if not caps and e.initials:
                caps = list(e.initials)
            initials = ('.'.join(caps) + '.') if caps else ''
            return f"{initials} {e.surname}".strip()

        names = [fmt(e) for e in self.editors]
        if len(names) == 1:
            return names[0]
        return ", ".join(names[:-1]) + " and " + names[-1]
