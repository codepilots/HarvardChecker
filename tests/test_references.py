import unittest
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import Reference, Author, ReferenceType
from parser import ReferenceParser
from validator import ReferenceValidator
from corrector import ReferenceCorrector


class TestReferenceParser(unittest.TestCase):
    
    def setUp(self):
        self.parser = ReferenceParser()
    
    def test_parse_book_basic(self):
        ref = self.parser.parse("Smith, J. (2023) A Book Title. London: Publisher.")
        self.assertEqual(ref.ref_type, ReferenceType.BOOK)
        self.assertEqual(len(ref.authors), 1)
        self.assertEqual(ref.authors[0].surname, "Smith")
        self.assertEqual(ref.year, "2023")
        self.assertEqual(ref.title, "A Book Title")
    
    def test_parse_journal_article(self):
        ref = self.parser.parse("Smith, J. (2023) 'Title of Article', *Journal Name*, 45(2), pp. 123-145.")
        self.assertEqual(ref.ref_type, ReferenceType.JOURNAL_ARTICLE)
        self.assertEqual(ref.publication, "Journal Name")
        self.assertEqual(ref.volume, "45")
        self.assertEqual(ref.issue, "2")
    
    def test_parse_two_authors(self):
        ref = self.parser.parse("Smith, J. and Jones, K. (2023) Title. London: Publisher.")
        self.assertEqual(len(ref.authors), 2)
        self.assertEqual(ref.authors[0].surname, "Smith")
        self.assertEqual(ref.authors[1].surname, "Jones")
    
    def test_parse_et_al(self):
        ref = self.parser.parse("Smith, J. et al. (2023) Title. London: Publisher.")
        self.assertGreaterEqual(len(ref.authors), 1)


class TestValidator(unittest.TestCase):
    
    def setUp(self):
        self.parser = ReferenceParser()
        self.validator = ReferenceValidator()
    
    def test_valid_book(self):
        ref = self.parser.parse("Smith, J. (2023) *A Book Title*. London: Publisher.")
        is_valid, errors, warnings = self.validator.validate(ref)
        self.assertTrue(is_valid)
    
    def test_missing_year_parentheses(self):
        ref = self.parser.parse("Smith, J. 2023 A Book Title. London: Publisher.")
        is_valid, errors, warnings = self.validator.validate(ref)
        self.assertFalse(is_valid)
        self.assertIn("Year should be in parentheses", errors)
    
    def test_uncapitalized_surname(self):
        ref = self.parser.parse("smith, J. (2023) A Book Title. London: Publisher.")
        is_valid, errors, warnings = self.validator.validate(ref)
        self.assertIn(f"Author 1 surname not capitalized: 'smith'", warnings)


class TestCorrector(unittest.TestCase):
    
    def setUp(self):
        self.parser = ReferenceParser()
        self.corrector = ReferenceCorrector()
    
    def test_capitalize_surname(self):
        ref = self.parser.parse("smith, J. (2023) A Book Title. London: Publisher.")
        corrected = self.corrector.correct(ref)
        self.assertEqual(corrected.authors[0].surname, "Smith")
    
    def test_format_edition(self):
        ref = self.parser.parse("Smith, J. (2023) Title. 2 edn. London: Publisher.")
        ref.edition = "2"
        corrected = self.corrector.correct(ref)
        self.assertEqual(corrected.edition, "2nd edn.")


if __name__ == "__main__":
    unittest.main()
