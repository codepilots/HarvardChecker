# Harvard Reference Checker

A Python tool to validate, correct, and verify Cite Them Right Harvard style academic references.

## Features

- ✅ Parse Harvard references (books, journal articles, websites, chapters)
- ✅ Validate format correctness against Cite Them Right style
- ✅ Auto-correct malformed references
- ✅ Verify reference existence via Crossref (for DOIs) and Google Books APIs
- ✅ CLI interface with JSON output support
- ✅ Interactive and batch processing modes

## Installation

```bash
cd harvard-reference-checker
pip install -r requirements.txt
```

## Usage

### Single Reference

```bash
python main.py "Smith, J. (2023) A Book Title. London: Publisher."
```

### File Processing

```bash
python main.py -f references.txt -o results.txt
```

### With Verification

```bash
python main.py "Smith, J. (2023) Title. Journal Name, 45(2), pp. 123-145." --verify
```

### Interactive Mode

```bash
python main.py -i
```

### JSON Output

```bash
python main.py -f refs.txt --json
```

## Reference Types Supported

- **Books**: `Author (Year) *Title*. Place: Publisher.`
- **Journal Articles**: `Author (Year) 'Title', *Journal*, Volume(Issue), pp. Pages.`
- **Websites**: `Author (Year) *Title*. Available at: URL (Accessed: Date).`
- **Book Chapters**: `Author (Year) 'Title'. In: *Book*, ed. by Editor. Place: Publisher, pp. Pages.`

## Example Output

```
Reference 1
============================================================
Original: Smith J 2023 A Book Title London Publisher
Type: book
Valid: ✗

Errors (2):
  - Year should be in parentheses
  - Reference should end with a full stop

Warnings (1):
  - Book reference should include place of publication

Corrected:
  Smith, J. (2023) *A Book Title*. London: Publisher.

Fixes applied (1):
  - Added parentheses around year
```

## API Verification

The tool uses:
- **Crossref API** for journal articles and DOI lookup
- **Google Books API** for book verification

Note: These are free APIs with rate limits. Excessive use may result in temporary blocks.

## File Structure

```
harvard-reference-checker/
├── main.py           # CLI entry point
├── models.py         # Data classes (Reference, Author, etc.)
├── parser.py         # Reference parsing logic
├── validator.py      # Harvard format validation
├── corrector.py      # Auto-correction logic
├── verifier.py       # External API verification
├── requirements.txt  # Dependencies
└── tests/           # Unit tests

```

## Limitations

- Verification depends on external APIs being available
- Some edge cases in author name parsing may not be handled
- Website references can't always be verified (no central registry)

## License

MIT

---

Developed with [Claude Code](https://claude.ai/code) by Anthropic.
