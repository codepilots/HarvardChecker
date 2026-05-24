"""
Reference Checker
=================

DOI-first verification with mix-up detection, designed for badly-formed,
copy-pasted-from-anywhere input.

Strategy:
  1. Pull a DOI out of the text (robust to resolver / ezproxy URLs).
  2. If there is a DOI, fetch the *canonical* Crossref record and confirm
     it really exists. Then cross-check loose signals scraped from the
     original text (authors / year / title words) against that record so
     a swapped or mistyped DOI is caught instead of silently "verified".
  3. If there is no DOI, throw the whole messy string at Crossref's
     bibliographic matcher and corroborate the best candidate the same way.
  4. Build the well-formed Cite Them Right reference from the authoritative
     Crossref metadata, never from the messy input.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any

from .models import Reference, Author, ReferenceType
from .parser import ReferenceParser
from .verifier import ReferenceVerifier


_STOPWORDS = {
    'the', 'a', 'an', 'of', 'in', 'on', 'for', 'and', 'to', 'with', 'from',
    'by', 'at', 'as', 'is', 'are', 'be', 'this', 'that', 'using', 'use',
    'into', 'over', 'under', 'via', 'an', 'or', 'no', 'not',
}


def _strip_accents(s: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFKD', s)
                   if not unicodedata.combining(c))


def _norm(s: str) -> str:
    """Lowercase, de-accent, strip punctuation, collapse whitespace."""
    s = _strip_accents(s or '').lower()
    s = re.sub(r'[^\w\s]', ' ', s)
    return ' '.join(s.split())


@dataclass
class CheckResult:
    original: str
    doi: Optional[str] = None
    # VERIFIED | MISMATCH | NOT_FOUND | UNVERIFIED
    status: str = "UNVERIFIED"
    method: str = ""                       # "doi" | "title-search"
    matched: List[str] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    crossref_title: Optional[str] = None
    well_formed: Optional[str] = None
    reference: Optional[Reference] = None


class ReferenceChecker:
    """Orchestrates DOI-first / title-search verification + CTR output."""

    def __init__(self, verifier: Optional[ReferenceVerifier] = None):
        self.verifier = verifier or ReferenceVerifier()
        self._doi_re = ReferenceParser.DOI_PATTERN

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def check(self, raw_text: str) -> CheckResult:
        text = ' '.join((raw_text or '').split()).strip()
        result = CheckResult(original=text)
        if not text:
            result.flags.append("empty input")
            return result

        signals = self._signals(text)
        doi = self._extract_doi(text)

        if doi:
            result.doi = doi
            result.method = "doi"
            meta = self.verifier.fetch_by_doi(doi)
            if meta is None:
                result.status = "NOT_FOUND"
                result.flags.append(
                    f"DOI '{doi}' does not resolve in Crossref — "
                    f"it may be mistyped, fabricated, or not yet registered"
                )
                return result
            self._assess(result, meta, signals, via="doi")
            return result

        # No DOI -> Crossref free-form bibliographic matcher
        result.method = "title-search"
        items = self.verifier.search_bibliographic(text)
        if not items:
            result.status = "NOT_FOUND"
            result.flags.append(
                "no DOI present and no Crossref match for the citation text"
            )
            return result
        best, best_frac = items[0], -1.0
        for it in items[:5]:
            frac = self._title_fraction(it, signals)
            if frac > best_frac:
                best, best_frac = it, frac
        self._assess(result, best, signals, via="search")
        return result

    def build_reference_from_crossref(self, meta: Dict[str, Any]) -> Reference:
        """Map a Crossref record into a Reference for CTR formatting."""
        ref = Reference(raw_text="")
        ref.ref_type = {
            'journal-article': ReferenceType.JOURNAL_ARTICLE,
            'book-chapter': ReferenceType.BOOK_CHAPTER,
            'book': ReferenceType.BOOK,
            'monograph': ReferenceType.BOOK,
            'reference-book': ReferenceType.BOOK,
        }.get(meta.get('type', ''), ReferenceType.JOURNAL_ARTICLE)

        ref.authors = self._people(meta.get('author', []))
        ref.editors = self._people(meta.get('editor', []))
        ref.year = self._crossref_year(meta)
        ref.title = ((meta.get('title') or [''])[0] or '').strip()
        cont = meta.get('container-title') or []
        ref.publication = cont[0].strip() if cont else ''
        ref.volume = str(meta['volume']) if meta.get('volume') else None
        ref.issue = str(meta['issue']) if meta.get('issue') else None
        if meta.get('page'):
            ref.pages = re.sub(r'[‒-―]', '-', str(meta['page']))
        ref.publisher = (meta.get('publisher') or '').strip()
        ref.doi = meta.get('DOI')
        return ref

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #
    @staticmethod
    def _people(entries: List[Dict[str, Any]]) -> List[Author]:
        people: List[Author] = []
        for a in entries:
            fam = (a.get('family') or '').strip()
            giv = (a.get('given') or '').strip()
            if not fam:
                if a.get('name'):
                    people.append(Author(surname=a['name'].strip(),
                                          is_organisation=True))
                continue
            initials = ''.join(p[0] for p in re.split(r'[\s\-.]+', giv) if p)
            people.append(Author(surname=fam, forenames=giv,
                                  initials=initials))
        return people

    def _extract_doi(self, text: str) -> Optional[str]:
        m = re.search(self._doi_re, text, re.IGNORECASE)
        return m.group(1) if m else None

    def _signals(self, text: str) -> Dict[str, Any]:
        norm = _norm(text)
        years = set(re.findall(r'(?<!\d)(1[5-9]\d{2}|20\d{2})(?!\d)', text))
        return {'norm': norm, 'tokens': set(norm.split()), 'years': years}

    @staticmethod
    def _crossref_year(meta: Dict[str, Any]) -> Optional[str]:
        for key in ('issued', 'published-print',
                    'published-online', 'published'):
            dp = (meta.get(key) or {}).get('date-parts') or []
            if dp and dp[0] and dp[0][0]:
                return str(dp[0][0])
        return None

    def _title_fraction(self, meta: Dict[str, Any],
                        signals: Dict[str, Any]) -> float:
        """Fraction of the record's significant title words present
        in the original text."""
        titles = meta.get('title') or []
        if not titles:
            return 0.0
        words = [w for w in _norm(titles[0]).split()
                 if len(w) > 3 and w not in _STOPWORDS]
        if not words:
            return 0.0
        hits = sum(1 for w in words if w in signals['tokens'])
        return hits / len(words)

    def _assess(self, result: CheckResult, meta: Dict[str, Any],
                signals: Dict[str, Any], via: str) -> None:
        ref = self.build_reference_from_crossref(meta)
        result.reference = ref
        result.well_formed = ref.to_harvard()
        ctitle = (meta.get('title') or [''])[0]
        result.crossref_title = ctitle

        tfrac = self._title_fraction(meta, signals)

        fam_map = {(a.get('family') or ''): _norm(a.get('family') or '')
                   for a in meta.get('author', []) if a.get('family')}
        author_hits = [disp for disp, n in fam_map.items()
                       if n and n in signals['norm']]

        cyear = self._crossref_year(meta)
        text_years = {y for y in signals['years'] if y.isdigit()}
        year_conflict = bool(
            text_years and cyear and cyear not in text_years and
            all(abs(int(y) - int(cyear)) > 1 for y in text_years)
        )

        # -- corroboration summary --
        if tfrac >= 0.55:
            result.matched.append(
                f"title ({int(tfrac * 100)}% of the record's title words "
                f"appear in your text)"
            )
        if author_hits:
            result.matched.append(
                f"author(s) {', '.join(author_hits[:3])} appear in your text"
            )
        if cyear and text_years and not year_conflict:
            result.matched.append(f"year {cyear}")

        # -- discrepancies --
        if year_conflict:
            result.flags.append(
                f"year differs — record says {cyear}, "
                f"your text says {', '.join(sorted(text_years))}"
            )
        if fam_map and not author_hits:
            shown = ', '.join(list(fam_map)[:3])
            result.flags.append(
                f"none of the record's authors ({shown}…) appear in your "
                f"text — possible mixed-up / wrong DOI"
            )
        if tfrac < 0.3:
            result.flags.append(
                f"title does not match the record: "
                f"'{ctitle[:75]}'"
            )

        # -- verdict --
        if via == "doi":
            if tfrac >= 0.55 and author_hits and not year_conflict:
                result.status = "VERIFIED"
            elif tfrac < 0.3 or (fam_map and not author_hits):
                result.status = "MISMATCH"
            else:
                result.status = "UNVERIFIED"
        else:  # title-search (no DOI in source)
            if tfrac >= 0.6 and author_hits:
                result.status = "VERIFIED"
                result.matched.append(
                    f"matched via Crossref search (no DOI in source); "
                    f"DOI resolved to {ref.doi}"
                )
            elif tfrac >= 0.45:
                result.status = "UNVERIFIED"
                result.flags.append(
                    f"closest Crossref candidate (not confident): "
                    f"'{ctitle[:75]}'"
                )
            else:
                result.status = "NOT_FOUND"
                result.flags.append(
                    f"no confident Crossref match; closest was "
                    f"'{ctitle[:75]}'"
                )
                result.well_formed = None
                result.reference = None
