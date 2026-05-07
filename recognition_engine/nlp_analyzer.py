from typing import Dict, List, Tuple
from collections import Counter
import re

from .models import Employee, RecognitionRecord, ContributionType, ContributionProfile


class NLPAnalyzer:
    """Analyze recognition messages for themes and contribution types."""

    CONTRIBUTION_KEYWORDS = {
        ContributionType.LEADERSHIP: [
            "leadership", "leader", "lead", "initiative", "ownership", "owner", "strategic",
            "vision", "direction", "drove", "driving", "spearheaded", "champion",
            "took charge", "guided", "direction", "managed", "oversaw"
        ],
        ContributionType.TECHNICAL_EXCELLENCE: [
            "technical", "technical excellence", "expert", "expertise", "skill", "skilled",
            "developer", "engineering", "code", "architecture", "design", "problem-solving",
            "solution", "breakthrough", "innovative", "algorithm", "performance"
        ],
        ContributionType.TEAMWORK: [
            "teamwork", "collaboration", "collaborative", "cooperated", "team player",
            "together", "support", "helped", "assist", "contributed", "partner",
            "partnered", "coordination", "cross-team", "team effort"
        ],
        ContributionType.MENTORSHIP: [
            "mentorship", "mentor", "mentored", "taught", "training", "teach", "coaching",
            "coached", "guidance", "guide", "onboarding", "onboard", "developed",
            "helped develop", "learning", "knowledge sharing", "shared knowledge"
        ],
        ContributionType.INNOVATION: [
            "innovation", "innovative", "novel", "creative", "creativity", "new approach",
            "breakthrough", "pioneering", "first", "invented", "invention", "improvement",
            "improved", "optimization", "streamline", "efficiency"
        ],
        ContributionType.SUPPORT: [
            "support", "supportive", "helpful", "help", "availability", "always there",
            "responsive", "quick response", "reliable", "dependable", "came through",
            "backed us up", "stepped up", "flexible", "adaptable"
        ],
    }

    def __init__(self):
        self.profiles: Dict[str, ContributionProfile] = {}

    def analyze_employees(self, employees: Dict[str, Employee]) -> Dict[str, ContributionProfile]:
        """Analyze all employees for contribution profiles."""
        profiles = {}

        for emp_id, employee in employees.items():
            profile = self._analyze_employee_messages(employee)
            profiles[emp_id] = profile

        self.profiles = profiles
        return profiles

    def _analyze_employee_messages(self, employee: Employee) -> ContributionProfile:
        """Analyze recognition messages received by an employee."""
        profile = ContributionProfile()

        if not employee.recognitions_received:
            return profile

        # Aggregate all messages
        all_messages = " ".join([rec.message.lower() for rec in employee.recognitions_received])
        all_tags = []
        for rec in employee.recognitions_received:
            all_tags.extend(rec.tags)

        # Extract keywords and classify contributions
        contribution_scores = {ct: 0 for ct in ContributionType}

        for contribution_type, keywords in self.CONTRIBUTION_KEYWORDS.items():
            for keyword in keywords:
                # Simple word boundary matching
                pattern = r'\b' + re.escape(keyword) + r'\b'
                matches = len(re.findall(pattern, all_messages))
                contribution_scores[contribution_type] += matches

        # Also boost based on tags
        for tag in all_tags:
            for contribution_type in ContributionType:
                if tag.lower() in [kw.lower() for kw in self.CONTRIBUTION_KEYWORDS[contribution_type]]:
                    contribution_scores[contribution_type] += 2

        # Sort by score
        sorted_contributions = sorted(contribution_scores.items(), key=lambda x: x[1], reverse=True)

        if sorted_contributions[0][1] > 0:
            profile.primary_type = sorted_contributions[0][0]
            profile.secondary_types = [ct for ct, score in sorted_contributions[1:] if score > 0][:3]

        # Extract top keywords
        words = self._extract_keywords(all_messages)
        profile.keywords = {word: count for word, count in words.most_common(10)}

        # Identify message themes
        profile.message_themes = self._identify_themes(all_messages, all_tags)

        # Calculate impact score based on presence of impact keywords
        impact_keywords = ["excellent", "outstanding", "exceptional", "great", "amazing",
                          "incredible", "brilliant", "above and beyond", "went beyond"]
        impact_count = sum(1 for kw in impact_keywords if kw in all_messages)
        profile.impact_score = min(1.0, impact_count / len(employee.recognitions_received))

        return profile

    def _extract_keywords(self, text: str) -> Counter:
        """Extract meaningful keywords from text."""
        # Remove common words
        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
            "of", "with", "is", "was", "are", "be", "been", "have", "has", "do",
            "does", "did", "will", "would", "could", "should", "may", "might",
            "can", "that", "this", "these", "those", "who", "which", "what",
            "when", "where", "why", "how", "all", "each", "every", "both",
            "from", "by", "as", "it", "its", "our", "your", "their", "my",
            "great", "good", "very", "really", "much", "many", "more", "most"
        }

        words = re.findall(r'\b[a-z]+\b', text.lower())
        filtered = [w for w in words if w not in stop_words and len(w) > 3]
        return Counter(filtered)

    def _identify_themes(self, text: str, tags: List[str]) -> List[str]:
        """Identify high-level themes from recognition text."""
        themes = []

        theme_keywords = {
            "Quality Focus": ["quality", "excellence", "standards", "rigorous", "attention to detail"],
            "Customer Focus": ["customer", "client", "user", "experience", "satisfaction"],
            "Efficiency": ["efficient", "optimization", "streamline", "process", "faster", "better"],
            "Reliability": ["reliable", "dependable", "consistent", "stable", "available"],
            "Growth": ["growth", "scaling", "expansion", "growing", "achieved", "milestone"],
            "Communication": ["communication", "communicate", "sharing", "clarity", "clear"],
        }

        text_lower = text.lower()
        for theme, keywords in theme_keywords.items():
            if any(kw in text_lower for kw in keywords):
                themes.append(theme)

        # Add tags as themes
        themes.extend([tag.replace("_", " ").title() for tag in tags if tag])

        return list(set(themes))  # Remove duplicates

    def get_contribution_summary(self, emp_id: str) -> str:
        """Generate a text summary of an employee's contributions."""
        profile = self.profiles.get(emp_id)
        if not profile:
            return "No contribution data available."

        summary_parts = []

        if profile.primary_type:
            summary_parts.append(f"Primary strength: {profile.primary_type.value.replace('_', ' ')}")

        if profile.secondary_types:
            secondary = ", ".join([ct.value.replace("_", " ") for ct in profile.secondary_types])
            summary_parts.append(f"Also recognized for: {secondary}")

        if profile.message_themes:
            themes = ", ".join(profile.message_themes[:3])
            summary_parts.append(f"Key themes: {themes}")

        if profile.keywords:
            top_keywords = ", ".join(list(profile.keywords.keys())[:5])
            summary_parts.append(f"Frequently mentioned: {top_keywords}")

        return "; ".join(summary_parts) if summary_parts else "Recognized for consistent contributions."

    def get_most_mentioned_keywords(self, emp_id: str, top_n: int = 5) -> List[Tuple[str, int]]:
        """Get most mentioned keywords in an employee's recognitions."""
        profile = self.profiles.get(emp_id)
        if not profile:
            return []
        return list(profile.keywords.items())[:top_n]
