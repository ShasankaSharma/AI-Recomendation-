#!/usr/bin/env python3
"""Quick test of batch recommendation system."""

import json
from datetime import datetime, timedelta
from recognition_engine.models import RecognitionRecord, RecognitionType
from recognition_engine.batch_orchestrator import DailyBatchOrchestrator


def create_sample_recognitions():
    """Create sample recognitions for testing."""
    recognitions = []

    # Sample recognitions for Jane (high confidence candidate)
    jane_recs = [
        {
            "id": "rec_1",
            "sender_id": "emp_2",
            "sender_name": "Bob",
            "receiver_id": "emp_1",
            "receiver_name": "Jane",
            "timestamp": (datetime.now() - timedelta(days=5)).isoformat(),
            "message": "Jane did an amazing job improving our API latency by 40%. Great technical excellence and leadership shown during the initiative.",
            "type": "peer-to-peer",
            "team_sender": "Engineering",
            "team_receiver": "Engineering",
        },
        {
            "id": "rec_2",
            "sender_id": "emp_3",
            "sender_name": "Carol",
            "receiver_id": "emp_1",
            "receiver_name": "Jane",
            "timestamp": (datetime.now() - timedelta(days=15)).isoformat(),
            "message": "Jane's cross-team collaboration on the frontend-backend integration was exemplary. She communicated clearly and helped our team ship faster.",
            "type": "peer-to-peer",
            "team_sender": "Frontend",
            "team_receiver": "Engineering",
        },
        {
            "id": "rec_3",
            "sender_id": "emp_4",
            "sender_name": "David",
            "receiver_id": "emp_1",
            "receiver_name": "Jane",
            "timestamp": (datetime.now() - timedelta(days=25)).isoformat(),
            "message": "Jane mentored our interns on system design principles. Her mentorship was invaluable and showed real leadership potential.",
            "type": "manager",
            "team_sender": "Engineering",
            "team_receiver": "Engineering",
        },
    ]

    # Sample recognitions for Tom (lower confidence)
    tom_recs = [
        {
            "id": "rec_4",
            "sender_id": "emp_5",
            "sender_name": "Eve",
            "receiver_id": "emp_6",
            "receiver_name": "Tom",
            "timestamp": (datetime.now() - timedelta(days=60)).isoformat(),
            "message": "Tom helped with the project and provided some support.",
            "type": "peer-to-peer",
            "team_sender": "Product",
            "team_receiver": "Product",
        },
    ]

    # Sample with PII (should be redacted)
    pii_rec = {
        "id": "rec_5",
        "sender_id": "emp_7",
        "sender_name": "Frank",
        "receiver_id": "emp_8",
        "receiver_name": "Grace",
        "timestamp": datetime.now().isoformat(),
        "message": "Grace recovered from her knee surgery but still shipped excellent features. Her email is grace@company.com and phone is 555-123-4567.",
        "type": "peer-to-peer",
        "team_sender": "Design",
        "team_receiver": "Design",
    }

    # Convert to RecognitionRecord objects
    for rec_dict in jane_recs + tom_recs + [pii_rec]:
        rec = RecognitionRecord(
            id=rec_dict["id"],
            sender_id=rec_dict["sender_id"],
            sender_name=rec_dict["sender_name"],
            receiver_id=rec_dict["receiver_id"],
            receiver_name=rec_dict["receiver_name"],
            timestamp=datetime.fromisoformat(rec_dict["timestamp"]),
            message=rec_dict["message"],
            recognition_type=RecognitionType(rec_dict.get("type", "peer-to-peer")),
            team_sender=rec_dict.get("team_sender"),
            team_receiver=rec_dict.get("team_receiver"),
        )
        recognitions.append(rec)

    return recognitions


def test_batch_recommendations():
    """Test the batch recommendation system."""
    print("🚀 Testing batch recommendation system...")
    print()

    # Create sample data
    recognitions = create_sample_recognitions()
    print(f"✅ Created {len(recognitions)} sample recognitions")

    # Mock theme extraction (since API key may not be set)
    from recognition_engine.models import ThemeExtraction
    from datetime import datetime

    theme_mapping = {
        "rec_1": [
            ThemeExtraction("API Performance", 0.95, "improved API latency by 40%", "technical", 1),
            ThemeExtraction("Technical Leadership", 0.88, "showed leadership during initiative", "leadership", 1),
        ],
        "rec_2": [
            ThemeExtraction("Cross-team Collaboration", 0.92, "worked across frontend and backend", "soft_skills", 1),
            ThemeExtraction("Communication", 0.85, "clear communication", "soft_skills", 1),
        ],
        "rec_3": [
            ThemeExtraction("Mentorship", 0.90, "mentored interns on system design", "leadership", 1),
        ],
        "rec_4": [
            ThemeExtraction("Support", 0.6, "provided support", "soft_skills", 1),
        ],
        "rec_5": [
            ThemeExtraction("Problem Solving", 0.75, "shipped features despite challenges", "technical", 1),
        ],
    }

    # Inject themes
    for rec in recognitions:
        rec.extracted_themes = theme_mapping.get(rec.id, [])

    # Run batch
    orchestrator = DailyBatchOrchestrator(output_dir="test_output", log_dir="test_logs")
    result = orchestrator.run_daily_batch(
        recognitions,
        company_id="test_org",
        output_formats=["json", "csv"],
    )

    print()
    print("📊 Results:")
    print(f"  Total: {result['total_recognitions_processed']}")
    print(f"  Safe: {result['safe_recognitions']}")
    print(f"  Blocked: {result['blocked_recognitions']}")
    print(f"  Recommendations: {result['recommendations_generated']}")
    print()

    # Show recommendations
    with open(result["output_files"]["json"]) as f:
        data = json.load(f)
        for rec in data["recommendations"]:
            print(f"✨ {rec['person_name']} ({rec['confidence_level'].upper()})")
            print(f"   Reason: {rec['reason']}")
            print(f"   Message: {rec['draft_message']}")
            print()

    print("✅ Test complete!")


if __name__ == "__main__":
    test_batch_recommendations()
