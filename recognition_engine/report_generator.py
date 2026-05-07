import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List
from .models import AnalysisResult, RecommendationInsight, EmployeeAnalysis


class ReportGenerator:
    """Generate reports in various formats."""

    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_json_report(self, result: AnalysisResult) -> str:
        """Generate JSON report."""
        data = {
            "timestamp": result.timestamp.isoformat(),
            "summary": {
                "total_employees": result.total_employees,
                "total_recognitions": result.total_recognitions,
            },
            "top_recommendations": [self._recommendation_to_dict(r) for r in result.top_recommendations],
            "hidden_gems": [self._recommendation_to_dict(r) for r in result.hidden_gems],
            "emerging_contributors": [self._recommendation_to_dict(r) for r in result.emerging_contributors],
            "team_insights": result.team_insights,
            "recognition_trends": result.recognition_trends,
            "bias_report": result.bias_report,
        }

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = self.output_dir / f"recognition_report_{timestamp}.json"

        with open(file_path, "w") as f:
            json.dump(data, f, indent=2)

        return str(file_path)

    def generate_markdown_report(self, result: AnalysisResult) -> str:
        """Generate comprehensive markdown report."""
        lines = [
            "# Recognition Intelligence Report",
            f"*Generated: {result.timestamp.strftime('%Y-%m-%d %H:%M:%S')}*",
            "",
            "## Executive Summary",
            f"- **Total Employees Analyzed:** {result.total_employees}",
            f"- **Total Recognitions:** {result.total_recognitions}",
            f"- **Average Recognitions per Employee:** {result.total_recognitions / result.total_employees:.1f}" if result.total_employees > 0 else "",
            "",
        ]

        # Top Recommendations
        lines.extend([
            "## 🌟 Top Recognition Recommendations",
            "",
        ])

        for i, rec in enumerate(result.top_recommendations[:10], 1):
            lines.extend([
                f"### {i}. {rec.employee_name}",
                f"**Recommendation Type:** {rec.recognition_type.value}",
                f"**Suggested Tone:** {rec.suggested_tone}",
                f"**Reason:** {rec.reason}",
                f"**Momentum Score:** {rec.data_evidence.get('momentum_score', 0):.1%}",
                f"**Unique Recognizers:** {rec.data_evidence.get('unique_recognizers', 0)}",
                f"**Days Since Last Recognition:** {rec.data_evidence.get('days_since_last', 0)}",
                f"**Suggested Timing:** {rec.suggested_timing or 'ASAP'}",
                "",
            ])

        # Hidden Gems
        lines.extend([
            "## 💎 Hidden Gems (High Impact, Low Visibility)",
            "Employees making significant contributions but not receiving proportional recognition:",
            "",
        ])

        for i, rec in enumerate(result.hidden_gems[:5], 1):
            lines.extend([
                f"### {i}. {rec.employee_name}",
                f"**Impact Score:** {rec.data_evidence.get('impact_score', 0):.1%}",
                f"**Hidden Gem Score:** {rec.data_evidence.get('hidden_gem_score', 0):.1%}",
                f"**Current Recognition Frequency:** {rec.data_evidence.get('monthly_frequency', 0):.1f}/month",
                f"**Primary Contribution:** {rec.data_evidence.get('primary_contribution', 'Unknown')}",
                f"**Reason:** {rec.reason}",
                "",
            ])

        # Emerging Contributors
        lines.extend([
            "## 📈 Emerging Contributors (Positive Momentum)",
            "Employees showing increasing recognition trends:",
            "",
        ])

        for i, rec in enumerate(result.emerging_contributors[:5], 1):
            lines.extend([
                f"### {i}. {rec.employee_name}",
                f"**Recent Recognition:** {rec.data_evidence.get('recency_score', 0):.1%}",
                f"**Trend:** {rec.data_evidence.get('trend', 'unknown')}",
                f"**Reason:** {rec.reason}",
                "",
            ])

        # Team Insights
        if result.team_insights:
            lines.extend([
                "## 👥 Team Insights",
                "",
            ])
            for team, insights in result.team_insights.items():
                lines.extend([
                    f"### {team}",
                    f"- **Recognition Culture Strength:** {insights.get('recognition_strength', 'N/A')}",
                    f"- **Top Contributor:** {insights.get('top_contributor', 'N/A')}",
                    f"- **Silo Status:** {insights.get('silo_status', 'N/A')}",
                    "",
                ])

        # Recognition Trends
        if result.recognition_trends:
            lines.extend([
                "## 📊 Recognition Trends",
                "",
            ])
            for trend_key, trend_value in result.recognition_trends.items():
                lines.append(f"- **{trend_key}:** {trend_value}")
            lines.append("")

        # Bias Report
        if result.bias_report:
            lines.extend([
                "## ⚠️ Bias and Gap Analysis",
                "",
            ])
            for issue, count in result.bias_report.items():
                lines.append(f"- **{issue}:** {count}")
            lines.append("")

        # Footer
        lines.extend([
            "---",
            "*This report is based on analysis of historical recognition data and behavioral patterns.*",
            "*All insights are inferred from available data and should be considered alongside qualitative feedback.*",
        ])

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = self.output_dir / f"recognition_report_{timestamp}.md"

        with open(file_path, "w") as f:
            f.write("\n".join(lines))

        return str(file_path)

    def generate_csv_recommendations(self, recommendations: List[RecommendationInsight]) -> str:
        """Generate CSV of recommendations."""
        lines = ["Employee Name,Rank,Momentum Score,Hidden Gem Score,Recognition Type,Suggested Tone,Reason,Suggested Timing"]

        for rec in recommendations:
            evidence = rec.data_evidence
            escaped_reason = rec.reason.replace('"', '""')
            line = f'{rec.employee_name},{rec.rank},"{evidence.get("momentum_score", 0):.3f}","{evidence.get("hidden_gem_score", 0):.3f}",{rec.recognition_type.value},{rec.suggested_tone},"{escaped_reason}","{rec.suggested_timing}"'
            lines.append(line)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = self.output_dir / f"recommendations_{timestamp}.csv"

        with open(file_path, "w") as f:
            f.write("\n".join(lines))

        return str(file_path)

    def generate_console_report(self, result: AnalysisResult) -> str:
        """Generate a text-based console report."""
        output = []

        output.append("=" * 80)
        output.append("RECOGNITION INTELLIGENCE REPORT")
        output.append(f"Generated: {result.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        output.append("=" * 80)
        output.append("")

        output.append("EXECUTIVE SUMMARY")
        output.append(f"  Total Employees: {result.total_employees}")
        output.append(f"  Total Recognitions: {result.total_recognitions}")
        output.append(f"  Avg Recognitions/Employee: {result.total_recognitions / result.total_employees:.1f}" if result.total_employees > 0 else "")
        output.append("")

        output.append("TOP 5 RECOMMENDATIONS")
        output.append("-" * 80)
        for i, rec in enumerate(result.top_recommendations[:5], 1):
            output.append(f"{i}. {rec.employee_name}")
            output.append(f"   Momentum: {rec.data_evidence.get('momentum_score', 0):.1%} | Type: {rec.recognition_type.value}")
            output.append(f"   Reason: {rec.reason}")
            output.append("")

        output.append("TOP 5 HIDDEN GEMS")
        output.append("-" * 80)
        for i, rec in enumerate(result.hidden_gems[:5], 1):
            output.append(f"{i}. {rec.employee_name}")
            output.append(f"   Hidden Gem Score: {rec.data_evidence.get('hidden_gem_score', 0):.1%}")
            output.append(f"   Impact: {rec.data_evidence.get('impact_score', 0):.1%}")
            output.append("")

        return "\n".join(output)

    def _recommendation_to_dict(self, rec: RecommendationInsight) -> Dict:
        """Convert recommendation to dictionary."""
        return {
            "employee_id": rec.employee_id,
            "employee_name": rec.employee_name,
            "rank": rec.rank,
            "reason": rec.reason,
            "recognition_type": rec.recognition_type.value,
            "suggested_tone": rec.suggested_tone,
            "suggested_message": rec.suggested_message,
            "suggested_timing": rec.suggested_timing,
            "data_evidence": rec.data_evidence,
        }
