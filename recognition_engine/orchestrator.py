from datetime import datetime
from typing import Dict, Tuple
from .models import Employee, RecognitionRecord, AnalysisResult, EmployeeAnalysis, ContributionType
from .data_loader import DataLoader
from .graph_analyzer import GraphAnalyzer
from .temporal_analyzer import TemporalAnalyzer
from .nlp_analyzer import NLPAnalyzer
from .bias_detector import BiasDetector
from .scorer import MomentumScorer
from .recommender import Recommender
from .report_generator import ReportGenerator


class RecognitionOrchestrator:
    """Orchestrate the complete recognition analysis pipeline."""

    def __init__(self):
        self.employees: Dict[str, Employee] = {}
        self.recognitions: list[RecognitionRecord] = []
        self.analysis_result: AnalysisResult | None = None

    def run_full_analysis(self, data_source: str = "generate", output_dir: str = "reports") -> AnalysisResult:
        """Run the complete analysis pipeline."""
        print("🚀 Starting Recognition Intelligence Analysis...")

        # Phase 1: Load data
        print("📊 Loading data...")
        self.employees, self.recognitions = self._load_data(data_source)
        print(f"   Loaded {len(self.employees)} employees and {len(self.recognitions)} recognition records")

        # Phase 2: Build graph
        print("🔗 Building recognition network...")
        graph_analyzer = GraphAnalyzer()
        graph_analyzer.build_graph(self.employees, self.recognitions)
        network_metrics = graph_analyzer.calculate_metrics(self.employees)
        print(f"   Network density: {graph_analyzer.get_network_density():.3f}")

        # Phase 3: Temporal analysis
        print("⏰ Analyzing temporal patterns...")
        temporal_analyzer = TemporalAnalyzer()
        temporal_metrics = temporal_analyzer.analyze_temporal_patterns(self.employees, self.recognitions)

        # Phase 4: NLP analysis
        print("💬 Analyzing recognition messages...")
        nlp_analyzer = NLPAnalyzer()
        contribution_profiles = nlp_analyzer.analyze_employees(self.employees)

        # Phase 5: Bias detection
        print("🔍 Detecting recognition gaps and biases...")
        bias_detector = BiasDetector()
        bias_indicators = bias_detector.analyze_bias(self.employees, self.recognitions, network_metrics, temporal_metrics)

        # Phase 6: Build complete analyses
        print("📈 Calculating momentum scores...")
        analyses: Dict[str, EmployeeAnalysis] = {}
        for emp_id, employee in self.employees.items():
            analysis = EmployeeAnalysis(
                employee=employee,
                network_metrics=network_metrics.get(emp_id),
                temporal_metrics=temporal_metrics.get(emp_id),
                contribution_profile=contribution_profiles.get(emp_id),
                bias_indicators=bias_indicators.get(emp_id),
                momentum_score=None,  # Will be set after scoring
            )
            analyses[emp_id] = analysis

        scorer = MomentumScorer()
        momentum_scores = scorer.calculate_momentum_scores(analyses)
        for emp_id, analysis in analyses.items():
            analysis.momentum_score = momentum_scores.get(emp_id)

        # Phase 7: Generate recommendations
        print("🎯 Generating recommendations...")
        recommender = Recommender()
        all_recommendations = recommender.generate_recommendations(analyses, self.employees)

        top_recs = recommender.get_top_recommendations(10)
        hidden_gems = recommender.get_hidden_gems(10)
        emerging = recommender.get_emerging_contributors(10)

        print(f"   Top recommendations: {len(top_recs)}")
        print(f"   Hidden gems found: {len(hidden_gems)}")
        print(f"   Emerging contributors: {len(emerging)}")

        # Phase 8: Generate insights
        print("📊 Generating team and organizational insights...")
        team_insights = self._generate_team_insights(analyses)
        recognition_trends = self._generate_trends(scorer, analyses)
        bias_report = bias_detector.get_bias_report()

        # Phase 9: Create result
        self.analysis_result = AnalysisResult(
            timestamp=datetime.now(),
            total_employees=len(self.employees),
            total_recognitions=len(self.recognitions),
            analyses=analyses,
            top_recommendations=top_recs,
            hidden_gems=hidden_gems,
            emerging_contributors=emerging,
            team_insights=team_insights,
            recognition_trends=recognition_trends,
            bias_report=bias_report,
        )

        # Phase 10: Generate reports
        print("📝 Generating reports...")
        report_gen = ReportGenerator(output_dir)
        json_report = report_gen.generate_json_report(self.analysis_result)
        md_report = report_gen.generate_markdown_report(self.analysis_result)
        csv_report = report_gen.generate_csv_recommendations(all_recommendations)

        print(f"✅ Analysis complete!")
        print(f"   JSON Report: {json_report}")
        print(f"   Markdown Report: {md_report}")
        print(f"   CSV Report: {csv_report}")
        print("")
        print(report_gen.generate_console_report(self.analysis_result))

        return self.analysis_result

    def _load_data(self, data_source: str) -> Tuple[Dict[str, Employee], list[RecognitionRecord]]:
        """Load data from specified source."""
        loader = DataLoader()

        if data_source == "generate":
            return loader.generate_sample_data(num_employees=50, num_recognitions=500)
        elif data_source.endswith(".json"):
            return loader.load_from_json(data_source)
        elif data_source.endswith(".csv"):
            return loader.load_from_csv(data_source)
        else:
            # Try to load as JSON by default
            return loader.load_from_json(data_source)

    def _generate_team_insights(self, analyses: Dict[str, EmployeeAnalysis]) -> Dict:
        """Generate insights aggregated by team."""
        team_insights = {}

        # Group by team
        teams = {}
        for emp_id, analysis in analyses.items():
            team = analysis.employee.team or "Unassigned"
            if team not in teams:
                teams[team] = []
            teams[team].append((emp_id, analysis))

        # Calculate insights per team
        for team, members in teams.items():
            team_momentum = sum(a[1].momentum_score.overall_momentum for a in members) / len(members) if members else 0
            top_member = max(members, key=lambda x: x[1].momentum_score.overall_momentum) if members else None

            # Check for silos
            cross_team_count = sum(1 for _, a in members if len(a.network_metrics.teams_recognized) > 1)
            silo_status = "Collaborative" if cross_team_count > len(members) * 0.3 else "Siloed"

            team_insights[team] = {
                "recognition_strength": f"{team_momentum:.1%}",
                "member_count": len(members),
                "top_contributor": top_member[1].employee.name if top_member else "N/A",
                "silo_status": silo_status,
                "average_momentum": team_momentum,
            }

        return team_insights

    def _generate_trends(self, scorer: MomentumScorer, analyses: Dict[str, EmployeeAnalysis]) -> Dict:
        """Generate organization-wide trends."""
        visibility_analysis = scorer.get_visibility_analysis()

        return {
            "average_momentum": f"{visibility_analysis.get('average_momentum', 0):.1%}",
            "max_momentum": f"{visibility_analysis.get('max_momentum', 0):.1%}",
            "min_momentum": f"{visibility_analysis.get('min_momentum', 0):.1%}",
            "average_visibility": f"{visibility_analysis.get('average_visibility', 0):.1%}",
            "hidden_gems_identified": visibility_analysis.get("hidden_gems_count", 0),
        }
