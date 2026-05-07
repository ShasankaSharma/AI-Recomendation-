from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
from statistics import stdev, mean
from .models import MomentumScore, EmployeeAnalysis, RecognitionRecord, ThemeExtraction


class MomentumScorer:
    """Calculate recognition momentum and visibility scores."""

    def __init__(self):
        self.scores: Dict[str, MomentumScore] = {}

    def calculate_momentum_scores(self, analyses: Dict[str, EmployeeAnalysis]) -> Dict[str, MomentumScore]:
        """Calculate comprehensive momentum scores for all employees."""
        scores = {}

        for emp_id, analysis in analyses.items():
            score = self._calculate_score(analysis)
            scores[emp_id] = score

        self.scores = scores
        return scores

    def _calculate_score(self, analysis: EmployeeAnalysis) -> MomentumScore:
        """Calculate momentum score for a single employee."""
        score = MomentumScore()

        # 1. Recency Score (0-1): Higher if recognized recently
        temporal = analysis.temporal_metrics
        if temporal.last_recognition_date:
            days_since = temporal.days_since_recognition
            if days_since == 0:
                score.recency_score = 1.0
            elif days_since < 30:
                score.recency_score = 0.9
            elif days_since < 90:
                score.recency_score = 0.7
            elif days_since < 180:
                score.recency_score = 0.4
            elif days_since < 365:
                score.recency_score = 0.2
            else:
                score.recency_score = 0.05
        else:
            score.recency_score = 0.0

        # 2. Frequency Score (0-1): Higher if recognized often
        freq = analysis.temporal_metrics.recognition_frequency_monthly
        if freq >= 2.0:
            score.frequency_score = 1.0
        elif freq >= 1.5:
            score.frequency_score = 0.8
        elif freq >= 1.0:
            score.frequency_score = 0.6
        elif freq >= 0.5:
            score.frequency_score = 0.3
        else:
            score.frequency_score = 0.1

        # 3. Diversity Score (0-1): Higher if recognized by many different people
        network = analysis.network_metrics
        unique_recognizers = network.unique_recognizers
        if unique_recognizers >= 10:
            score.diversity_score = 1.0
        elif unique_recognizers >= 7:
            score.diversity_score = 0.8
        elif unique_recognizers >= 5:
            score.diversity_score = 0.6
        elif unique_recognizers >= 3:
            score.diversity_score = 0.4
        elif unique_recognizers >= 1:
            score.diversity_score = 0.2
        else:
            score.diversity_score = 0.0

        # 4. Impact Score (0-1): Based on contribution type and keywords
        contrib = analysis.contribution_profile
        score.impact_score = contrib.impact_score

        # 5. Consistency Score (0-1): Higher if recognized consistently over time
        score.consistency_score = self._calculate_consistency_score(analysis.temporal_metrics)

        # Calculate overall momentum (weighted average)
        weights = {
            "recency": 0.25,
            "frequency": 0.20,
            "diversity": 0.20,
            "impact": 0.20,
            "consistency": 0.15,
        }

        score.overall_momentum = (
            score.recency_score * weights["recency"]
            + score.frequency_score * weights["frequency"]
            + score.diversity_score * weights["diversity"]
            + score.impact_score * weights["impact"]
            + score.consistency_score * weights["consistency"]
        )

        # Calculate hidden gem score: high impact but low visibility
        visibility_score = (score.frequency_score + score.recency_score) / 2
        impact_adjusted = score.impact_score if score.impact_score > 0.5 else 0
        score.hidden_gem_score = max(0, impact_adjusted - visibility_score)

        return score

    def _calculate_consistency_score(self, temporal_metrics) -> float:
        """Calculate consistency of recognition over time."""
        if not temporal_metrics.monthly_counts:
            return 0.0

        monthly_values = list(temporal_metrics.monthly_counts.values())
        if len(monthly_values) < 2:
            return 0.1 if monthly_values[0] > 0 else 0.0

        # Calculate coefficient of variation
        avg = sum(monthly_values) / len(monthly_values)
        if avg == 0:
            return 0.0

        variance = sum((x - avg) ** 2 for x in monthly_values) / len(monthly_values)
        std_dev = variance ** 0.5
        cv = std_dev / avg if avg > 0 else 0

        # Convert CV to consistency score (0-1, where 1 is perfectly consistent)
        consistency = max(0, 1 - cv)
        return min(1.0, consistency)

    def rank_by_momentum(self, top_n: int = None) -> List[Tuple[str, MomentumScore]]:
        """Rank employees by overall momentum score."""
        ranked = sorted(self.scores.items(), key=lambda x: x[1].overall_momentum, reverse=True)
        if top_n:
            return ranked[:top_n]
        return ranked

    def rank_by_hidden_gem_score(self, top_n: int = None) -> List[Tuple[str, MomentumScore]]:
        """Rank employees by hidden gem score (high impact, low visibility)."""
        # Filter for employees with some recognition (not zero)
        candidates = [(emp_id, score) for emp_id, score in self.scores.items() if score.impact_score > 0]
        ranked = sorted(candidates, key=lambda x: x[1].hidden_gem_score, reverse=True)
        if top_n:
            return ranked[:top_n]
        return ranked

    def get_emerging_contributors(self, trend_threshold: str = "increasing", top_n: int = None) -> List[Tuple[str, MomentumScore]]:
        """Get employees with positive momentum trends."""
        candidates = []
        for emp_id, score in self.scores.items():
            if score.recency_score > 0.5 and score.consistency_score > 0.3:
                candidates.append((emp_id, score))

        ranked = sorted(candidates, key=lambda x: x[1].recency_score, reverse=True)
        if top_n:
            return ranked[:top_n]
        return ranked

    def get_visibility_analysis(self) -> Dict[str, any]:
        """Analyze overall visibility distribution."""
        if not self.scores:
            return {}

        momentum_values = [s.overall_momentum for s in self.scores.values()]
        visibility_values = [s.recency_score for s in self.scores.values()]
        hidden_gem_values = [s.hidden_gem_score for s in self.scores.values()]

        return {
            "average_momentum": sum(momentum_values) / len(momentum_values) if momentum_values else 0,
            "max_momentum": max(momentum_values) if momentum_values else 0,
            "min_momentum": min(momentum_values) if momentum_values else 0,
            "average_visibility": sum(visibility_values) / len(visibility_values) if visibility_values else 0,
            "hidden_gems_count": sum(1 for v in hidden_gem_values if v > 0.3),
        }

    def calculate_person_confidence(
        self,
        recognitions: List[RecognitionRecord],
        recipient_id: str,
        org_baseline: float = 1.0,
        window_days: int = 90,
    ) -> float:
        """Calculate person-level confidence score.

        Based on: frequency, unique recognizers, recency, theme consistency, network reach.

        Args:
            recognitions: All recognition records
            recipient_id: Target employee ID
            org_baseline: Expected recognition count per person
            window_days: Time window to consider

        Returns:
            Confidence score [0, 1]
        """
        cutoff = datetime.now() - timedelta(days=window_days)
        relevant = [
            r for r in recognitions
            if r.receiver_id == recipient_id and r.timestamp >= cutoff
        ]

        if not relevant:
            return 0.0

        # 1. Recognition frequency (0.3 weight)
        count = len(relevant)
        freq_score = min(1.0, count / max(org_baseline, 1.0)) * 0.3

        # 2. Unique recognizers (0.2 weight)
        unique_recognizers = len(set(r.sender_id for r in relevant))
        diversity_score = min(1.0, unique_recognizers / 5.0) * 0.2

        # 3. Recency boost (0.15 weight)
        if relevant:
            days_since = (datetime.now() - relevant[-1].timestamp).days
            recency_score = (2 ** (-days_since / 30.0)) * 0.15
        else:
            recency_score = 0.0

        # 4. Theme consistency (0.2 weight)
        all_themes = []
        for r in relevant:
            all_themes.extend([t.theme for t in r.extracted_themes])

        if all_themes:
            unique_themes = len(set(all_themes))
            theme_consistency = min(1.0, unique_themes / len(all_themes)) * 0.2
        else:
            theme_consistency = 0.0

        # 5. Network reach (0.15 weight) - simple cross-team bonus
        teams = set(r.team_sender for r in relevant if r.team_sender)
        network_score = min(1.0, len(teams) / 3.0) * 0.15

        total = freq_score + diversity_score + recency_score + theme_consistency + network_score
        return min(1.0, total)

    def calculate_reason_confidence(
        self,
        recognitions: List[RecognitionRecord],
        recipient_id: str,
        theme: ThemeExtraction,
    ) -> float:
        """Calculate reason/theme-level confidence score.

        Based on: frequency of theme, language specificity, consistency, recency.

        Args:
            recognitions: All recognition records for recipient
            recipient_id: Target employee ID
            theme: Theme to evaluate

        Returns:
            Confidence score [0, 1]
        """
        relevant = [r for r in recognitions if r.receiver_id == recipient_id]

        if not relevant:
            return 0.0

        # 1. Theme frequency (0.3 weight)
        theme_mentions = sum(
            1 for r in relevant for t in r.extracted_themes
            if t.theme.lower() == theme.theme.lower()
        )
        freq_score = min(1.0, theme_mentions / len(relevant)) * 0.3

        # 2. Language specificity (0.3 weight)
        # Heuristic: longer, more detailed messages = higher specificity
        avg_msg_length = mean(len(r.redacted_message or r.message) for r in relevant)
        specificity_score = min(1.0, avg_msg_length / 200.0) * 0.3

        # 3. Consistency over time (0.2 weight)
        monthly_counts = {}
        for r in relevant:
            month_key = r.timestamp.strftime("%Y-%m")
            for t in r.extracted_themes:
                if t.theme.lower() == theme.theme.lower():
                    monthly_counts[month_key] = monthly_counts.get(month_key, 0) + 1

        if len(monthly_counts) > 1:
            try:
                values = list(monthly_counts.values())
                cv = stdev(values) / mean(values) if mean(values) > 0 else 0
                consistency_score = max(0.0, 1.0 - cv) * 0.2
            except:
                consistency_score = 0.1 * 0.2
        else:
            consistency_score = 0.1 * 0.2

        # 4. Recency of theme mention (0.2 weight)
        theme_recencies = [
            (datetime.now() - r.timestamp).days
            for r in relevant
            for t in r.extracted_themes
            if t.theme.lower() == theme.theme.lower()
        ]
        if theme_recencies:
            days_since = min(theme_recencies)
            recency_score = (2 ** (-days_since / 30.0)) * 0.2
        else:
            recency_score = 0.0

        total = freq_score + specificity_score + consistency_score + recency_score
        return min(1.0, total)

    def calculate_overall_confidence(
        self, person_confidence: float, reason_confidence: float
    ) -> float:
        """Calculate overall recommendation confidence.

        Args:
            person_confidence: Person-level confidence
            reason_confidence: Reason-level confidence

        Returns:
            Overall confidence [0, 1]
        """
        return (person_confidence * 0.6) + (reason_confidence * 0.4)

    def get_confidence_level(self, overall_confidence: float) -> str:
        """Map confidence score to categorical level.

        Args:
            overall_confidence: Overall confidence score [0, 1]

        Returns:
            "high", "medium", or "low"
        """
        if overall_confidence >= 0.75:
            return "high"
        elif overall_confidence >= 0.50:
            return "medium"
        else:
            return "low"
