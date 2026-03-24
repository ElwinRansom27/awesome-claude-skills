"""Interview subagent - asks questions to build the personality profile."""

import json
import re
from pathlib import Path

from sol.llm.base import LLMBackend, Message
from sol.memory.profile import PersonalityProfile


PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "interviewer_system.txt"


class Interviewer:
    """Interview subagent that asks questions to fill profile gaps."""

    def __init__(self, llm: LLMBackend, profile: PersonalityProfile, config: dict):
        self.llm = llm
        self.profile = profile
        self.config = config.get("interview", {})
        self.max_questions = self.config.get("max_questions_per_session", 5)
        self.conversation: list[Message] = []
        self.questions_asked = 0
        self._system_template = PROMPT_PATH.read_text()

    def _build_system_prompt(self) -> str:
        gaps = self.profile.get_gap_topics()
        gap_text = "\n".join(f"- {g.replace('_', ' ').title()}" for g in gaps) if gaps else "No major gaps identified."
        return self._system_template.format(
            profile_summary=self.profile.get_summary(),
            gap_topics=gap_text,
        )

    def _extract_insights(self, response: str) -> tuple[str, list[str], dict]:
        """Extract conversational text and structured insights from response."""
        # Try to find JSON block at end of response
        json_match = re.search(r"```json\s*(\{.*?\})\s*```", response, re.DOTALL)
        if not json_match:
            # Try raw JSON at end
            json_match = re.search(r"(\{\"insights\".*?\})\s*$", response, re.DOTALL)

        conversational_text = response
        insights = []
        profile_updates = {}

        if json_match:
            conversational_text = response[:json_match.start()].strip()
            try:
                data = json.loads(json_match.group(1))
                insights = data.get("insights", [])
                profile_updates = data.get("profile_updates", {})
            except json.JSONDecodeError:
                pass

        return conversational_text, insights, profile_updates

    def _apply_profile_updates(self, insights: list[str], updates: dict) -> None:
        """Apply extracted insights to the personality profile."""
        for field, value in updates.items():
            if field in self.profile.data:
                if isinstance(self.profile.data[field], list) and isinstance(value, str):
                    self.profile.append_to_field(field, value)
                elif isinstance(self.profile.data[field], list) and isinstance(value, list):
                    for item in value:
                        self.profile.append_to_field(field, item)
                else:
                    self.profile.update_field(field, value)

    def start_session(self) -> str:
        """Start an interview session. Returns the first question."""
        self.conversation = []
        self.questions_asked = 0

        system_prompt = self._build_system_prompt()
        messages = [
            Message(role="system", content=system_prompt),
            Message(role="user", content="Let's start the interview. Ask me your first question."),
        ]

        response = self.llm.generate(messages)
        conversational_text, _, _ = self._extract_insights(response)

        self.conversation.append(Message(role="assistant", content=response))
        self.questions_asked = 1

        return conversational_text

    def respond(self, user_answer: str) -> tuple[str, bool]:
        """Process a user's answer and ask the next question.

        Returns (response_text, is_session_complete).
        """
        self.conversation.append(Message(role="user", content=user_answer))

        system_prompt = self._build_system_prompt()
        messages = [Message(role="system", content=system_prompt)]
        messages.extend(self.conversation)

        if self.questions_asked >= self.max_questions:
            messages.append(Message(
                role="user",
                content="[System: This is the last question in this session. Wrap up warmly.]"
            ))

        response = self.llm.generate(messages)
        conversational_text, insights, updates = self._extract_insights(response)

        # Record the interview exchange
        last_question = ""
        for msg in reversed(self.conversation):
            if msg.role == "assistant":
                last_question, _, _ = self._extract_insights(msg.content)
                break

        self.profile.record_interview(last_question, user_answer, insights)
        self._apply_profile_updates(insights, updates)

        self.conversation.append(Message(role="assistant", content=response))
        self.questions_asked += 1

        is_complete = self.questions_asked > self.max_questions
        return conversational_text, is_complete

    def build_profile_from_journals(self, journal_chunks: list[str], llm: LLMBackend) -> None:
        """Use LLM to build initial profile from journal text."""
        profile_prompt_path = Path(__file__).parent.parent / "prompts" / "profile_builder.txt"
        template = profile_prompt_path.read_text()

        # Use a sample of journal text (not all - could be huge)
        sample = "\n\n---\n\n".join(journal_chunks[:20])
        prompt = template.format(journal_text=sample)

        messages = [Message(role="user", content=prompt)]
        response = llm.generate(messages)

        # Try to extract YAML from response
        import yaml
        yaml_match = re.search(r"```yaml\s*(.*?)\s*```", response, re.DOTALL)
        if yaml_match:
            try:
                profile_data = yaml.safe_load(yaml_match.group(1))
                if isinstance(profile_data, dict):
                    for key, value in profile_data.items():
                        if key in self.profile.data and value:
                            self.profile.update_field(key, value)
            except yaml.YAMLError:
                pass
