"""
Harvard Reference Verifier
Verifies that references actually exist via external APIs.
"""

import re
import urllib.request
import urllib.error
import urllib.parse
import json
import logging
from typing import Optional, Dict, Any, Tuple, List
from .models import Reference, ReferenceType

logger = logging.getLogger(__name__)


class ReferenceVerifier:
    """Verifier for checking reference existence via external APIs."""
    
    def __init__(self):
        self.crossref_base = "https://api.crossref.org/works"
        self.google_books_base = "https://www.googleapis.com/books/v1/volumes"
    
    def verify(self, ref: Reference) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Verify a reference exists.
        Returns: (found, message, metadata)
        """
        # A DOI is the most reliable key — prefer it even when type
        # detection failed or mis-classified a publisher-page dump.
        if ref.doi:
            return self._verify_by_doi(ref)
        if ref.ref_type == ReferenceType.JOURNAL_ARTICLE:
            return self._verify_journal_article(ref)
        elif ref.ref_type == ReferenceType.BOOK:
            return self._verify_book(ref)
        else:
            return False, "Cannot verify: insufficient metadata for lookup", None
    
    def _verify_journal_article(self, ref: Reference) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Verify journal article via Crossref."""
        # If we have a DOI, use that first (most reliable)
        if ref.doi:
            return self._verify_by_doi(ref)
        
        if not ref.title:
            return False, "Cannot verify: no title provided", None
        
        query_params = []
        
        # Build query
        if ref.title:
            # Clean title for URL encoding - replace unicode dashes with ASCII
            clean_title = ref.title.replace('\u2014', '-').replace('\u2013', '-').replace('\u2018', "'").replace('\u2019', "'")
            query_params.append(f"query.title={urllib.parse.quote(clean_title, safe='')}")
        
        if ref.authors:
            # Use first author surname
            first_author = ref.authors[0]
            query_params.append(f"query.author={urllib.parse.quote(first_author.surname, safe='')}")
        
        if ref.year:
            # Crossref uses hyphenated param names and accepts comma-separated range
            query_params.append(f"filter=from-pub-date:{ref.year},until-pub-date:{ref.year}")
        
        query_string = "&".join(query_params)
        url = f"{self.crossref_base}?{query_string}"
        
        return self._call_crossref(url, ref)
    
    def _verify_book(self, ref: Reference) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Verify book via Google Books API."""
        if not ref.title:
            return False, "Cannot verify: no title provided", None
        
        query_parts = [ref.title]
        
        if ref.authors:
            query_parts.append(ref.authors[0].full_name())
        
        if ref.publisher:
            query_parts.append(ref.publisher)
        
        query = " ".join(query_parts)
        url = f"{self.google_books_base}?q={urllib.parse.quote(query)}&maxResults=5"
        
        return self._call_google_books(url, ref)
    
    def _verify_by_doi(self, ref: Reference) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Verify reference by DOI."""
        if not ref.doi:
            return False, "No DOI provided", None
        
        url = f"{self.crossref_base}/{ref.doi}"
        found, message, metadata = self._call_crossref(url, ref, single=True)
        
        if not found or not metadata:
            return found, message, metadata
        
        # Run detailed comparison and collect mismatches
        mismatches = self._compare_with_crossref(ref, metadata)
        
        if mismatches:
            mismatch_str = "; ".join(mismatches)
            return False, f"Mismatches found: {mismatch_str}", metadata
        
        return True, "Found via Crossref DOI — all details verified", metadata
    
    def _compare_with_crossref(self, ref: Reference, metadata: Dict[str, Any]) -> List[str]:
        """Compare reference against Crossref metadata. Return list of mismatches."""
        mismatches = []
        
        # Check year
        if ref.year:
            date_parts = metadata.get('published-print', {}).get('date-parts', [])
            if not date_parts or not date_parts[0]:
                date_parts = metadata.get('published-online', {}).get('date-parts', [])
            if date_parts and date_parts[0]:
                item_year = str(date_parts[0][0])
                if item_year != ref.year:
                    mismatches.append(f"year: Crossref shows {item_year}, reference has {ref.year}")
        
        # Check title
        if ref.title:
            item_titles = metadata.get('title', [])
            if item_titles:
                # Normalize both titles for comparison
                item_title = self._normalize_text(item_titles[0])
                ref_title = self._normalize_text(ref.title)
                # Allow partial matches but flag significant differences
                if ref_title not in item_title and item_title not in ref_title:
                    if len(ref.title) > 40 or len(item_titles[0]) > 40:
                        mismatches.append(f"title mismatch: '{ref.title[:40]}...' vs Crossref '{item_titles[0][:40]}...'")
                    else:
                        mismatches.append(f"title mismatch: reference '{ref.title}' vs Crossref '{item_titles[0]}'")
        
        # Check journal/container
        if ref.publication:
            # Crossref uses short-container-title or container-title
            item_journals = metadata.get('short-container-title', [])
            if not item_journals:
                item_journals = metadata.get('container-title', [])
            if item_journals and item_journals[0]:
                item_journal = self._normalize_journal(item_journals[0])
                ref_journal = self._normalize_journal(ref.publication)
                # Check for significant differences (not just abbreviation variations)
                if not self._journals_similar(ref_journal, item_journal):
                    if len(ref.publication) > 20 or len(item_journals[0]) > 20:
                        # For long names, just show start
                        mismatches.append(f"journal mismatch: '{ref.publication[:25]}...' vs Crossref '{item_journals[0][:25]}...'")
                    else:
                        mismatches.append(f"journal mismatch: reference has '{ref.publication}', Crossref shows '{item_journals[0]}'")
        
        # Check authors
        if ref.authors:
            item_authors = metadata.get('author', [])
            ref_first_author = ref.authors[0].surname.lower() if ref.authors else None
            if ref_first_author and item_authors:
                # Check if first author matches any author in the Crossref list
                first_author_found = False
                for author in item_authors[:3]:  # Check first 3 authors
                    family_name = str(author.get('family', '')).lower()
                    if family_name == ref_first_author or (len(ref_first_author) >= 4 and ref_first_author in family_name):
                        first_author_found = True
                        break
                if not first_author_found:
                    crossref_first = item_authors[0].get('family', 'Unknown') if item_authors else 'Unknown'
                    mismatches.append(f"first author mismatch: reference has '{ref.authors[0].surname}', Crossref shows '{crossref_first}'")
        
        # Check volume
        if ref.volume:
            item_volume = str(metadata.get('volume', ''))
            if item_volume and ref.volume != item_volume:
                mismatches.append(f"volume: reference has {ref.volume}, Crossref shows {item_volume}")
        
        # Check issue
        if ref.issue:
            item_issue = str(metadata.get('issue', ''))
            if item_issue and ref.issue != item_issue:
                mismatches.append(f"issue: reference has {ref.issue}, Crossref shows {item_issue}")
        
        # Check page numbers
        if ref.pages:
            item_page = metadata.get('page', '')
            if item_page:
                def _norm_pages(p: str) -> str:
                    return re.sub(r'[‒–—―]', '-', p).strip()
                if _norm_pages(ref.pages) != _norm_pages(item_page):
                    mismatches.append(f"pages: reference has {ref.pages}, Crossref shows {item_page}")
        
        return mismatches
    
    def _normalize_text(self, text: str) -> str:
        """Normalize text for comparison (handle Unicode differences)."""
        # Convert to lowercase
        text = text.lower()
        # Replace curly/smart quotes with straight quotes
        text = text.replace('\u2018', "'").replace('\u2019', "'")  # Left/right single quotes
        text = text.replace('\u201c', '"').replace('\u201d', '"')  # Left/right double quotes
        # Replace various dash types with standard hyphen
        text = text.replace('\u2014', '-').replace('\u2013', '-')  # Em dash, en dash
        # Replace ellipsis
        text = text.replace('\u2026', '...')
        # Normalize whitespace
        text = ' '.join(text.split())
        return text.strip()
    
    def _normalize_journal(self, name: str) -> str:
        """Normalize journal name for comparison."""
        name = name.lower()
        # Remove punctuation except alphanumeric and spaces first, so abbreviated
        # forms like "Front. Educ." become "front educ" before expansion
        name = re.sub(r'[^\w\s]', '', name)
        name = ' '.join(name.split())
        # Expand common abbreviations word-by-word
        abbreviations = {
            'front': 'frontiers',
            'educ': 'education',
            'sci': 'science',
            'psychol': 'psychology',
            'res': 'research',
            'int': 'international',
            'j': 'journal',
        }
        name = ' '.join(abbreviations.get(w, w) for w in name.split())
        # Remove filler words that carry no meaning for matching.
        # Keep 'journal' and 'review' — they are significant for acronym computation
        # (e.g. "AJE" = "american journal education", initials "aje").
        for word in ['the', 'in', 'and', 'of', 'for', 'a', 'an']:
            name = re.sub(rf'\b{word}\b', '', name)
        name = ' '.join(name.split())
        return name.strip()
    
    def _journals_similar(self, ref_journal: str, item_journal: str) -> bool:
        """Check if two journal names are similar enough."""
        # Exact match after normalization
        if ref_journal == item_journal:
            return True
        
        # One contains the other
        if ref_journal in item_journal or item_journal in ref_journal:
            return True
        
        # Get first letters of each word for acronym matching
        ref_initials = ''.join(word[0] for word in ref_journal.split() if word)
        item_initials = ''.join(word[0] for word in item_journal.split() if word)
        
        # Check if one is an acronym of the other
        # Example: "jalt" vs "journal of applied learning and teaching"
        if len(ref_journal) <= 5 and len(item_journal) > 10:
            # ref_journal might be an acronym
            if ref_journal == item_initials[:len(ref_journal)]:
                return True
        if len(item_journal) <= 5 and len(ref_journal) > 10:
            # item_journal might be an acronym
            if item_journal == ref_initials[:len(item_journal)]:
                return True
        
        # Initials match — require exact equality to avoid false positives
        # (e.g. "ae" should not match "aes")
        if len(ref_initials) >= 2 and len(item_initials) >= 2:
            if ref_initials == item_initials:
                return True
        
        # Check for significant word overlap
        ref_words = set(ref_journal.split())
        item_words = set(item_journal.split())
        if not ref_words or not item_words:
            return False
        common = ref_words & item_words
        
        # If they share at least 2 significant words, consider them similar
        if len(common) >= 2 and len(common) >= min(len(ref_words), len(item_words)) * 0.5:
            return True
        
        return False
    
    def _crossref_get(self, url: str) -> Optional[Dict[str, Any]]:
        """GET a Crossref URL and return the parsed 'message', or None."""
        try:
            req = urllib.request.Request(
                url,
                headers={
                    'User-Agent': 'CiteThemRight-Validator/1.0 (mailto:validation@example.com)',
                    'Accept': 'application/json'
                }
            )
            with urllib.request.urlopen(req, timeout=15) as response:
                data = json.loads(response.read().decode('utf-8'))
                return data.get('message')
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            logger.error(f"Crossref HTTP error: {e.code}")
            return None
        except urllib.error.URLError as e:
            logger.error(f"Crossref connection error: {e.reason}")
            return None
        except (json.JSONDecodeError, Exception) as e:
            logger.error(f"Crossref error: {e}")
            return None

    def fetch_by_doi(self, doi: str) -> Optional[Dict[str, Any]]:
        """Fetch the canonical Crossref record for a DOI.

        Returns the metadata dict if the DOI resolves, else None
        (None means the DOI is not registered in Crossref).
        """
        if not doi:
            return None
        doi = doi.strip().rstrip('.')
        url = f"{self.crossref_base}/{urllib.parse.quote(doi, safe='/')}"
        return self._crossref_get(url)

    def search_bibliographic(self, query: str, rows: int = 5) -> List[Dict[str, Any]]:
        """Search Crossref with a free-form citation string.

        Uses query.bibliographic, Crossref's reference matcher, which is
        designed for messy/unstructured citations. Returns scored items
        (highest Crossref relevance score first).
        """
        if not query or not query.strip():
            return []
        q = urllib.parse.quote(' '.join(query.split())[:500], safe='')
        url = f"{self.crossref_base}?query.bibliographic={q}&rows={rows}"
        message = self._crossref_get(url)
        if not message:
            return []
        return message.get('items', [])

    def _call_crossref(self, url: str, ref: Reference, single: bool = False) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Call Crossref API."""
        try:
            req = urllib.request.Request(
                url,
                headers={
                    'User-Agent': 'CiteThemRight-Validator/1.0 (mailto:validation@example.com)',
                    'Accept': 'application/json'
                }
            )
            
            with urllib.request.urlopen(req, timeout=15) as response:
                data = json.loads(response.read().decode('utf-8'))
                
                if single:
                    # Single item lookup
                    message = data.get('message', {})
                    return True, "Found via Crossref DOI", message
                else:
                    # Search results
                    items = data.get('message', {}).get('items', [])
                    
                    if not items:
                        return False, "No matches found in Crossref", None
                    
                    # Check for exact or near-exact match
                    best_match = self._find_best_match(items, ref)
                    
                    if best_match:
                        return True, "Found matching record in Crossref", best_match
                    else:
                        return False, "No confident match in Crossref", None
                        
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return False, "DOI not found in Crossref", None
            logger.error(f"Crossref HTTP error: {e.code}")
            return False, f"Crossref API error: {e.code}", None
            
        except urllib.error.URLError as e:
            logger.error(f"Crossref connection error: {e.reason}")
            return False, "Unable to reach Crossref", None
            
        except json.JSONDecodeError:
            return False, "Invalid response from Crossref", None
        
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return False, f"Error during verification: {str(e)}", None
    
    def _call_google_books(self, url: str, ref: Reference) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Call Google Books API."""
        try:
            req = urllib.request.Request(url)
            
            with urllib.request.urlopen(req, timeout=15) as response:
                data = json.loads(response.read().decode('utf-8'))
                
                total_items = data.get('totalItems', 0)
                
                if total_items == 0:
                    return False, "No matches found in Google Books", None
                
                items = data.get('items', [])
                best_match = self._find_best_book_match(items, ref)
                
                if best_match:
                    return True, "Found matching record in Google Books", best_match
                else:
                    return False, "No confident match in Google Books", None
                    
        except urllib.error.HTTPError as e:
            logger.error(f"Google Books HTTP error: {e.code}")
            return False, f"Google Books API error: {e.code}", None
            
        except urllib.error.URLError as e:
            logger.error(f"Google Books connection error: {e.reason}")
            return False, "Unable to reach Google Books", None
            
        except json.JSONDecodeError:
            return False, "Invalid response from Google Books", None
        
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return False, f"Error during verification: {str(e)}", None
    
    def _find_best_match(self, items: list, ref: Reference) -> Optional[Dict[str, Any]]:
        """Find best matching item from Crossref results."""
        for item in items:
            # Check title similarity using the same normalization as DOI comparison
            item_title = self._normalize_text(item.get('title', [''])[0] if item.get('title') else '')
            ref_title = self._normalize_text(ref.title) if ref.title else ''

            title_match = ref_title and (ref_title in item_title or item_title in ref_title)
            
            # Check author matching (first author surname)
            author_match = False
            item_authors = item.get('author', [])
            if ref.authors and item_authors:
                ref_surname = ref.authors[0].surname.lower()
                for author in item_authors:
                    family_name = str(author.get('family', '')).lower()
                    if family_name == ref_surname or (len(ref_surname) >= 4 and ref_surname in family_name):
                        author_match = True
                        break
            
            # Check year matching
            year_match = True  # Default to True if we don't have year data
            if ref.year:
                # Crossref uses 'published-print' or 'published-online' dates
                date_parts = item.get('published-print', {}).get('date-parts', [])
                if not date_parts or not date_parts[0]:
                    date_parts = item.get('published-online', {}).get('date-parts', [])
                
                if date_parts and date_parts[0]:
                    item_year = str(date_parts[0][0])  # First element is year
                    if item_year != ref.year:
                        year_match = False
            
            # Must match on title AND author AND year
            if title_match and author_match and year_match:
                return item
        
        return None
    
    def _find_best_book_match(self, items: list, ref: Reference) -> Optional[Dict[str, Any]]:
        """Find best matching item from Google Books results."""
        ref_title = self._normalize_text(ref.title) if ref.title else ''

        for item in items:
            volume = item.get('volumeInfo', {})
            title = self._normalize_text(volume.get('title', ''))

            if not ref_title or not (ref_title in title or title in ref_title):
                continue

            # If author info is available, require it to match too
            if ref.authors:
                item_authors = volume.get('authors', [])
                if item_authors:
                    ref_surname = ref.authors[0].surname.lower()
                    author_found = any(
                        ref_surname == a.lower().split()[-1] or
                        (len(ref_surname) >= 4 and ref_surname in a.lower())
                        for a in item_authors
                    )
                    if not author_found:
                        continue

            return volume

        return None
