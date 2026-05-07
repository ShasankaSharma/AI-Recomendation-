#!/usr/bin/env python3
import os
import sys
import click
from pathlib import Path
from dotenv import load_dotenv

from .orchestrator import RecognitionOrchestrator
from .ai_analyst import AIAnalyst
from .recommender import Recommender
from .report_generator import ReportGenerator
from .batch_orchestrator import DailyBatchOrchestrator
from .audit_log import AuditLogger
from .data_loader import DataLoader
import json

# Load environment variables
load_dotenv()


@click.group()
def cli():
    """Recognition Intelligence Engine - Analyze and recommend employee recognition opportunities."""
    pass


@cli.command()
@click.option(
    "--data",
    default="generate",
    help="Data source: 'generate' for sample data, or path to JSON/CSV file",
)
@click.option("--output", default="reports", help="Output directory for reports")
@click.option("--employees", default=50, help="Number of employees to generate (if using generate)")
@click.option("--recognitions", default=500, help="Number of recognition records to generate")
def analyze(data: str, output: str, employees: int, recognitions: int):
    """Run full recognition analysis."""
    try:
        orchestrator = RecognitionOrchestrator()

        # Override sample data parameters if generating
        if data == "generate":
            # Modify data loader temporarily
            from .data_loader import DataLoader
            loader = DataLoader()
            orchestrator.employees, orchestrator.recognitions = loader.generate_sample_data(
                num_employees=employees, num_recognitions=recognitions
            )
            orchestrator.run_full_analysis(data_source="generate", output_dir=output)
        else:
            orchestrator.run_full_analysis(data_source=data, output_dir=output)

    except Exception as e:
        click.echo(f"❌ Error: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("employee_name")
@click.option("--detailed", is_flag=True, help="Generate detailed message")
def message(employee_name: str, detailed: bool):
    """Generate a recognition message for a specific employee."""
    try:
        if not os.getenv("ANTHROPIC_API_KEY"):
            click.echo("❌ Error: ANTHROPIC_API_KEY not set in environment", err=True)
            sys.exit(1)

        # Run a quick analysis first
        click.echo("📊 Running analysis for message generation...")
        orchestrator = RecognitionOrchestrator()
        result = orchestrator.run_full_analysis()

        # Find the employee
        target_analysis = None
        target_recommendation = None
        for emp_id, analysis in result.analyses.items():
            if analysis.employee.name.lower() == employee_name.lower():
                target_analysis = analysis
                # Find corresponding recommendation
                for rec in result.top_recommendations + result.hidden_gems + result.emerging_contributors:
                    if rec.employee_id == emp_id:
                        target_recommendation = rec
                        break
                break

        if not target_analysis:
            click.echo(f"❌ Employee '{employee_name}' not found", err=True)
            sys.exit(1)

        # Generate message
        click.echo(f"\n✨ Generating recognition message for {employee_name}...\n")
        ai_analyst = AIAnalyst()
        if target_recommendation:
            message_text = ai_analyst.generate_recognition_message(target_recommendation, target_analysis, detailed=detailed)
        else:
            message_text = "Unable to generate message - employee has insufficient recognition data."

        click.echo(message_text)
        click.echo("")

    except Exception as e:
        click.echo(f"❌ Error: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--data", default="generate", help="Data source")
@click.option("--format", type=click.Choice(["json", "markdown", "csv"]), default="markdown", help="Report format")
@click.option("--output", default="reports", help="Output directory")
def report(data: str, format: str, output: str):
    """Generate reports without showing console output."""
    try:
        click.echo("📊 Running analysis...")
        orchestrator = RecognitionOrchestrator()
        result = orchestrator.run_full_analysis(data_source=data, output_dir=output)

        report_gen = ReportGenerator(output)

        if format == "json":
            path = report_gen.generate_json_report(result)
            click.echo(f"✅ JSON report saved to: {path}")
        elif format == "markdown":
            path = report_gen.generate_markdown_report(result)
            click.echo(f"✅ Markdown report saved to: {path}")
        elif format == "csv":
            path = report_gen.generate_csv_recommendations(result.top_recommendations + result.hidden_gems)
            click.echo(f"✅ CSV report saved to: {path}")

    except Exception as e:
        click.echo(f"❌ Error: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--data", default="generate", help="Data source")
def insights(data: str):
    """Get AI-generated insights from the analysis."""
    try:
        if not os.getenv("ANTHROPIC_API_KEY"):
            click.echo("❌ Error: ANTHROPIC_API_KEY not set in environment", err=True)
            sys.exit(1)

        click.echo("📊 Running analysis for insights generation...")
        orchestrator = RecognitionOrchestrator()
        result = orchestrator.run_full_analysis(data_source=data)

        # Generate summary for AI analysis
        summary = f"""
Recognition Analysis Summary:
- Total Employees: {result.total_employees}
- Total Recognitions: {result.total_recognitions}
- Top Recommendation: {result.top_recommendations[0].employee_name if result.top_recommendations else 'N/A'}
- Hidden Gems Found: {len(result.hidden_gems)}
- Emerging Contributors: {len(result.emerging_contributors)}
- Team Insights: {result.team_insights}
"""

        click.echo("\n🤖 Generating AI insights...\n")
        ai_analyst = AIAnalyst()
        insights_text = ai_analyst.analyze_recognition_patterns(summary)
        click.echo(insights_text)

    except Exception as e:
        click.echo(f"❌ Error: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--data", required=True, help="Path to recognitions data (JSON file)")
@click.option("--company-id", required=True, help="Company identifier")
@click.option("--output", default="output", help="Output directory for recommendations")
@click.option("--format", multiple=True, default=["json", "csv"], help="Output formats (json, csv, markdown)")
def batch_recommend(data: str, company_id: str, output: str, format: tuple):
    """Run daily batch recommendations."""
    try:
        if not os.getenv("ANTHROPIC_API_KEY"):
            click.echo("❌ Error: ANTHROPIC_API_KEY not set in environment", err=True)
            sys.exit(1)

        # Load recognitions from file
        click.echo(f"📂 Loading recognitions from {data}...")
        loader = DataLoader()
        recognitions = loader.load_recognitions_from_file(data)

        if not recognitions:
            click.echo("❌ Error: No recognitions loaded", err=True)
            sys.exit(1)

        click.echo(f"✅ Loaded {len(recognitions)} recognitions")

        # Run batch orchestrator
        orchestrator = DailyBatchOrchestrator(output_dir=output)
        result = orchestrator.run_daily_batch(
            recognitions, company_id, output_formats=list(format)
        )

        # Summary output
        click.echo("")
        click.echo("📊 Batch Results:")
        click.echo(f"  - Total processed: {result['total_recognitions_processed']}")
        click.echo(f"  - Safe recognitions: {result['safe_recognitions']}")
        click.echo(f"  - Blocked: {result['blocked_recognitions']}")
        click.echo(f"  - Recommendations generated: {result['recommendations_generated']}")
        click.echo("")
        click.echo("📁 Output Files:")
        for fmt, path in result["output_files"].items():
            click.echo(f"  - {fmt}: {path}")
        click.echo(f"  - Audit log: {result['audit_log_path']}")

    except Exception as e:
        click.echo(f"❌ Error: {str(e)}", err=True)
        import traceback
        traceback.print_exc()
        sys.exit(1)


@cli.command()
@click.option("--recipient-id", required=True, help="Employee ID to audit")
@click.option("--days", default=90, help="Look back N days")
def audit_trail(recipient_id: str, days: int):
    """View audit trail for an employee."""
    try:
        logger = AuditLogger()
        trail = logger.get_audit_trail(recipient_id, days)

        if not trail:
            click.echo(f"ℹ️  No audit events found for {recipient_id}")
            return

        click.echo(f"📋 Audit Trail for {recipient_id} (last {days} days):")
        click.echo("")

        for event in trail:
            timestamp = event["timestamp"]
            event_type = event["event_type"]

            if event_type == "guardrail_decision":
                click.echo(f"  [{timestamp}] 🔒 GUARDRAIL: {event['flag_type']} ({event['severity']})")
                click.echo(f"     Action: {event['action_taken']}")
            elif event_type == "theme_extraction":
                click.echo(f"  [{timestamp}] 🎯 THEMES: Extracted {event['theme_count']} themes")
            elif event_type == "scoring_decision":
                click.echo(f"  [{timestamp}] 📊 SCORING: confidence={event['overall_confidence']:.1%}")
            elif event_type == "recommendation_generated":
                click.echo(f"  [{timestamp}] ✨ RECOMMENDATION: {event['confidence_level'].upper()}")
            click.echo("")

        click.echo(f"Total events: {len(trail)}")

    except Exception as e:
        click.echo(f"❌ Error: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
def version():
    """Show version information."""
    click.echo("Recognition Intelligence Engine v0.1.0")


if __name__ == "__main__":
    cli()
