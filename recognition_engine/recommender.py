from typing import Dict, List, Tuple, Optional
from datetime import datetime
from anthropic import Anthropic
from .models import (
    RecognitionType, EmployeeAnalysis, RecommendationInsight, MomentumScore, Employee,
    RecognitionRecord, RecommendationOutput, ThemeExtraction
)
from .scorer import MomentumScorer


class Recommender:
    """Generate recognition recommendations based on analyses."""

    RECOGNITION_TYPE_GUIDANCE = {
        RecognitionType.PEER_TO_PEER: "Great for recognizing strong teamwork, support, and collaboration",
        RecognitionType.MANAGER: "Appropriate for significant achievements and career development",
        RecognitionType.SPOT_AWARD: "Best for exceptional, unexpected contributions",
        RecognitionType.TEAM_RECOGNITION: "Perfect for cross-team efforts and shared wins",
    }

    TONE_OPTIONS = {
        "formal": "Professional and structured",
        "warm": "Appreciative and personal",
        "celebratory": "Enthusiastic and uplifting",
        "acknowledging": "Recognizing specific effort",
    }

    def __init__(self):
        self.recommendations: List[RecommendationInsight] = []
        self.client = Anthropic()

    def generate_recommendations(self, analyses: Dict[str, EmployeeAnalysis], employees: Dict[str, Employee]) -> List[RecommendationInsight]:
        """Generate top recognition recommendations."""
        recommendations = []

        for emp_id, analysis in analyses.items():
            employee = employees.get(emp_id)
            if not employee:
                continue

            # Skip employees with no recognitions
            if analysis.momentum_score.overall_momentum == 0:
                continue

            reason = self._generate_reason(analysis)
            rec_type = self._select_recognition_type(analysis)
            tone = self._select_tone(analysis)

            insight = RecommendationInsight(
                employee_id=emp_id,
                employee_name=employee.name,
                rank=0,  # Will be set later
                reason=reason,
                recognition_type=rec_type,
                suggested_tone=tone,
                data_evidence=self._gather_evidence(analysis),
                suggested_timing=self._suggest_timing(analysis),
            )
            recommendations.append(insight)

        # Sort by momentum score
        recommendations.sort(key=lambda x: x.data_evidence.get("momentum_score", 0), reverse=True)

        # Assign ranks
        for i, rec in enumerate(recommendations, 1):
            rec.rank = i

        self.recommendations = recommendations
        return recommendations

    def get_top_recommendations(self, top_n: int = 10) -> List[RecommendationInsight]:
        """Get top N recommendations."""
        return self.recommendations[:top_n]

    def get_hidden_gems(self, top_n: int = 10) -> List[RecommendationInsight]:
        """Get employees with high impact but low visibility."""
        hidden_gems = [r for r in self.recommendations if r.data_evidence.get("hidden_gem_score", 0) > 0.3]
        hidden_gems.sort(key=lambda x: x.data_evidence.get("hidden_gem_score", 0), reverse=True)
        return hidden_gems[:top_n]

    def get_emerging_contributors(self, top_n: int = 10) -> List[RecommendationInsight]:
        """Get employees gaining momentum recently."""
        emerging = [r for r in self.recommendations if r.data_evidence.get("trend") == "increasing"]
        emerging.sort(key=lambda x: x.data_evidence.get("recency_score", 0), reverse=True)
        return emerging[:top_n]

    def get_cross_team_opportunities(self) -> List[Tuple[str, str, str]]:
        """Identify cross-team recognition opportunities."""
        opportunities = []

        for rec in self.recommendations:
            data = rec.data_evidence
            if data.get("cross_team_recognitions", 0) > 0:
                teams_recognized = data.get("teams_recognized", [])
                for team in teams_recognized:
                    opportunities.append((rec.employee_name, team, "Cross-team collaboration"))

        return opportunities

    def _generate_reason(self, analysis: EmployeeAnalysis) -> str:
        """Generate a reason for the recommendation."""
        parts = []

        # Base reason on contribution type
        contrib = analysis.contribution_profile
        if contrib.primary_type:
            parts.append(f"Demonstrated excellence in {contrib.primary_type.value.replace('_', ' ')}")

        # Add recency if relevant
        if analysis.temporal_metrics.recognition_trend == "increasing":
            parts.append("showing positive momentum")
        elif analysis.momentum_score.recency_score > 0.7:
            parts.append("recently recognized for strong work")

        # Add network reach
        if analysis.network_metrics.unique_recognizers > 5:
            parts.append("recognized by diverse team members")

        # Add impact note if high
        if analysis.momentum_score.impact_score > 0.7:
            parts.append("with significant impact")

        return "; ".join(parts) if parts else "Strong consistent contributor"

    def _select_recognition_type(self, analysis: EmployeeAnalysis) -> RecognitionType:
        """Select appropriate recognition type."""
        network = analysis.network_metrics
        momentum = analysis.momentum_score

        # If recently recognized and high momentum, consider spot award
        if momentum.recency_score > 0.8 and momentum.overall_momentum > 0.7:
            return RecognitionType.SPOT_AWARD

        # If cross-team recognition, suggest team recognition
        if len(network.teams_recognized) > 1:
            return RecognitionType.TEAM_RECOGNITION

        # If recognized by many different people, use peer-to-peer
        if network.unique_recognizers > 5:
            return RecognitionType.PEER_TO_PEER

        # Default to manager recognition for consistent contributors
        return RecognitionType.MANAGER

    def _select_tone(self, analysis: EmployeeAnalysis) -> str:
        """Select appropriate tone for recognition message."""
        momentum = analysis.momentum_score
        contrib = analysis.contribution_profile

        if contrib.primary_type and "innovation" in contrib.primary_type.value:
            return "celebratory"
        elif momentum.impact_score > 0.8:
            return "warm"
        elif analysis.temporal_metrics.recognition_trend == "increasing":
            return "acknowledging"
        else:
            return "formal"

    def _gather_evidence(self, analysis: EmployeeAnalysis) -> Dict:
        """Gather data evidence for recommendation."""
        return {
            "momentum_score": analysis.momentum_score.overall_momentum,
            "hidden_gem_score": analysis.momentum_score.hidden_gem_score,
            "recency_score": analysis.momentum_score.recency_score,
            "frequency_score": analysis.momentum_score.frequency_score,
            "diversity_score": analysis.momentum_score.diversity_score,
            "impact_score": analysis.momentum_score.impact_score,
            "inbound_recognition": analysis.network_metrics.inbound_count,
            "unique_recognizers": analysis.network_metrics.unique_recognizers,
            "days_since_last": analysis.temporal_metrics.days_since_recognition,
            "monthly_frequency": analysis.temporal_metrics.recognition_frequency_monthly,
            "trend": analysis.temporal_metrics.recognition_trend,
            "primary_contribution": analysis.contribution_profile.primary_type.value if analysis.contribution_profile.primary_type else None,
            "cross_team_recognitions": len(analysis.network_metrics.teams_recognized),
            "teams_recognized": analysis.network_metrics.teams_recognized,
            "under_recognized": analysis.bias_indicators.is_under_recognized,
        }

    def _suggest_timing(self, analysis: EmployeeAnalysis) -> str:
        """Suggest timing for the recognition."""
        days_since = analysis.temporal_metrics.days_since_recognition

        if days_since < 7:
            return "Within the next week (recent work still fresh)"
        elif days_since < 30:
            return "Within the next 2 weeks"
        elif days_since < 90:
            return "Soon (to maintain momentum)"
        else:
            return "High priority (long overdue)"

    def get_recognition_rationale(self, recommendation: RecommendationInsight) -> str:
        """Generate detailed rationale for a recommendation."""
        evidence = recommendation.data_evidence

        rationale_parts = [
            f"Recognition momentum score: {evidence['momentum_score']:.1%}",
            f"Recognized by {evidence['unique_recognizers']} different colleagues",
            f"Average {evidence['monthly_frequency']:.1f} recognitions per month",
        ]

        if evidence["under_recognized"]:
            rationale_parts.append("Currently under-recognized relative to contribution level")

        if evidence["trend"] == "increasing":
            rationale_parts.append("Positive trend in recognition frequency")

        if evidence.get("primary_contribution"):
            rationale_parts.append(f"Primary contribution area: {evidence['primary_contribution']}")

        return "\n- ".join(rationale_parts)

    def generate_batch_recommendations(
        self,
        recognitions: List[RecognitionRecord],
        limit: int = 5,
    ) -> List[RecommendationOutput]:
        """Generate batch recommendations for daily job.

        Args:
            recognitions: All recognition records (already guardrail-checked and theme-extracted)
            limit: Max recommendations to return

        Returns:
            List of RecommendationOutput ranked by confidence (high confidence first)
        """
        # Group recognitions by recipient
        by_recipient: Dict[str, List[RecognitionRecord]] = {}
        for rec in recognitions:
            if rec.is_safe_to_use:  # Only use safe recognitions
                if rec.receiver_id not in by_recipient:
                    by_recipient[rec.receiver_id] = []
                by_recipient[rec.receiver_id].append(rec)

        # Score each recipient
        scorer = MomentumScorer()
        recommendations: List[RecommendationOutput] = []

        for recipient_id, recipient_recs in by_recipient.items():
            if len(recipient_recs) < 1:
                continue

            # Get recipient name from first recognition
            recipient_name = recipient_recs[0].receiver_name

            # Calculate confidences
            person_conf = scorer.calculate_person_confidence(
                recognitions, recipient_id, org_baseline=1.0, window_days=90
            )

            # Get primary theme
            all_themes: List[ThemeExtraction] = []
            for rec in recipient_recs:
                all_themes.extend(rec.extracted_themes)

            if not all_themes:
                continue

            # Use highest-confidence theme as primary reason
            primary_theme = max(all_themes, key=lambda t: t.confidence)
            reason_conf = scorer.calculate_reason_confidence(
                recognitions, recipient_id, primary_theme
            )

            overall_conf = scorer.calculate_overall_confidence(person_conf, reason_conf)
            confidence_level = scorer.get_confidence_level(overall_conf)

            # Filter by confidence level
            # HIGH: always include
            # MEDIUM: include if we don't have enough HIGH recommendations
            # LOW: skip for MVP
            if confidence_level == "low":
                continue

            # Generate reason
            theme_summary = f"{primary_theme.theme.title()} (evidence: {primary_theme.evidence})"
            top_themes = sorted(all_themes, key=lambda t: t.confidence, reverse=True)[:2]
            themes_str = ", ".join([t.theme for t in top_themes])

            reason = f"Consistently recognized for {themes_str}"

            # Generate draft message
            draft_message = self._generate_draft_message(
                recipient_name, top_themes, "Peer-to-peer"
            )

            # Generate explanation
            explanation = (
                f"{len(recipient_recs)} recognition(s) from {len(set(r.sender_id for r in recipient_recs))} colleagues. "
                f"Key theme: {primary_theme.theme.lower()}. "
                f"Confidence: person {person_conf:.1%}, reason {reason_conf:.1%}."
            )

            rec_output = RecommendationOutput(
                person_name=recipient_name,
                person_id=recipient_id,
                confidence_level=confidence_level,
                reason=reason,
                draft_message=draft_message,
                explanation=explanation,
                themes=top_themes,
                internal_scores={
                    "person_confidence": person_conf,
                    "reason_confidence": reason_conf,
                    "overall_confidence": overall_conf,
                },
                safe_to_show=True,
                timestamp=datetime.now(),
            )
            recommendations.append(rec_output)

        # Sort by confidence and return top N
        recommendations.sort(
            key=lambda r: r.internal_scores["overall_confidence"], reverse=True
        )
        return recommendations[:limit]

    def _generate_draft_message(
        self, recipient_name: str, themes: List[ThemeExtraction], recognition_type: str
    ) -> str:
        """Generate draft recognition message via Claude.

        Args:
            recipient_name: Name of person to recognize
            themes: Top themes for this person
            recognition_type: Type of recognition

        Returns:
            Draft recognition message
        """
        try:
            theme_text = "\n".join(
                [f"- {t.theme}: {t.evidence}" for t in themes[:3]]
            )

            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=200,
                messages=[
                    {
                        "role": "user",
                        "content": f"""Write a 1-2 sentence recognition message for {recipient_name}.
Use warm, appreciative tone. Reference the key themes below but keep it concise.

Themes:
{theme_text}

Message:""",
                    }
                ],
            )

            return response.content[0].text.strip()
        except Exception as e:
            print(f"Warning: Draft message generation failed: {e}")
            return f"Thank you {recipient_name} for your excellent contributions!"
