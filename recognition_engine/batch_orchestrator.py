"""Daily batch orchestration for recommendation generation."""

import json
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from .models import RecognitionRecord, RecommendationOutput
from .guardrails import GuardrailChecker
from .theme_extractor import ThemeExtractor
from .recommender import Recommender
from .audit_log import AuditLogger


class DailyBatchOrchestrator:
    """Orchestrates the daily batch recommendation pipeline."""

    def __init__(self, output_dir: str = "output", log_dir: str = "logs"):
        """Initialize batch orchestrator.

        Args:
            output_dir: Directory for output files
            log_dir: Directory for audit logs
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        self.guardrail_checker = GuardrailChecker()
        self.theme_extractor = ThemeExtractor()
        self.recommender = Recommender()
        self.audit_logger = AuditLogger(log_dir=log_dir)

    def run_daily_batch(
        self,
        recognitions: List[RecognitionRecord],
        company_id: str,
        company_config: Optional[Dict[str, Any]] = None,
        output_formats: List[str] = None,
    ) -> Dict[str, Any]:
        """Run the complete daily batch pipeline.

        Args:
            recognitions: List of recognition records to process
            company_id: Company identifier
            company_config: Company-specific configuration (e.g., confidential keywords)
            output_formats: Output formats to generate (json, csv, markdown)

        Returns:
            Dictionary with results and paths to generated files
        """
        if output_formats is None:
            output_formats = ["json", "csv"]

        print("🚀 Starting daily batch recommendations...")
        start_time = datetime.now()

        # Phase 1: Run guardrails on all recognitions
        print("🔒 Running guardrail checks...")
        for rec in recognitions:
            safe_to_use, redacted_text, severity, events = self.guardrail_checker.run_all_checks(
                rec.message, rec.id, company_config
            )
            rec.is_safe_to_use = safe_to_use
            rec.redacted_message = redacted_text
            rec.safety_events = events

            # Log guardrail events
            for event in events:
                self.audit_logger.log_guardrail_decision(event)

        safe_count = sum(1 for r in recognitions if r.is_safe_to_use)
        print(f"✅ Guardrails complete: {safe_count}/{len(recognitions)} safe")

        # Phase 2: Extract themes from safe recognitions
        print("🎯 Extracting themes...")
        for rec in recognitions:
            if rec.is_safe_to_use and not rec.extracted_themes:
                themes = self.theme_extractor.extract_themes(
                    rec.redacted_message or rec.message, company_id
                )
                themes = self.theme_extractor.normalize_themes(themes, company_id)
                rec.extracted_themes = themes

                self.audit_logger.log_theme_extraction(rec.id, themes)

        print(f"✅ Theme extraction complete")

        # Phase 3: Generate recommendations
        print("📊 Generating recommendations...")
        recommendations = self.recommender.generate_batch_recommendations(
            recognitions, limit=5
        )

        for rec in recommendations:
            self.audit_logger.log_recommendation_generated(rec)

        print(f"✅ Generated {len(recommendations)} recommendations")

        # Phase 4: Generate outputs
        output_files = {}
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        if "json" in output_formats:
            json_path = self._generate_json_output(recommendations, company_id, timestamp)
            output_files["json"] = str(json_path)

        if "csv" in output_formats:
            csv_path = self._generate_csv_output(recommendations, company_id, timestamp)
            output_files["csv"] = str(csv_path)

        if "markdown" in output_formats:
            md_path = self._generate_markdown_output(recommendations, company_id, timestamp)
            output_files["markdown"] = str(md_path)

        elapsed = datetime.now() - start_time
        print(f"⏱️ Batch complete in {elapsed.total_seconds():.1f}s")
        print(f"📁 Audit log: {self.audit_logger._get_log_file()}")

        return {
            "success": True,
            "timestamp": start_time.isoformat(),
            "company_id": company_id,
            "total_recognitions_processed": len(recognitions),
            "safe_recognitions": safe_count,
            "blocked_recognitions": len(recognitions) - safe_count,
            "recommendations_generated": len(recommendations),
            "output_files": output_files,
            "audit_log_path": str(self.audit_logger._get_log_file()),
            "elapsed_seconds": elapsed.total_seconds(),
        }

    def _generate_json_output(
        self, recommendations: List[RecommendationOutput], company_id: str, timestamp: str
    ) -> Path:
        """Generate JSON output with full details."""
        output_file = self.output_dir / f"recommendations_{company_id}_{timestamp}.json"

        data = {
            "timestamp": datetime.now().isoformat(),
            "company_id": company_id,
            "recommendation_count": len(recommendations),
            "recommendations": [
                {
                    **rec.to_dict(),
                    "public_view": rec.to_public_dict(),
                }
                for rec in recommendations
            ],
        }

        with open(output_file, "w") as f:
            json.dump(data, f, indent=2)

        print(f"📄 JSON output: {output_file}")
        return output_file

    def _generate_csv_output(
        self, recommendations: List[RecommendationOutput], company_id: str, timestamp: str
    ) -> Path:
        """Generate simple CSV for easy consumption."""
        output_file = self.output_dir / f"recommendations_{company_id}_{timestamp}.csv"

        rows = []
        for rec in recommendations:
            rows.append(
                {
                    "person_name": rec.person_name,
                    "person_id": rec.person_id,
                    "confidence_level": rec.confidence_level,
                    "reason": rec.reason,
                    "top_theme": rec.themes[0].theme if rec.themes else "",
                    "draft_message": rec.draft_message,
                    "person_confidence": f"{rec.internal_scores.get('person_confidence', 0):.2f}",
                    "reason_confidence": f"{rec.internal_scores.get('reason_confidence', 0):.2f}",
                }
            )

        with open(output_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys() if rows else [])
            writer.writeheader()
            writer.writerows(rows)

        print(f"📊 CSV output: {output_file}")
        return output_file

    def _generate_markdown_output(
        self, recommendations: List[RecommendationOutput], company_id: str, timestamp: str
    ) -> Path:
        """Generate human-readable Markdown report."""
        output_file = self.output_dir / f"recommendations_{company_id}_{timestamp}.md"

        lines = [
            f"# Recognition Recommendations Report",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**Company:** {company_id}",
            f"**Total Recommendations:** {len(recommendations)}",
            "",
        ]

        for i, rec in enumerate(recommendations, 1):
            lines.extend(
                [
                    f"## {i}. {rec.person_name}",
                    f"**Confidence:** {rec.confidence_level.upper()}",
                    f"**Reason:** {rec.reason}",
                    "",
                    f"**Draft Message:**",
                    f"> {rec.draft_message}",
                    "",
                    f"**Explanation:** {rec.explanation}",
                    "",
                    f"**Internal Scores:**",
                    f"- Person Confidence: {rec.internal_scores.get('person_confidence', 0):.1%}",
                    f"- Reason Confidence: {rec.internal_scores.get('reason_confidence', 0):.1%}",
                    f"- Overall Confidence: {rec.internal_scores.get('overall_confidence', 0):.1%}",
                    "",
                    f"**Key Themes:**",
                ]
            )

            for theme in rec.themes[:3]:
                lines.append(f"- {theme.theme} (confidence: {theme.confidence:.1%})")

            lines.append("")

        with open(output_file, "w") as f:
            f.write("\n".join(lines))

        print(f"📝 Markdown output: {output_file}")
        return output_file
