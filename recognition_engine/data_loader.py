import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Tuple
import pandas as pd

from .models import RecognitionRecord, RecognitionType, Employee


class DataLoader:
    """Load and generate recognition data."""

    def __init__(self):
        self.employees: Dict[str, Employee] = {}
        self.recognitions: List[RecognitionRecord] = []

    def load_from_json(self, file_path: str) -> Tuple[Dict[str, Employee], List[RecognitionRecord]]:
        """Load recognition records from JSON file."""
        with open(file_path) as f:
            data = json.load(f)

        recognitions = []
        for rec in data.get("recognitions", []):
            recognition = RecognitionRecord(
                id=rec["id"],
                sender_id=rec["sender_id"],
                sender_name=rec["sender_name"],
                receiver_id=rec["receiver_id"],
                receiver_name=rec["receiver_name"],
                timestamp=datetime.fromisoformat(rec["timestamp"]),
                message=rec["message"],
                recognition_type=RecognitionType(rec.get("type", "peer-to-peer")),
                tags=rec.get("tags", []),
                team_sender=rec.get("team_sender"),
                team_receiver=rec.get("team_receiver"),
            )
            recognitions.append(recognition)

        self.recognitions = recognitions
        self._build_employee_map()
        return self.employees, self.recognitions

    def load_from_csv(self, file_path: str) -> Tuple[Dict[str, Employee], List[RecognitionRecord]]:
        """Load recognition records from CSV file."""
        df = pd.read_csv(file_path)
        recognitions = []

        for _, row in df.iterrows():
            recognition = RecognitionRecord(
                id=str(row.get("id", "")),
                sender_id=str(row["sender_id"]),
                sender_name=str(row["sender_name"]),
                receiver_id=str(row["receiver_id"]),
                receiver_name=str(row["receiver_name"]),
                timestamp=pd.to_datetime(row["timestamp"]),
                message=str(row["message"]),
                recognition_type=RecognitionType(row.get("type", "peer-to-peer")),
                tags=row.get("tags", "").split("|") if isinstance(row.get("tags"), str) else [],
                team_sender=row.get("team_sender"),
                team_receiver=row.get("team_receiver"),
            )
            recognitions.append(recognition)

        self.recognitions = recognitions
        self._build_employee_map()
        return self.employees, self.recognitions

    def generate_sample_data(self, num_employees: int = 50, num_recognitions: int = 500) -> Tuple[Dict[str, Employee], List[RecognitionRecord]]:
        """Generate realistic sample recognition data."""
        teams = ["Engineering", "Product", "Design", "Marketing", "Sales", "HR", "Operations"]
        departments = ["Team A", "Team B", "Team C", "Team D"]

        # Generate employees
        first_names = ["Alex", "Jordan", "Casey", "Morgan", "Riley", "Taylor", "Jamie", "Quinn", "Sam", "Chris",
                       "Sarah", "Michael", "Jennifer", "David", "Emily", "Robert", "Jessica", "James", "Lisa", "John"]
        last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Chen", "Kumar", "Patel", "Garcia", "Rodriguez",
                      "Miller", "Davis", "Wilson", "Moore", "Taylor", "Anderson", "Thomas", "Jackson", "White", "Harris"]

        employees_list = []
        for i in range(num_employees):
            emp_id = f"emp_{i:04d}"
            name = f"{random.choice(first_names)} {random.choice(last_names)}"
            team = random.choice(teams)
            dept = random.choice(departments)
            employees_list.append((emp_id, name, team, dept))

        for emp_id, name, team, dept in employees_list:
            self.employees[emp_id] = Employee(id=emp_id, name=name, team=team, department=dept)

        # Generate recognitions
        recognition_messages_templates = [
            "Excellent work on {project}. {name} showed great initiative and leadership.",
            "{name} went above and beyond to help the team with {task}.",
            "Great mentorship! {name} helped onboard new team members effectively.",
            "{name} demonstrated exceptional technical skills on the recent {project}.",
            "Thank you {name} for supporting the team during {event}. Incredible dedication.",
            "Innovation award: {name} came up with a brilliant solution for {problem}.",
            "{name} collaborated across teams to improve {outcome}.",
            "Outstanding communication and teamwork from {name} on {project}.",
            "{name} took initiative to improve our {process}. Great leadership!",
            "Peer recognition for {name}'s consistent support and helpfulness.",
        ]

        contribution_tags = [
            "leadership", "technical_excellence", "teamwork", "mentorship",
            "innovation", "support", "communication", "ownership"
        ]

        base_date = datetime.now() - timedelta(days=365)

        for i in range(num_recognitions):
            sender = random.choice(employees_list)
            receiver = random.choice(employees_list)

            # Avoid self-recognition (rare but possible)
            if sender[0] == receiver[0]:
                receiver = random.choice(employees_list)

            sender_id, sender_name, sender_team, _ = sender
            receiver_id, receiver_name, receiver_team, _ = receiver

            # 80% peer-to-peer, 15% manager, 5% team
            if random.random() < 0.15:
                rec_type = RecognitionType.MANAGER
            elif random.random() < 0.05:
                rec_type = RecognitionType.TEAM_RECOGNITION
            else:
                rec_type = RecognitionType.PEER_TO_PEER

            timestamp = base_date + timedelta(days=random.randint(0, 364))

            template = random.choice(recognition_messages_templates)
            message = template.format(
                name=receiver_name,
                project=random.choice(["Project Alpha", "Q3 Initiative", "New Feature", "Infrastructure Upgrade"]),
                task=random.choice(["code review", "documentation", "debugging", "architecture design"]),
                event=random.choice(["crunch week", "launch", "customer issue", "team restructure"]),
                problem=random.choice(["performance bottleneck", "user experience issue", "workflow inefficiency"]),
                process=random.choice(["documentation", "testing", "deployment", "onboarding"]),
                outcome=random.choice(["system reliability", "team productivity", "customer satisfaction"])
            )

            tags = random.sample(contribution_tags, random.randint(1, 3))

            recognition = RecognitionRecord(
                id=f"rec_{i:06d}",
                sender_id=sender_id,
                sender_name=sender_name,
                receiver_id=receiver_id,
                receiver_name=receiver_name,
                timestamp=timestamp,
                message=message,
                recognition_type=rec_type,
                tags=tags,
                team_sender=sender_team,
                team_receiver=receiver_team,
            )
            self.recognitions.append(recognition)

        self._build_employee_map()
        return self.employees, self.recognitions

    def _build_employee_map(self):
        """Build employee records with their recognitions."""
        # Get all unique employee IDs
        all_emp_ids = set()
        for rec in self.recognitions:
            all_emp_ids.add(rec.receiver_id)
            all_emp_ids.add(rec.sender_id)

        # Create employees for those not already created
        for emp_id in all_emp_ids:
            if emp_id not in self.employees:
                self.employees[emp_id] = Employee(id=emp_id, name=f"Employee {emp_id}")

        # Assign recognitions to employees
        for rec in self.recognitions:
            if rec.receiver_id in self.employees:
                self.employees[rec.receiver_id].recognitions_received.append(rec)
            if rec.sender_id in self.employees:
                self.employees[rec.sender_id].recognitions_given.append(rec)

    def to_json(self, file_path: str):
        """Export current data to JSON."""
        data = {
            "employees": [
                {
                    "id": emp.id,
                    "name": emp.name,
                    "team": emp.team,
                    "department": emp.department,
                }
                for emp in self.employees.values()
            ],
            "recognitions": [rec.to_dict() for rec in self.recognitions],
        }
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, "w") as f:
            json.dump(data, f, indent=2)

    def to_csv(self, file_path: str):
        """Export current data to CSV."""
        data = [rec.to_dict() for rec in self.recognitions]
        df = pd.DataFrame(data)
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(file_path, index=False)

    def load_recognitions_from_file(self, file_path: str) -> List[RecognitionRecord]:
        """Load recognitions from JSON or CSV file.

        Args:
            file_path: Path to JSON or CSV file

        Returns:
            List of RecognitionRecord objects
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        if path.suffix.lower() == ".json":
            _, recognitions = self.load_from_json(file_path)
        elif path.suffix.lower() == ".csv":
            _, recognitions = self.load_from_csv(file_path)
        else:
            raise ValueError(f"Unsupported file format: {path.suffix}")

        return recognitions
