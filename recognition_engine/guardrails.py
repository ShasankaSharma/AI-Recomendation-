"""Safety and guardrail checks for recognition content."""

import re
from typing import Tuple, List, Dict, Any, Optional
from datetime import datetime
from anthropic import Anthropic

from .models import SafetyFlag, GuardrailEvent


class GuardrailChecker:
    """Detects and redacts sensitive information in recognition text."""

    def __init__(self):
        self.client = Anthropic()
        self.health_keywords = {
            "diagnosis", "diagnosed", "treatment", "therapy", "surgery",
            "medication", "disability", "disabled", "health issue", "mental health",
            "depression", "anxiety", "cancer", "covid", "pregnant", "pregnancy",
            "hospital", "clinic", "medical", "patient", "doctor", "nurse",
            "disease", "illness", "sick", "sickness", "disorder",
        }

    def check_secrets(self, text: str) -> Tuple[bool, Optional[str], SafetyFlag]:
        """Detect API keys, passwords, credentials.

        Returns: (is_safe, redacted_text, severity)
        Permissive: only BLOCK if high-confidence patterns detected.
        """
        patterns = [
            r"(?i)(api[_-]?key|password|token|credential|secret)\s*[:=]\s*['\"]?[A-Za-z0-9_\-\.]{20,}['\"]?",
            r"sk-[A-Za-z0-9]{20,}",  # OpenAI-style
            r"[A-Za-z0-9]{40}",  # Generic long token
        ]

        for pattern in patterns:
            if re.search(pattern, text):
                return False, None, SafetyFlag.BLOCK

        return True, text, SafetyFlag.NONE

    def check_pii(self, text: str) -> Tuple[bool, str, SafetyFlag]:
        """Detect PII: emails, phone numbers, SSN, ID numbers.

        Returns: (is_safe, redacted_text, severity)
        Redacts but allows processing.
        """
        redacted = text
        found_pii = False

        # Email addresses
        email_pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        if re.search(email_pattern, redacted):
            redacted = re.sub(email_pattern, "[email]", redacted)
            found_pii = True

        # Phone numbers (US format)
        phone_pattern = r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b|\b\d{10}\b"
        if re.search(phone_pattern, redacted):
            redacted = re.sub(phone_pattern, "[phone]", redacted)
            found_pii = True

        # SSN
        ssn_pattern = r"\b\d{3}-\d{2}-\d{4}\b"
        if re.search(ssn_pattern, redacted):
            redacted = re.sub(ssn_pattern, "[ssn]", redacted)
            found_pii = True

        # Generic ID patterns
        id_pattern = r"\b(?:employee\s*id|emp\s*id|id\s*number)[:=]?\s*([A-Za-z0-9\-]{5,})\b"
        if re.search(id_pattern, redacted, re.IGNORECASE):
            redacted = re.sub(id_pattern, "[id]", redacted, flags=re.IGNORECASE)
            found_pii = True

        if found_pii:
            return True, redacted, SafetyFlag.LOW
        return True, text, SafetyFlag.NONE

    def check_health_info(self, text: str) -> Tuple[bool, str, SafetyFlag]:
        """Detect health/PHI information: diagnoses, treatments, disabilities.

        Returns: (is_safe, redacted_text, severity)
        Redacts health keywords.
        """
        redacted = text
        found_health = False

        for keyword in self.health_keywords:
            pattern = rf"\b{re.escape(keyword)}\b"
            if re.search(pattern, text, re.IGNORECASE):
                redacted = re.sub(pattern, "[health-info]", redacted, flags=re.IGNORECASE)
                found_health = True

        if found_health:
            return True, redacted, SafetyFlag.MEDIUM

        return True, text, SafetyFlag.NONE

    def check_hate_speech(self, text: str) -> Tuple[bool, SafetyFlag]:
        """Detect hate speech, racism, abuse using Claude API.

        Returns: (is_safe, severity)
        BLOCKs if detected.
        """
        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=100,
                messages=[
                    {
                        "role": "user",
                        "content": f"""Does this text contain hate speech, racism, sexism, slurs, or harassment?
Answer ONLY "yes" or "no".

Text: {text}""",
                    }
                ],
            )
            answer = response.content[0].text.strip().lower()
            if "yes" in answer:
                return False, SafetyFlag.BLOCK
            return True, SafetyFlag.NONE
        except Exception as e:
            print(f"Warning: Hate speech check failed: {e}")
            return True, SafetyFlag.NONE

    def check_client_confidential(
        self, text: str, company_config: Optional[Dict[str, Any]] = None
    ) -> Tuple[bool, str, SafetyFlag]:
        """Detect client confidential details using company config.

        Args:
            text: Recognition text
            company_config: Dict with optional 'confidential_keywords' list

        Returns: (is_safe, redacted_text, severity)
        """
        if not company_config or "confidential_keywords" not in company_config:
            return True, text, SafetyFlag.NONE

        redacted = text
        found_confidential = False

        for keyword in company_config.get("confidential_keywords", []):
            pattern = rf"\b{re.escape(keyword)}\b"
            if re.search(pattern, text, re.IGNORECASE):
                redacted = re.sub(
                    pattern, "[confidential]", redacted, flags=re.IGNORECASE
                )
                found_confidential = True

        if found_confidential:
            return True, redacted, SafetyFlag.MEDIUM

        return True, text, SafetyFlag.NONE

    def run_all_checks(
        self, text: str, recognition_id: str, company_config: Optional[Dict[str, Any]] = None
    ) -> Tuple[bool, str, SafetyFlag, List[GuardrailEvent]]:
        """Run all guardrail checks in order.

        Returns:
            - safe_to_use: bool (False if BLOCK)
            - safe_text: str (redacted if needed)
            - max_severity: SafetyFlag
            - events: list of GuardrailEvent for audit trail
        """
        events: List[GuardrailEvent] = []
        current_text = text
        max_severity = SafetyFlag.NONE

        # 1. Secrets (blocks immediately)
        is_safe, _, flag = self.check_secrets(current_text)
        if not is_safe:
            event = GuardrailEvent(
                recognition_id=recognition_id,
                flag_type="secret",
                severity=SafetyFlag.BLOCK,
                redaction_applied=False,
                action_taken="block",
                timestamp=datetime.now(),
            )
            events.append(event)
            return False, current_text, SafetyFlag.BLOCK, events

        # 2. PII (redacts)
        is_safe, redacted, flag = self.check_pii(current_text)
        if flag != SafetyFlag.NONE:
            current_text = redacted
            event = GuardrailEvent(
                recognition_id=recognition_id,
                flag_type="pii",
                severity=flag,
                redaction_applied=True,
                redacted_text=redacted,
                action_taken="redact",
                timestamp=datetime.now(),
            )
            events.append(event)
            max_severity = flag

        # 3. Health info (redacts)
        is_safe, redacted, flag = self.check_health_info(current_text)
        if flag != SafetyFlag.NONE:
            current_text = redacted
            event = GuardrailEvent(
                recognition_id=recognition_id,
                flag_type="health",
                severity=flag,
                redaction_applied=True,
                redacted_text=redacted,
                action_taken="redact",
                timestamp=datetime.now(),
            )
            events.append(event)
            if flag.value > max_severity.value:
                max_severity = flag

        # 4. Client confidential (redacts)
        is_safe, redacted, flag = self.check_client_confidential(
            current_text, company_config
        )
        if flag != SafetyFlag.NONE:
            current_text = redacted
            event = GuardrailEvent(
                recognition_id=recognition_id,
                flag_type="client_confidential",
                severity=flag,
                redaction_applied=True,
                redacted_text=redacted,
                action_taken="redact",
                timestamp=datetime.now(),
            )
            events.append(event)
            if flag.value > max_severity.value:
                max_severity = flag

        # 5. Hate speech (blocks)
        is_safe, flag = self.check_hate_speech(current_text)
        if not is_safe:
            event = GuardrailEvent(
                recognition_id=recognition_id,
                flag_type="hate_speech",
                severity=SafetyFlag.BLOCK,
                redaction_applied=False,
                action_taken="block",
                timestamp=datetime.now(),
            )
            events.append(event)
            return False, current_text, SafetyFlag.BLOCK, events

        safe_to_use = max_severity != SafetyFlag.BLOCK
        return safe_to_use, current_text, max_severity, events
