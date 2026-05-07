import os
from typing import Optional
from anthropic import Anthropic
from .models import RecommendationInsight, EmployeeAnalysis


class AIAnalyst:
    """Use Claude AI to generate intelligent recognition insights and messages."""

    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")
        self.client = Anthropic()

    def generate_recognition_message(
        self,
        recommendation: RecommendationInsight,
        analysis: EmployeeAnalysis,
        detailed: bool = False,
    ) -> str:
        """Generate a personalized recognition message using Claude."""
        prompt = self._build_message_prompt(recommendation, analysis, detailed)

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text

    def analyze_recognition_patterns(self, analyses_summary: str) -> str:
        """Analyze high-level patterns in recognition data."""
        prompt = f"""You are an HR analytics expert. Analyze this summary of recognition patterns and provide 3-4 key insights:

{analyses_summary}

Focus on:
1. Major themes or patterns you observe
2. Potential organizational issues or opportunities
3. Recommended actions for leadership
4. Emerging talent or future leaders

Be concise but insightful."""

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=800,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text

    def generate_team_insights(self, team_data: str) -> str:
        """Generate insights for a specific team."""
        prompt = f"""As an organizational development expert, analyze this team recognition data and provide insights:

{team_data}

Provide:
1. Team collaboration and culture assessment
2. Areas of strength in the team
3. Development opportunities
4. Recognition gaps or biases

Keep it actionable and concise."""

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=600,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text

    def validate_recommendation(self, recommendation: RecommendationInsight) -> str:
        """Get AI validation/explanation of why someone should be recognized."""
        prompt = f"""Review this recognition recommendation and explain why it's a good recognition opportunity:

Employee: {recommendation.employee_name}
Rank: #{recommendation.rank}
Recommended Type: {recommendation.recognition_type.value}
Reason: {recommendation.reason}
Data Evidence: {recommendation.data_evidence}

Provide a brief (2-3 sentences) executive summary of why this person should be recognized now."""

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text

    def _build_message_prompt(
        self,
        recommendation: RecommendationInsight,
        analysis: EmployeeAnalysis,
        detailed: bool = False,
    ) -> str:
        """Build prompt for message generation."""
        tone_desc = {
            "formal": "professional and structured",
            "warm": "appreciative and personal",
            "celebratory": "enthusiastic and uplifting",
            "acknowledging": "recognizing specific effort and growth",
        }

        tone_str = tone_desc.get(recommendation.suggested_tone, "professional")
        length_guidance = "detailed (200-300 words)" if detailed else "concise (100-150 words)"

        prompt = f"""You are writing a recognition message for an employee. Create a {tone_str} message that is {length_guidance}.

Employee Details:
- Name: {recommendation.employee_name}
- Primary Strength: {analysis.contribution_profile.primary_type.value if analysis.contribution_profile.primary_type else 'Collaboration'}
- Key Themes: {', '.join(analysis.contribution_profile.message_themes[:3]) if analysis.contribution_profile.message_themes else 'Strong contributions'}
- Recognition Frequency: {analysis.temporal_metrics.recognition_frequency_monthly:.1f} per month
- Last Recognized: {analysis.temporal_metrics.days_since_recognition} days ago
- Network Impact: Recognized by {analysis.network_metrics.unique_recognizers} colleagues

Recognition Reason: {recommendation.reason}

Requirements:
1. Address the employee directly
2. Be specific about their contributions (not generic)
3. Highlight impact on the team or organization
4. Match the tone: {recommendation.suggested_tone}
5. End with a positive forward look

Generate the recognition message:"""

        return prompt
