from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class SafetyFlag(str, Enum):
    """Safety severity levels for recognition content."""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    BLOCK = "block"


class RecognitionType(str, Enum):
    PEER_TO_PEER = "peer-to-peer"
    MANAGER = "manager"
    SPOT_AWARD = "spot-award"
    TEAM_RECOGNITION = "team-recognition"
    MILESTONE = "milestone"


class ContributionType(str, Enum):
    LEADERSHIP = "leadership"
    TECHNICAL_EXCELLENCE = "technical_excellence"
    TEAMWORK = "teamwork"
    MENTORSHIP = "mentorship"
    INNOVATION = "innovation"
    SUPPORT = "support"


@dataclass
class ThemeExtraction:
    """Dynamically extracted theme/skill from recognition text."""
    theme: str
    confidence: float
    evidence: str
    category: str
    mention_count: int = 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "theme": self.theme,
            "confidence": self.confidence,
            "evidence": self.evidence,
            "category": self.category,
            "mention_count": self.mention_count,
        }


@dataclass
class GuardrailEvent:
    """Records a safety/guardrail decision for an audit trail."""
    recognition_id: str
    flag_type: str
    severity: SafetyFlag
    redaction_applied: bool
    redacted_text: Optional[str] = None
    action_taken: str = "none"
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "recognition_id": self.recognition_id,
            "flag_type": self.flag_type,
            "severity": self.severity.value,
            "redaction_applied": self.redaction_applied,
            "redacted_text": self.redacted_text,
            "action_taken": self.action_taken,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class RecognitionRecord:
    """Represents a single recognition event."""
    id: str
    sender_id: str
    sender_name: str
    receiver_id: str
    receiver_name: str
    timestamp: datetime
    message: str
    recognition_type: RecognitionType = RecognitionType.PEER_TO_PEER
    tags: List[str] = field(default_factory=list)
    team_sender: Optional[str] = None
    team_receiver: Optional[str] = None
    extracted_themes: List[ThemeExtraction] = field(default_factory=list)
    safety_events: List[GuardrailEvent] = field(default_factory=list)
    redacted_message: Optional[str] = None
    is_safe_to_use: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "sender_id": self.sender_id,
            "sender_name": self.sender_name,
            "receiver_id": self.receiver_id,
            "receiver_name": self.receiver_name,
            "timestamp": self.timestamp.isoformat(),
            "message": self.message,
            "recognition_type": self.recognition_type.value,
            "tags": self.tags,
            "team_sender": self.team_sender,
            "team_receiver": self.team_receiver,
            "extracted_themes": [t.to_dict() for t in self.extracted_themes],
            "is_safe_to_use": self.is_safe_to_use,
        }


@dataclass
class Employee:
    """Represents an employee entity."""
    id: str
    name: str
    team: Optional[str] = None
    department: Optional[str] = None
    recognitions_received: List[RecognitionRecord] = field(default_factory=list)
    recognitions_given: List[RecognitionRecord] = field(default_factory=list)


@dataclass
class NetworkMetrics:
    """Graph network metrics for an employee."""
    inbound_count: int = 0
    outbound_count: int = 0
    unique_recognizers: int = 0
    unique_recipients: int = 0
    betweenness_centrality: float = 0.0
    closeness_centrality: float = 0.0
    degree_centrality: float = 0.0
    teams_recognized: List[str] = field(default_factory=list)


@dataclass
class TemporalMetrics:
    """Time-based metrics for an employee."""
    last_recognition_date: Optional[datetime] = None
    days_since_recognition: int = 0
    recognition_frequency_monthly: float = 0.0
    recognition_trend: str = "stable"  # "increasing", "decreasing", "stable"
    monthly_counts: Dict[str, int] = field(default_factory=dict)


@dataclass
class ContributionProfile:
    """Inferred contribution patterns for an employee."""
    primary_type: Optional[ContributionType] = None
    secondary_types: List[ContributionType] = field(default_factory=list)
    keywords: Dict[str, float] = field(default_factory=dict)
    message_themes: List[str] = field(default_factory=list)
    impact_score: float = 0.0


@dataclass
class BiasIndicators:
    """Indicators of potential recognition bias."""
    is_under_recognized: bool = False
    siloed_within_team: bool = False
    lacks_manager_recognition: bool = False
    lacks_peer_recognition: bool = False
    recognition_gap_days: int = 0
    bias_score: float = 0.0


@dataclass
class MomentumScore:
    """Recognition momentum and visibility score."""
    recency_score: float = 0.0
    frequency_score: float = 0.0
    diversity_score: float = 0.0
    impact_score: float = 0.0
    consistency_score: float = 0.0
    overall_momentum: float = 0.0
    hidden_gem_score: float = 0.0


@dataclass
class EmployeeAnalysis:
    """Complete analysis for an employee."""
    employee: Employee
    network_metrics: NetworkMetrics
    temporal_metrics: TemporalMetrics
    contribution_profile: ContributionProfile
    bias_indicators: BiasIndicators
    momentum_score: MomentumScore
    recommendation_reason: str = ""
    recommendation_type: Optional[RecognitionType] = None
    suggested_message_tone: str = "professional"


@dataclass
class RecommendationInsight:
    """A single recognition recommendation."""
    employee_id: str
    employee_name: str
    rank: int
    reason: str
    recognition_type: RecognitionType
    suggested_tone: str
    data_evidence: Dict[str, Any] = field(default_factory=dict)
    suggested_message: Optional[str] = None
    suggested_timing: Optional[str] = None


@dataclass
class RecommendationOutput:
    """Final recommendation output for user facing + internal use."""
    person_name: str
    person_id: str
    confidence_level: str
    reason: str
    draft_message: str
    explanation: str
    themes: List[ThemeExtraction] = field(default_factory=list)
    internal_scores: Dict[str, float] = field(default_factory=dict)
    safe_to_show: bool = True
    safety_events: List[GuardrailEvent] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "person_name": self.person_name,
            "person_id": self.person_id,
            "confidence_level": self.confidence_level,
            "reason": self.reason,
            "draft_message": self.draft_message,
            "explanation": self.explanation,
            "themes": [t.to_dict() for t in self.themes],
            "internal_scores": self.internal_scores,
            "safe_to_show": self.safe_to_show,
            "timestamp": self.timestamp.isoformat(),
        }

    def to_public_dict(self) -> Dict[str, Any]:
        """User-facing output (excludes internal scores)."""
        return {
            "person_name": self.person_name,
            "reason": self.reason,
            "draft_message": self.draft_message,
            "confidence_level": self.confidence_level,
            "when": self.timestamp.isoformat(),
        }


@dataclass
class AnalysisResult:
    """Complete analysis results for the entire organization."""
    timestamp: datetime
    total_employees: int
    total_recognitions: int
    analyses: Dict[str, EmployeeAnalysis] = field(default_factory=dict)
    top_recommendations: List[RecommendationInsight] = field(default_factory=list)
    hidden_gems: List[RecommendationInsight] = field(default_factory=list)
    emerging_contributors: List[RecommendationInsight] = field(default_factory=list)
    team_insights: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    recognition_trends: Dict[str, Any] = field(default_factory=dict)
    bias_report: Dict[str, Any] = field(default_factory=dict)
