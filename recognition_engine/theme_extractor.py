"""Dynamic theme extraction from recognition text using Claude."""

import json
import re
from typing import List, Dict, Optional, Any
from anthropic import Anthropic

from .models import ThemeExtraction


class ThemeExtractor:
    """Extracts themes/skills/behaviors from recognition text dynamically."""

    def __init__(self):
        self.client = Anthropic()
        self.theme_cache: Dict[str, List[ThemeExtraction]] = {}

    def extract_themes(self, text: str, company_id: str) -> List[ThemeExtraction]:
        """Extract themes from recognition text via Claude API.

        Args:
            text: Recognition message text
            company_id: Company ID for caching

        Returns:
            List of extracted ThemeExtraction objects
        """
        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=500,
                messages=[
                    {
                        "role": "user",
                        "content": f"""Extract 3-5 key themes, skills, or behaviors from this recognition message.
For each, provide:
1. theme name (2-4 words)
2. confidence 0-1
3. evidence (short quote or summary)

Format output as JSON array: [{{"theme": "...", "confidence": 0.95, "evidence": "..."}}]

Recognition message:
{text}""",
                    }
                ],
            )

            content = response.content[0].text.strip()
            # Extract JSON from response
            json_match = re.search(r"\[.*\]", content, re.DOTALL)
            if json_match:
                themes_data = json.loads(json_match.group())
                themes = []
                for item in themes_data:
                    theme = ThemeExtraction(
                        theme=item.get("theme", ""),
                        confidence=float(item.get("confidence", 0.5)),
                        evidence=item.get("evidence", ""),
                        category=self._categorize_theme(item.get("theme", "")),
                        mention_count=1,
                    )
                    themes.append(theme)
                return themes
            return []
        except Exception as e:
            print(f"Warning: Theme extraction failed: {e}")
            return []

    def normalize_themes(
        self, themes: List[ThemeExtraction], company_id: str
    ) -> List[ThemeExtraction]:
        """Normalize and deduplicate themes.

        Merges similar themes and updates company lexicon.

        Args:
            themes: List of extracted themes
            company_id: Company ID for caching

        Returns:
            Deduplicated and normalized themes
        """
        if not themes:
            return []

        # Simple deduplication by grouping similar theme names
        normalized = {}
        for theme in themes:
            key = theme.theme.lower().strip()
            if key in normalized:
                # Merge: keep highest confidence, increment mention count
                existing = normalized[key]
                if theme.confidence > existing.confidence:
                    normalized[key] = theme
                normalized[key].mention_count += 1
            else:
                normalized[key] = theme

        # Build/update company theme lexicon
        cache_key = f"{company_id}_themes"
        if cache_key in self.theme_cache:
            self.theme_cache[cache_key].extend(list(normalized.values()))
        else:
            self.theme_cache[cache_key] = list(normalized.values())

        return list(normalized.values())

    def _categorize_theme(self, theme: str) -> str:
        """Heuristically categorize a theme.

        Args:
            theme: Theme name

        Returns:
            Category: "technical", "soft_skills", "leadership", "innovation", "other"
        """
        theme_lower = theme.lower()

        technical_keywords = {
            "api", "coding", "development", "technical", "engineering", "architecture",
            "database", "performance", "debugging", "system", "infrastructure",
            "code", "programming", "algorithm", "design", "latency",
        }
        leadership_keywords = {
            "leadership", "mentor", "guide", "initiative", "decision", "strategic",
            "vision", "planning", "team lead", "executive", "management", "leading",
        }
        soft_skills_keywords = {
            "communication", "collaboration", "teamwork", "support", "help", "listening",
            "empathy", "patience", "problem-solving", "adaptability", "flexibility",
        }
        innovation_keywords = {
            "innovation", "creative", "new", "novel", "improvement", "process",
            "efficiency", "automation", "optimization", "idea", "solution",
        }

        if any(kw in theme_lower for kw in technical_keywords):
            return "technical"
        elif any(kw in theme_lower for kw in leadership_keywords):
            return "leadership"
        elif any(kw in theme_lower for kw in soft_skills_keywords):
            return "soft_skills"
        elif any(kw in theme_lower for kw in innovation_keywords):
            return "innovation"
        else:
            return "other"

    def get_company_theme_lexicon(self, company_id: str) -> List[ThemeExtraction]:
        """Retrieve cached theme lexicon for a company.

        Args:
            company_id: Company ID

        Returns:
            List of themes seen so far for this company
        """
        cache_key = f"{company_id}_themes"
        return self.theme_cache.get(cache_key, [])
