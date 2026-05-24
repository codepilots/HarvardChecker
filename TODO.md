# TODO

## Known Limitations

### Parsing

- **Apostrophes in article titles** — titles containing a single quote (e.g. *"University students' self-assessment..."*) break the parser's title-extraction regex, which uses `'...'` as a delimiter. The closing quote is matched too early.
- **Article-number pagination** — some journals use article numbers instead of page ranges (e.g. `87, 102015`). The parser does not reliably extract volume, issue, and article number from this format.
- **Book chapters with `Available at:`** — a chapter reference that also includes a DOI URL can be misclassified as a website because the `Available at:` trigger fires before the book-chapter pattern is checked.
- **Online-first / ahead-of-print articles** — articles with no volume or issue yet (just a DOI) are not always detected as journal articles.
- **`et al.` in input** — references pasted with `et al.` are accepted but the suppressed authors are lost; there is no way to recover them without an API lookup.

### Verification

- **`verifier.py` does not check year mismatches** — the old verifier can return "found" even when the year in the reference does not match the Crossref record. `checker.py` fixes this but is not yet wired into the CLI.
- **Website references cannot be verified** — there is no registry to confirm a URL was live at the access date stated in the reference.
- **Crossref rate limits** — no retry / back-off logic; repeated batch runs will hit 429 errors silently.
- **Google Books fallback is unreliable** — the Books API returns inconsistent metadata for older or non-English titles.

### Validation

- **Organisation authors** — references where the author is a corporate body (e.g. `World Health Organisation`) are not always handled correctly; the validator may flag a missing forename initial.
- **Edition formatting** — only simple ordinal editions (`2nd edn.`) are corrected; non-standard forms (e.g. `revised edition`, `3e`) are flagged but not fixed.

---

## Planned Enhancements

### High priority

- **Wire `checker.py` into the CLI** — replace the `--verify` flag's use of the old `verifier.py` with the newer `ReferenceChecker`, which provides DOI-first lookup, year mismatch detection, and a well-formed CTR output built from Crossref metadata.
- **Fix apostrophe-in-title parsing** — switch to a smarter quote-pair detector (e.g. match the *last* closing quote before a comma + capital letter) rather than a simple `[^']+` character class.
- **Expand test coverage** — the current suite has 9 tests covering only basic cases. Add tests for: multi-author, et al., book chapters, online-first articles, organisation authors, DOI-only references, and the article-number pagination format.

### Medium priority

- **Batch progress and error reporting** — when processing a file, surface a summary (N valid, N corrected, N not found) rather than dumping the full report for every reference.
- **Retry / back-off for Crossref** — add exponential back-off on 429/503 responses so batch runs do not silently drop verifications.
- **`--correct-only` output preserves italics** — currently strips `*...*` markdown from the corrected string; should preserve it or offer a plain-text option.

### Low priority / Nice to have

- **Support more reference types** — conference papers, reports, theses, legislation, and newspaper articles are not currently parsed or validated.
- **Configurable CTR edition** — the tool targets Cite Them Right 12th edition; allow users to target an earlier edition via a flag.
- **Output to Word / formatted text** — an `--output-docx` option that writes corrected references with proper italic formatting.
- **Pre-commit / CI integration example** — a GitHub Actions workflow snippet for running the checker against a references file on push.
