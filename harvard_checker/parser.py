"""
Harvard Reference Parser
Parses raw reference strings into structured Reference objects.
"""

import re
import textwrap
from typing import Optional, List, Tuple
from .models import Reference, Author, ReferenceType


class ReferenceParser:
    """Parser for Harvard style references."""
    
    # Common patterns
    YEAR_PATTERN = r'(\d{4}|n\.d\.|n\.d|nd|forthcoming|in press)'
    MONTH_PATTERN = r'(January|February|March|April|May|June|July|August|September|October|November|December)'
    PAGE_PATTERN = r'(?:pp\.?\s*)?(\d+-\d+|\d+)'
    DOI_PATTERN = r'(?:doi:?\s*)?(10\.\d{4,}/[^\s]+)(?<![.,;)\]])'
    URL_PATTERN = r'(https?://[^\s\)]+)'
    
    def __init__(self):
        self.year_regex = re.compile(r'\(\s*' + self.YEAR_PATTERN + r'[a-z]?\s*\)')
        self.et_al_regex = re.compile(r'\set\s+al\.?\s*', re.IGNORECASE)
        
    def parse(self, raw_text: str) -> Reference:
        """Parse a reference string into a Reference object."""
        # Collapse newlines/runs of whitespace. References pasted from
        # publisher pages or PDFs are frequently multi-line; the component
        # regexes assume a single line.
        cleaned = re.sub(r'\s+', ' ', raw_text).strip()
        ref = Reference(raw_text=cleaned)

        if not ref.raw_text:
            ref.errors.append("Empty reference")
            return ref

        # Detect reference type
        ref.ref_type = self._detect_type(ref.raw_text)

        # Parse components based on type
        if ref.ref_type == ReferenceType.JOURNAL_ARTICLE:
            self._parse_journal_article(ref)
        elif ref.ref_type == ReferenceType.BOOK:
            self._parse_book(ref)
        elif ref.ref_type == ReferenceType.WEBSITE:
            self._parse_website(ref)
        elif ref.ref_type == ReferenceType.BOOK_CHAPTER:
            self._parse_chapter(ref)
        else:
            self._parse_generic(ref)

        # Universal DOI extraction. A DOI is the most reliable verification
        # key and is present in almost all academic sources, so capture it
        # regardless of detected type (resolver/ezproxy URL prefixes and a
        # trailing full stop are handled by DOI_PATTERN).
        if not ref.doi:
            doi_match = re.search(self.DOI_PATTERN, ref.raw_text, re.IGNORECASE)
            if doi_match:
                ref.doi = doi_match.group(1)

        return ref
    
    def _detect_type(self, text: str) -> ReferenceType:
        """Attempt to detect the reference type."""
        text_lower = text.lower()
        
        # STRONG Journal article indicators - check these first
        # Pattern: 'Title', Journal Name, vol(Issue) - with year in parens
        if re.search(r"['\"].*?['\"]\s*,\s*\*?[A-Z][^,]+['\"]?\s*,?\s*\d+\s*\(\s*\d+\s*\)", text):
            return ReferenceType.JOURNAL_ARTICLE
        
        # Journal with volume/issue pattern: Journal Name, 45(2) or vol. 45(2)
        if re.search(r'[A-Z][a-zA-Z\s]+",?\s*\d+\s*\(\s*\d+\s*\)', text):
            return ReferenceType.JOURNAL_ARTICLE
        
        # Book chapter indicators - PRIORITIZE these (check before journal)
        # Pattern: 'Chapter Title', in Editor, A. (ed.) Book Title
        # Cite Them Right uses (ed.) for one editor and (eds) — no period —
        # for several, so the period must be optional here.
        if re.search(r"'[^']*'\s*,?\s+in\s+[A-Z][^,]+,", text) and re.search(r'\(eds?\.?\)', text_lower):
            return ReferenceType.BOOK_CHAPTER

        # Also check for (ed.)/(eds)/(eds.) format which is common in book chapters
        if re.search(r"\(eds?\.?\)", text_lower) and ' in ' in text_lower:
            return ReferenceType.BOOK_CHAPTER
        
        # STRONG Journal article indicators
        # Pattern: 'Title', Journal Name, vol(Issue) - with year in parens
        
        # Journal article indicators (no volume/issue - online first/early access)
        # Must have: title format, year, and either DOI or journal name pattern  
        # Format: 'Title', Journal Name. Available at: https://doi.org/... (Hawkins pattern)
        # OR: 'Title', Journal Name. Available at: https://journal.org/path (Perkins pattern)
        if re.search(r"'[^']+'\s*,\s+[A-Z][^.,]+\.\s+Available\s+at:", text):
            # Check for DOI pattern (10.xxxx), explicit doi, or journal/journals in URL
            has_doi = 'doi' in text_lower or re.search(r'10\.\d{4,}', text)
            has_journal_url = re.search(r'/journals?/', text_lower) or re.search(r'journal|article', text_lower)
            if has_doi or has_journal_url:
                return ReferenceType.JOURNAL_ARTICLE
        
        # Website indicators (only if no strong journal markers above)
        # Must have 'Available at:' format AND no journal/volume markers
        if 'available at' in text_lower:
            # Check it's not just a journal article with a URL at the end
            has_journal_markers = re.search(r"'.+'\s*,\s+[A-Z]", text) is not None  # Has article title format
            has_vol_issue = re.search(r'\d+\s*\(\s*\d+\s*\)', text) is not None  # Has volume(issue)
            has_pages = 'pp.' in text_lower
            
            if not (has_journal_markers and (has_vol_issue or has_pages)):
                return ReferenceType.WEBSITE
            # If journal markers exist, continue to let other detection work
        
        # Report indicators
        if 'report' in text_lower and 'journal' not in text_lower:
            return ReferenceType.REPORT
        
        # Journal article - minimal format (online first/early access with just journal name)
        # Pattern: 'Title', Journal Name. (no volume/issue/DOI)
        # Must have year in parens and end with journal-ish name
        # Journal names contain capitalized words, may end with: Education, Review, Journal, 
        # Studies, Science, Learning, Research, Psychology, Policy, Letters, One, Disabilities
        # OR contain journal signals: Learning and, PLOS, in, of
        if re.search(r"'[^']+'\s*,\s+[A-Z][a-zA-Z\s]+(?:Education|Review|Journal|Studies|Science|Learning|Research|Psychology|Policy|Letters|One|Disabilities)", text):
            if re.search(r'\(\d{4}\)', text):  # Has year
                return ReferenceType.JOURNAL_ARTICLE
        
        # Special patterns for journal names that don't end with typical keywords
        # Pattern: 'Title', Learning and XXX, ... OR 'Title', PLOS XXX, ...
        # Must come AFTER the title, so we look for comma-space then the journal name
        if re.search(r"'[^']+(?:'[^']+)*'\s*,\s+(?:PLOS|PloS)\s+[A-Z]", text):
            if re.search(r'\(\d{4}\)', text):
                return ReferenceType.JOURNAL_ARTICLE
        
        if re.search(r"'[^']+(?:'[^']+)*'\s*,\s+Learning\s+and\s+[A-Z]", text):
            if re.search(r'\(\d{4}\)', text):
                return ReferenceType.JOURNAL_ARTICLE
        
        # Even broader fallback: year in parens + quoted title + DOI anywhere = journal article
        # This catches edge cases that slip through above patterns
        if re.search(r'\(\d{4}\)', text) and "'" in text and 'doi' in text_lower:
            return ReferenceType.JOURNAL_ARTICLE

        # Book: has year in parens, no website/chapter/journal markers
        # Checked last so journal/website/chapter detection takes priority
        if re.search(r'\(\s*(?:\d{4}[a-z]?|n\.d\.?)\s*\)', text, re.IGNORECASE):
            no_website = 'available at' not in text_lower
            no_chapter = not (re.search(r'\(eds?\.?\)', text, re.IGNORECASE) and ' in ' in text_lower)
            no_vol_issue = not re.search(r',\s*\d+\s*\(\s*\d+\s*\)', text)
            if no_website and no_chapter and no_vol_issue:
                return ReferenceType.BOOK

        return ReferenceType.UNKNOWN
    
    def _parse_authors(self, text: str) -> Tuple[List[Author], str]:
        """Parse author names from beginning of reference.
        
        Handles Harvard format: Surname, F., Surname, F. and Surname, F. (Year)
        """
        authors = []
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        # Find year position to limit author search
        year_match = self.year_regex.search(text)
        if year_match:
            author_section = text[:year_match.start()].strip()
            # START from year position so _extract_year can find it
            remaining = text[year_match.start():]
        else:
            author_section = text
            remaining = text  # no year found
        
        if not author_section:
            return [], remaining
        
        # Check for et al. or et al
        author_section = self.et_al_regex.sub(' ETAL ', author_section)
        
        # First, scan for all author positions
        author_positions = []
        remaining_section = author_section
        
        while remaining_section:
            # Look for surname, initials pattern
            # Surname starts with capital, may have hyphens (Ben-Zvi) or spaces (De Jong)
            match = re.search(r"([A-Z][\w\-\s]+?),\s*([A-Z](?:\.\s*|[A-Z][.\s]?)*[.]?)\s*(?:,\s*and\s+|\s+and\s+|,\s*|\s*\(|\s*$)", remaining_section)
            
            if match:
                surname = match.group(1).strip()
                forenames = match.group(2).strip()
                
                # Fix for multi-word surnames with lowercase prefixes (e.g., "van der Vleuten")
                # Look backwards in remaining_section before this match for lowercase prefixes
                if match.start() > 0:
                    prefix_pattern = re.search(r'([vV]an\s+(?:der|de)\s+)$', remaining_section[:match.start()])
                    if prefix_pattern:
                        surname = prefix_pattern.group(1).strip() + " " + surname
                
                # Extract initials (letters followed by periods)
                initials = ''.join(re.findall(r'([A-Z])\.?', forenames))
                
                author = Author(surname=surname, forenames=forenames, initials=initials)
                authors.append(author)
                author_positions.append((match.start(), match.end()))
                
                # Move past this author
                remaining_section = remaining_section[match.end():]
            else:
                break

        # Fallback for organisation authors that don't match Surname, Initial pattern
        if not authors and author_section:
            clean = author_section.replace(' ETAL', '').strip()
            if clean:
                author = self._parse_single_author(clean)
                if author:
                    authors = [author]

        return authors, remaining
    
    def _parse_single_author(self, text: str) -> Optional[Author]:
        """Parse a single author string."""
        text = text.strip()

        if not text:
            return None

        # Organisation author — keyword detection
        if re.search(
            r'\b(Ltd|Inc|Corp|University|Press|Organization|Organisation|Centre|Center|'
            r'Institute|Council|Government|Department|Ministry|Office|Agency|Committee|'
            r'Foundation|Association|Society|Bureau)\b',
            text, re.IGNORECASE
        ):
            return Author(surname=text, is_organisation=True)

        if ',' in text:
            # "Surname, Forename" — standard Harvard author order
            parts = [p.strip() for p in text.split(',', 1)]
            surname = parts[0]
            forenames = parts[1] if len(parts) > 1 else ""
            initials = "".join([name[0] for name in forenames.split() if name and name[0].isalpha()])
            return Author(surname=surname, forenames=forenames, initials=initials)

        words = text.split()
        if len(words) == 1:
            return Author(surname=text)

        # No comma. Could be a Cite Them Right editor in "Initial(s). Surname"
        # order (e.g. "S.M. Smith"), a "Forename Surname" person, or an
        # organisation. Organisations typically carry lowercase function
        # words ("Department for Education"); personal names do not.
        looks_initials_first = re.match(r'^(?:[A-Z]\.?\s*){1,3}\s*[A-Z][\w\-]+$', text)
        has_lowercase_word = any(w[:1].islower() for w in words)
        if looks_initials_first or (not has_lowercase_word and len(words) <= 3):
            *fore, surname = words
            forenames = " ".join(fore)
            initials = "".join(c for c in forenames if c.isupper())
            return Author(surname=surname, forenames=forenames, initials=initials)

        # Otherwise treat as an organisation name
        return Author(surname=text, is_organisation=True)
    
    def _parse_editor_list(self, section: str) -> List[Author]:
        """Parse the editor clause of a book chapter.

        Cite Them Right gives chapter editors in "Initial(s). Surname"
        order (e.g. "S.M. Smith and K. Jones"), the reverse of the
        author-list order. Some sources instead reuse the author form
        ("Smith, S.M. and Jones, K."). Both are handled here.
        """
        section = re.sub(r'^\s*in\s+', '', section.strip(), flags=re.IGNORECASE).strip()
        if not section:
            return []

        # "Surname, Initial." order at the start -> reuse the author parser
        if re.match(r'^[A-Z][\w\-]+,\s*[A-Z]', section):
            editors, _ = self._parse_authors(section + ' ')
            if editors:
                return editors

        # Cite Them Right "Initial. Surname" order, joined by ',', 'and' or '&'
        editors = []
        for part in re.split(r'\s*(?:,|;|\band\b|&)\s*', section):
            part = part.strip()
            if not part:
                continue
            author = self._parse_single_author(part)
            if author:
                editors.append(author)
        return editors

    def _extract_year(self, text: str) -> Tuple[Optional[str], str]:
        """Extract year from reference."""
        # Match year in parentheses: (2021) or (n.d.) etc.
        match = self.year_regex.search(text)
        if match:
            year = match.group(1)
            # Clean remaining text - everything after the year match
            remaining = text[match.end():].strip()
            return year, remaining
        # Year not in parentheses (malformed). Capture a bare 4-digit year
        # so the validator can flag the missing parentheses — one of the
        # most common Cite Them Right errors.
        bare = re.search(r'(?<!\d)(1[5-9]\d{2}|20\d{2})(?!\d)', text)
        if bare:
            return bare.group(1), text[bare.end():].strip()
        return None, text.strip()
    
    def _parse_journal_article(self, ref: Reference) -> None:
        """Parse a journal article reference."""
        # Extract authors
        ref.authors, remaining = self._parse_authors(ref.raw_text)
        
        # Extract year
        ref.year, remaining = self._extract_year(remaining)
        
        # Look for article title in single quotes (before comma separating from journal)
        # Pattern: 'Title text', Journal Name
        # Title may contain internal quotes like "students' self-assessment"
        # Use simpler pattern: grab everything between first ' and last ', then journal
        title_match = re.search(r"'(.+)'\s*,\s+([A-Z][A-Za-z\s&\-]+?)\s*(?=\.|,\s*\d|doi:|http|$)", remaining, re.DOTALL)
        
        if title_match:
            ref.title = title_match.group(1)
            # The journal name follows the title - clean up
            pub_candidate = title_match.group(2).strip()
            pub_clean = re.sub(r'\s*[,.]$', '', pub_candidate)  # Remove trailing punctuation
            ref.publication = pub_clean
            remaining = remaining.replace(title_match.group(0), '', 1)
        else:
            # Fallback: try to find title before journal name
            ref.title = self._extract_title(remaining)
        
        # Extract publication (journal name) - look for italic markers or just text before volume
        if not ref.publication:
            journal_match = re.search(r"\*([^*]+)\*", remaining)
            if journal_match:
                ref.publication = journal_match.group(1)
            else:
                # Try: title, followed by comma, then journal name before volume
                jour_fallback = re.search(r"[,'\"]\s+([A-Z][A-Za-z\s&\-]+?),?\s*\d+\s*\(", remaining)
                if jour_fallback:
                    ref.publication = jour_fallback.group(1).strip()
        
        # Extract volume, issue, pages
        self._extract_vol_issue_pages(ref, ref.raw_text)
        
        # Extract DOI from full text (not remaining, which has been modified)
        doi_match = re.search(self.DOI_PATTERN, ref.raw_text, re.IGNORECASE)
        if doi_match:
            ref.doi = doi_match.group(1)
    
    def _parse_book(self, ref: Reference) -> None:
        """Parse a book reference."""
        ref.authors, remaining = self._parse_authors(ref.raw_text)
        ref.year, remaining = self._extract_year(remaining)
        
        # Book title: try *Title* (correct Harvard italics) then 'Title' (quoted/malformed)
        italic_match = re.search(r"\*([^*]+)\*", remaining)
        if italic_match:
            ref.title = italic_match.group(1).strip().strip("'")
            remaining = remaining.replace(italic_match.group(0), '', 1)
        else:
            quote_match = re.search(r"'([^']+)'", remaining)
            if quote_match:
                ref.title = quote_match.group(1).strip()
                remaining = remaining.replace(quote_match.group(0), '', 1)
            else:
                # Bare, non-italicised title (malformed). Still parse it so
                # the validator can flag the missing italics.
                ref.title = self._extract_title(remaining)
                if ref.title:
                    remaining = remaining.replace(ref.title, '', 1)
        
        # Edition
        ed_match = re.search(r'(\d+)(?:st|nd|rd|th)?\s+edn?\.?', remaining, re.IGNORECASE)
        if ed_match:
            ref.edition = ed_match.group(1)
        
        # Publisher and place (typically at end: Place: Publisher.)
        place_pub_match = re.search(r'(\w[^,:]+):\s*([^,.]+)', remaining)
        if place_pub_match:
            ref.place = place_pub_match.group(1).strip()
            ref.publisher = place_pub_match.group(2).strip()
    
    def _parse_website(self, ref: Reference) -> None:
        """Parse a website reference."""
        ref.authors, remaining = self._parse_authors(ref.raw_text)
        ref.year, remaining = self._extract_year(remaining)
        
        # Title (italicised in Cite Them Right). Fall back to a bare title
        # before "Available at:" so a malformed (non-italicised) reference
        # still parses and the validator/corrector can act on it.
        italic_match = re.search(r"\*([^.]+)\*", remaining)
        if italic_match:
            ref.title = italic_match.group(1).strip()
        else:
            title_text = re.split(r'\bAvailable\s+at:', remaining, maxsplit=1, flags=re.IGNORECASE)[0]
            ref.title = self._extract_title(title_text)
        
        # URL
        url_match = re.search(self.URL_PATTERN, remaining)
        if url_match:
            ref.url = url_match.group(1)
        
        # Access date
        access_match = re.search(r'Accessed:\s*(\d{1,2}\s+\w+\s+\d{4}|\d{4}|\w+\s+\d{4})', remaining, re.IGNORECASE)
        if access_match:
            ref.access_date = access_match.group(1)
    
    def _parse_chapter(self, ref: Reference) -> None:
        """Parse a book chapter reference. Handles Harvard format:
        Author, A. (Year) 'Chapter Title', in Editor, E. (ed.) Book Title. Place: Publisher, pp. X-Y.
        """
        ref.authors, remaining = self._parse_authors(ref.raw_text)
        ref.year, remaining = self._extract_year(remaining)
        
        # Chapter title (in single quotes, before 'in')
        chapter_match = re.search(r"'([^']+)'\s*,?\s+in\s+", remaining, re.IGNORECASE)
        if chapter_match:
            ref.title = chapter_match.group(1)
            # Remove the matched part
            remaining = remaining[chapter_match.end():]
        
        # Parse editors: they sit between 'in' and the (ed.)/(eds) marker.
        # Cite Them Right uses (ed.) for one editor and (eds) for several
        # (no period on the plural), so the period is optional here.
        ed_match = re.search(r"\(eds?\.?\)", remaining, re.IGNORECASE)
        if ed_match:
            editors_section = remaining[:ed_match.start()].strip()
            ref.editors = self._parse_editor_list(editors_section)
            
            # Get text after (ed.) or (eds.) for book title
            after_ed = remaining[ed_match.end():].strip()
            
            # Book title ends with a period, but we need to stop before place: publisher
            # Look for pattern: Book Title. Place: Publisher
            # The book title is everything up to the last period before "Place:"
            book_match = re.search(r'^([^.]+(?:\.[^.:]+)?)\.\s*([^:]+):\s*([^,]+)', after_ed)
            if book_match:
                ref.publication = book_match.group(1).strip()
                ref.place = book_match.group(2).strip()
                ref.publisher = book_match.group(3).strip()
            else:
                # Fallback: just take everything up to first period
                simple_match = re.search(r'^([^.]+)', after_ed)
                if simple_match:
                    ref.publication = simple_match.group(1).strip()
        
        # Extract DOI/URL
        doi_match = re.search(self.DOI_PATTERN, ref.raw_text, re.IGNORECASE)
        if doi_match:
            ref.doi = doi_match.group(1)
        
        url_match = re.search(self.URL_PATTERN, ref.raw_text)
        if url_match:
            ref.url = url_match.group(1)
        
        # Pages
        self._extract_vol_issue_pages(ref, ref.raw_text)
    
    def _parse_generic(self, ref: Reference) -> None:
        """Fallback generic parser."""
        ref.authors, remaining = self._parse_authors(ref.raw_text)
        ref.year, remaining = self._extract_year(remaining)
        ref.title = self._extract_title(remaining)
    
    def _extract_title(self, text: str) -> str:
        """Extract title from remaining text (called after year has been consumed)."""
        text = text.lstrip(' .')
        # Title is everything up to the first sentence-ending full stop
        match = re.search(r'^([^.]+?)\.', text)
        if match:
            return match.group(1).strip()
        # Fallback: everything up to the first comma or end of string
        match = re.search(r'^([^,]+)', text)
        if match:
            return match.group(1).strip()
        return text.strip()
    
    def _extract_vol_issue_pages(self, ref: Reference, text: str) -> None:
        """Extract volume, issue, and pages."""
        # First remove year to avoid confusion (year is already extracted)
        year_pattern = re.compile(r'\(\s*(\d{4}|n\.d\.|n\.d|nd|forthcoming|in\s+press)\s*\)')
        text_no_year = year_pattern.sub('', text, count=1)
        
        # Volume - look for pattern: Journal, 43(10) or Journal, 43
        vol_match = re.search(r'[Vv]ol\.?\s*(\d+)', text_no_year)
        if vol_match:
            ref.volume = vol_match.group(1)
        else:
            # Try number followed by issue in parens or at end
            vol_match = re.search(r',\s+(\d+)\s*\(', text_no_year)
            if vol_match:
                ref.volume = vol_match.group(1)
        
        # Issue in parentheses (after volume pattern, to avoid matching year)
        issue_match = re.search(r'\((\d+)\)', text_no_year)
        if issue_match:
            ref.issue = issue_match.group(1)
        
        # Pages
        page_match = re.search(r'pp\.?\s*(\d+[\u2013\u2014-]\d+)', text)
        if page_match:
            # Normalize dash types
            ref.pages = page_match.group(1).replace('\u2013', '-').replace('\u2014', '-')
        else:
            # Try :45-67 pattern
            page_match = re.search(r':\s*(\d+[\u2013\u2014-]\d+)', text)
            if page_match:
                ref.pages = page_match.group(1).replace('\u2013', '-').replace('\u2014', '-')
