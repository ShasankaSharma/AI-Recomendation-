from typing import Dict, List, Tuple
from collections import defaultdict
from .models import Employee, RecognitionRecord, RecognitionType, BiasIndicators


class BiasDetector:
    """Detect potential recognition bias and gaps."""

    def __init__(self):
        self.indicators: Dict[str, BiasIndicators] = {}

    def analyze_bias(
        self,
        employees: Dict[str, Employee],
        recognitions: List[RecognitionRecord],
        network_metrics: Dict,
        temporal_metrics: Dict,
    ) -> Dict[str, BiasIndicators]:
        """Analyze bias indicators for each employee."""
        indicators = {}

        for emp_id, employee in employees.items():
            bias = BiasIndicators()

            # Check if under-recognized
            num_recognitions = len(employee.recognitions_received)
            avg_recognitions = sum(len(e.recognitions_received) for e in employees.values()) / len(employees) if employees else 0

            if num_recognitions < avg_recognitions * 0.5 and num_recognitions > 0:
                bias.is_under_recognized = True

            # Check if siloed within team
            bias.siloed_within_team = self._check_silo_bias(employee, employees)

            # Check manager vs peer recognition balance
            manager_recs = sum(1 for rec in employee.recognitions_received if rec.recognition_type == RecognitionType.MANAGER)
            peer_recs = sum(1 for rec in employee.recognitions_received if rec.recognition_type == RecognitionType.PEER_TO_PEER)

            if peer_recs > 0 and manager_recs == 0:
                bias.lacks_manager_recognition = True
            if manager_recs > 0 and peer_recs == 0:
                bias.lacks_peer_recognition = True

            # Check recognition gap
            temporal = temporal_metrics.get(emp_id)
            if temporal:
                bias.recognition_gap_days = temporal.days_since_recognition if temporal.days_since_recognition != float('inf') else 0

            # Calculate overall bias score
            bias.bias_score = self._calculate_bias_score(bias, num_recognitions, avg_recognitions)

            indicators[emp_id] = bias

        self.indicators = indicators
        return indicators

    def _check_silo_bias(self, employee: Employee, all_employees: Dict[str, Employee]) -> bool:
        """Check if an employee's recognitions are siloed within their team."""
        if not employee.recognitions_received:
            return False

        employee_team = employee.team
        if not employee_team:
            return False

        # Count recognitions from same team vs different teams
        same_team_count = sum(1 for rec in employee.recognitions_received if rec.team_sender == employee_team)
        different_team_count = len(employee.recognitions_received) - same_team_count

        # If >80% from same team, consider it siloed
        if len(employee.recognitions_received) > 0:
            silo_ratio = same_team_count / len(employee.recognitions_received)
            return silo_ratio > 0.8

        return False

    def _calculate_bias_score(self, bias: BiasIndicators, individual_count: int, average_count: float) -> float:
        """Calculate an overall bias indicator score (0-1)."""
        score = 0.0

        if bias.is_under_recognized:
            score += 0.3

        if bias.siloed_within_team:
            score += 0.2

        if bias.lacks_manager_recognition:
            score += 0.15

        if bias.lacks_peer_recognition:
            score += 0.15

        # Recognition gap penalty (increases with time)
        if bias.recognition_gap_days > 180:
            score += 0.2
        elif bias.recognition_gap_days > 90:
            score += 0.1

        return min(1.0, score)

    def identify_under_recognized(self, top_n: int = 10) -> List[Tuple[str, BiasIndicators, int]]:
        """Identify employees with high potential but low recognition."""
        candidates = []

        for emp_id, bias in self.indicators.items():
            if bias.is_under_recognized:
                candidates.append((emp_id, bias, bias.bias_score))

        ranked = sorted(candidates, key=lambda x: x[2], reverse=True)
        return [(emp_id, bias) for emp_id, bias, _ in ranked[:top_n]]

    def identify_siloed_teams(self, employees: Dict[str, Employee]) -> List[Tuple[str, float, List[str]]]:
        """Identify teams with siloed recognition patterns."""
        team_silos = defaultdict(float)
        team_members = defaultdict(list)

        for emp_id, employee in employees.items():
            if employee.team:
                team_members[employee.team].append(emp_id)
                bias = self.indicators.get(emp_id)
                if bias and bias.siloed_within_team:
                    team_silos[employee.team] += 1

        # Calculate silo ratio per team
        team_silo_ratios = []
        for team, silo_count in team_silos.items():
            ratio = silo_count / len(team_members[team]) if team_members[team] else 0
            members = team_members[team]
            team_silo_ratios.append((team, ratio, members))

        ranked = sorted(team_silo_ratios, key=lambda x: x[1], reverse=True)
        return ranked

    def identify_recognition_gap_patterns(self, gap_threshold_days: int = 90) -> Dict[str, List[str]]:
        """Identify employees with recognition gaps and their patterns."""
        gaps_by_reason = defaultdict(list)

        for emp_id, bias in self.indicators.items():
            if bias.recognition_gap_days > gap_threshold_days:
                # Categorize the gap reason
                if bias.lacks_manager_recognition and not bias.lacks_peer_recognition:
                    reason = "Missing manager recognition"
                elif bias.lacks_peer_recognition and not bias.lacks_manager_recognition:
                    reason = "Missing peer recognition"
                elif bias.siloed_within_team:
                    reason = "Team silo"
                else:
                    reason = "General visibility gap"

                gaps_by_reason[reason].append(emp_id)

        return dict(gaps_by_reason)

    def get_bias_report(self) -> Dict[str, any]:
        """Generate a summary bias report."""
        if not self.indicators:
            return {}

        under_recognized_count = sum(1 for b in self.indicators.values() if b.is_under_recognized)
        siloed_count = sum(1 for b in self.indicators.values() if b.siloed_within_team)
        no_manager_count = sum(1 for b in self.indicators.values() if b.lacks_manager_recognition)
        no_peer_count = sum(1 for b in self.indicators.values() if b.lacks_peer_recognition)

        avg_bias_score = sum(b.bias_score for b in self.indicators.values()) / len(self.indicators) if self.indicators else 0

        return {
            "total_employees_analyzed": len(self.indicators),
            "under_recognized": under_recognized_count,
            "siloed_within_team": siloed_count,
            "lacking_manager_recognition": no_manager_count,
            "lacking_peer_recognition": no_peer_count,
            "average_bias_score": avg_bias_score,
        }
