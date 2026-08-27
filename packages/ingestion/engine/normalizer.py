"""Text and Metadata Normalization Rules for Scientific Papers (Phase 1).

Implements normalization specifications from Section 7 of
docs/PHASE_1_RESEARCH_DATA_COLLECTION_ARCHITECTURE.md.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from typing import List, Optional, Tuple

from packages.ingestion.models.source_record import AuthorRecord, DatePrecision


class Normalizer:
    """Provides consistent, deterministic normalization for academic bibliographic metadata."""

    @staticmethod
    def normalize_unicode_nfkc(text: str) -> str:
        """Converts text to Unicode NFKC standard form."""
        if not text:
            return ""
        return unicodedata.normalize("NFKC", text).strip()

    @classmethod
    def normalize_title_for_matching(cls, title: str) -> str:
        """Produces a deterministic, punctuation-stripped lowercase string for title matching."""
        if not title:
            return ""
        text = cls.normalize_unicode_nfkc(title).lower()
        # Remove markdown/LaTeX math formatting or XML tags
        text = re.sub(r"<[^>]+>", "", text)
        text = re.sub(r"\$[^$]+\$", "", text)
        # Keep alphanumeric and basic spaces
        text = re.sub(r"[^\w\s]", " ", text)
        # Collapse multiple whitespaces
        text = re.sub(r"\s+", " ", text).strip()
        return text

    @classmethod
    def normalize_doi(cls, doi: Optional[str]) -> Optional[str]:
        """Converts raw DOI strings to canonical lowercase format without resolver prefixes."""
        if not doi:
            return None
        d = cls.normalize_unicode_nfkc(doi).strip().lower()
        # Strip common URL and schema prefixes
        d = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", d)
        d = re.sub(r"^doi:\s*", "", d)
        # Strip trailing slash or punctuation
        d = d.strip("/ .;")
        # Check standard DOI structure (10.xxxx/...)
        if re.match(r"^10\.\d{4,9}/[-._;()/:a-z0-9]+$", d):
            return d
        return d if "10." in d else None

    @classmethod
    def normalize_arxiv_id(cls, arxiv_raw: Optional[str]) -> Tuple[Optional[str], Optional[str], Optional[int]]:
        """Parses arXiv identifier into (full_id, base_id, version).
        
        Example:
            'arXiv:2301.00001v2' -> ('2301.00001v2', '2301.00001', 2)
            'cs/0102003' -> ('cs/0102003', 'cs/0102003', None)
        """
        if not arxiv_raw:
            return None, None, None
        
        raw = cls.normalize_unicode_nfkc(arxiv_raw).strip()
        # Strip prefixes
        raw = re.sub(r"^https?://arxiv\.org/(?:abs|pdf)/", "", raw)
        raw = re.sub(r"^arxiv:\s*", "", raw, flags=re.IGNORECASE)
        raw = re.sub(r"\.pdf$", "", raw, flags=re.IGNORECASE)

        # Match modern format: YYMM.NNNNN(vN)?
        modern_match = re.match(r"^(\d{4}\.\d{4,5})(?:v(\d+))?$", raw)
        if modern_match:
            base_id = modern_match.group(1)
            version_str = modern_match.group(2)
            version = int(version_str) if version_str else None
            full_id = f"{base_id}v{version}" if version else base_id
            return full_id, base_id, version

        # Match legacy format: arch-ive/YYMMNNN(vN)?
        legacy_match = re.match(r"^([a-z\-]+(?:\.[a-z]{2})?/\d{7})(?:v(\d+))?$", raw, re.IGNORECASE)
        if legacy_match:
            base_id = legacy_match.group(1).lower()
            version_str = legacy_match.group(2)
            version = int(version_str) if version_str else None
            full_id = f"{base_id}v{version}" if version else base_id
            return full_id, base_id, version

        return raw, raw, None

    @classmethod
    def parse_date_with_precision(cls, date_input: Any) -> Tuple[Optional[date], DatePrecision]:
        """Parses arbitrary date representation into ISO date and DatePrecision level."""
        if not date_input:
            return None, DatePrecision.UNKNOWN

        if isinstance(date_input, date) and not isinstance(date_input, datetime):
            return date_input, DatePrecision.DAY
        if isinstance(date_input, datetime):
            return date_input.date(), DatePrecision.DAY

        date_str = str(date_input).strip()
        
        # Match YYYY-MM-DD
        day_match = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", date_str)
        if day_match:
            try:
                y, m, d = int(day_match.group(1)), int(day_match.group(2)), int(day_match.group(3))
                return date(y, m, d), DatePrecision.DAY
            except ValueError:
                pass

        # Match YYYY-MM
        month_match = re.match(r"^(\d{4})-(\d{1,2})$", date_str)
        if month_match:
            try:
                y, m = int(month_match.group(1)), int(month_match.group(2))
                return date(y, m, 1), DatePrecision.MONTH
            except ValueError:
                pass

        # Match YYYY
        year_match = re.match(r"^(\d{4})$", date_str)
        if year_match:
            try:
                y = int(year_match.group(1))
                return date(y, 1, 1), DatePrecision.YEAR
            except ValueError:
                pass

        return None, DatePrecision.UNKNOWN

    @classmethod
    def parse_author_name(cls, raw_author: Union[str, dict]) -> AuthorRecord:
        """Constructs an AuthorRecord extracting family name and initials."""
        if isinstance(raw_author, dict):
            name = raw_author.get("name") or raw_author.get("raw_name") or ""
            orcid = raw_author.get("orcid")
            source_ids = raw_author.get("source_author_ids") or {}
        else:
            name = str(raw_author)
            orcid = None
            source_ids = {}

        name_clean = cls.normalize_unicode_nfkc(name)
        
        # Extract family name and initials
        parts = [p.strip() for p in re.split(r"[\s,]+", name_clean) if p.strip()]
        if not parts:
            return AuthorRecord(name=name_clean, orcid=orcid, source_author_ids=source_ids)

        if "," in name_clean:
            # "Family, Given Middle" format
            family_name = parts[0]
            given_parts = parts[1:]
        else:
            # "Given Middle Family" format
            family_name = parts[-1]
            given_parts = parts[:-1]

        initials = "".join(p[0].upper() for p in given_parts if p)
        return AuthorRecord(
            name=name_clean,
            family_name=family_name.lower(),
            initials=initials,
            orcid=orcid,
            source_author_ids=source_ids,
        )

    @classmethod
    def parse_authors_list(cls, authors_raw: List[Any]) -> List[AuthorRecord]:
        """Parses a list of author entries."""
        if not authors_raw:
            return []
        return [cls.parse_author_name(a) for a in authors_raw if a]
