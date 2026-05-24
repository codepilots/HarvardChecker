"""
Harvard Reference Checker - Main Entry Point
CLI interface for validating and correcting Harvard style references.
"""

import argparse
import sys
import json
from pathlib import Path
from typing import List, Optional

from harvard_checker.models import Reference, ReferenceType
from harvard_checker.parser import ReferenceParser
from harvard_checker.validator import ReferenceValidator
from harvard_checker.corrector import ReferenceCorrector
from harvard_checker.verifier import ReferenceVerifier


def process_reference(raw_text: str, verify: bool = False) -> dict:
    """Process a single reference through parse, validate, correct."""
    
    # Parse
    parser = ReferenceParser()
    ref = parser.parse(raw_text)
    
    # Validate
    validator = ReferenceValidator()
    is_valid, errors, warnings = validator.validate(ref)
    
    result = {
        "original": raw_text,
        "parsed_type": ref.ref_type.value,
        "is_valid": is_valid,
        "errors": errors,
        "warnings": warnings,
        "authors": [str(a) for a in ref.authors],
        "year": ref.year,
        "title": ref.title,
    }
    
    # Auto-correct
    corrector = ReferenceCorrector()
    corrected = corrector.correct(ref)
    
    if corrected.raw_text != raw_text:
        result["corrected"] = corrected.raw_text
        result["fixes_applied"] = corrector.get_fixes_applied()
    
    # Verify existence
    if verify:
        verifier = ReferenceVerifier()
        found, verify_msg, metadata = verifier.verify(ref)
        result["verification"] = {
            "found": found,
            "message": verify_msg,
            "metadata": metadata is not None
        }
    
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Validate and correct Harvard (Cite Them Right) style references",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "Smith, J. (2023) A Book Title. London: Publisher."
  %(prog)s -f references.txt --verify
  %(prog)s -i                    # Interactive mode
        """
    )
    
    parser.add_argument(
        "reference",
        nargs="?",
        help="Reference string to validate"
    )
    
    parser.add_argument(
        "-f", "--file",
        type=Path,
        help="File containing references (one per line)"
    )
    
    parser.add_argument(
        "-o", "--output",
        type=Path,
        help="Output file for results"
    )
    
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify reference existence via external APIs"
    )
    
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON"
    )
    
    parser.add_argument(
        "-i", "--interactive",
        action="store_true",
        help="Interactive mode"
    )
    
    parser.add_argument(
        "--correct-only",
        action="store_true",
        help="Only show corrected reference, not full report"
    )
    
    args = parser.parse_args()
    
    # Collect references
    references: List[str] = []
    
    if args.interactive:
        print("Harvard Reference Checker - Interactive Mode")
        print("Enter references (one per line, Ctrl+D to finish):\n")
        try:
            while True:
                line = input("> ")
                if line.strip():
                    references.append(line)
        except EOFError:
            print()
    
    elif args.file:
        if not args.file.exists():
            print(f"Error: File not found: {args.file}", file=sys.stderr)
            sys.exit(1)
        
        with open(args.file, 'r', encoding='utf-8') as f:
            references = [line.strip() for line in f if line.strip()]
    
    elif args.reference:
        references = [args.reference]
    
    else:
        parser.print_help()
        sys.exit(1)
    
    # Process references
    results = []
    for ref_text in references:
        result = process_reference(ref_text, verify=args.verify)
        results.append(result)
    
    # Output
    if args.json:
        output = json.dumps(results, indent=2)
    else:
        output = format_results_text(results, args.correct_only)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output)
        print(f"Results written to {args.output}")
    else:
        print(output)
    
    # Exit with error code if any references failed validation
    if not args.correct_only:
        any_invalid = any(not r["is_valid"] for r in results)
        sys.exit(1 if any_invalid else 0)


def format_results_text(results: List[dict], correct_only: bool = False) -> str:
    """Format results as human-readable text."""
    
    if correct_only:
        return "\n".join(
            r.get("corrected", r["original"]) for r in results
        )
    
    lines = []
    
    for i, result in enumerate(results, 1):
        lines.append(f"Reference {i}")
        lines.append("=" * 60)
        lines.append(f"Original: {result['original'][:80]}...")
        lines.append(f"Type: {result['parsed_type']}")
        lines.append(f"Valid: {'✓' if result['is_valid'] else '✗'}")
        
        if result["errors"]:
            lines.append(f"\nErrors ({len(result['errors'])}):")
            for error in result["errors"]:
                lines.append(f"  - {error}")
        
        if result["warnings"]:
            lines.append(f"\nWarnings ({len(result['warnings'])}):")
            for warning in result["warnings"]:
                lines.append(f"  - {warning}")
        
        if "corrected" in result:
            lines.append(f"\nCorrected:")
            lines.append(f"  {result['corrected']}")
            
            if result.get("fixes_applied"):
                lines.append(f"\nFixes applied ({len(result['fixes_applied'])}):")
                for fix in result["fixes_applied"]:
                    lines.append(f"  - {fix}")
        
        if "verification" in result:
            v = result["verification"]
            lines.append(f"\nVerification: {'✓ Found' if v['found'] else '✗ Not found'}")
            lines.append(f"  {v['message']}")
        
        lines.append("")
    
    return "\n".join(lines)


if __name__ == "__main__":
    main()
