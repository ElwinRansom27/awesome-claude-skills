"""Personality profile - Sol's evolving model of you."""

from pathlib import Path

import yaml


DEFAULT_PROFILE = {
    "name": "",
    "summary": "Not yet built. Run an interview session or ingest journals to start building your profile.",
    "values": [],
    "beliefs": [],
    "emotional_patterns": [],
    "communication_style": {
        "tone": "",
        "vocabulary_level": "",
        "sentence_style": "",
        "humor_type": "",
        "typical_greetings": [],
    },
    "relationships": [],
    "goals": [],
    "fears": [],
    "interests": [],
    "daily_patterns": [],
    "decision_style": "",
    "worldview": "",
    "quirks": [],
    "interview_history": [],
}


class PersonalityProfile:
    """Manages the evolving personality profile built from journals and interviews."""

    def __init__(self, config: dict):
        self.path = Path(config["profile"]["path"]).expanduser()
        self.data = self._load()

    def _load(self) -> dict:
        """Load profile from disk or create default."""
        if self.path.exists():
            with open(self.path) as f:
                return yaml.safe_load(f) or DEFAULT_PROFILE.copy()
        return DEFAULT_PROFILE.copy()

    def save(self) -> None:
        """Persist profile to disk."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w") as f:
            yaml.dump(self.data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

    def update_field(self, field: str, value) -> None:
        """Update a specific field in the profile."""
        self.data[field] = value
        self.save()

    def append_to_field(self, field: str, item) -> None:
        """Append an item to a list field."""
        if field not in self.data:
            self.data[field] = []
        if isinstance(self.data[field], list) and item not in self.data[field]:
            self.data[field].append(item)
            self.save()

    def record_interview(self, question: str, answer: str, insights: list[str]) -> None:
        """Record an interview Q&A and any insights extracted."""
        self.data.setdefault("interview_history", [])
        self.data["interview_history"].append({
            "question": question,
            "answer": answer,
            "insights": insights,
        })
        self.save()

    def get_summary(self) -> str:
        """Get a text summary of the profile for use in prompts."""
        parts = []
        if name := self.data.get("name"):
            parts.append(f"Name: {name}")
        if summary := self.data.get("summary"):
            parts.append(f"Summary: {summary}")
        if values := self.data.get("values"):
            parts.append(f"Core values: {', '.join(values)}")
        if beliefs := self.data.get("beliefs"):
            parts.append(f"Key beliefs: {', '.join(beliefs)}")
        if patterns := self.data.get("emotional_patterns"):
            parts.append(f"Emotional patterns: {', '.join(patterns)}")
        if style := self.data.get("communication_style", {}):
            style_parts = []
            if tone := style.get("tone"):
                style_parts.append(f"tone is {tone}")
            if humor := style.get("humor_type"):
                style_parts.append(f"humor is {humor}")
            if sent := style.get("sentence_style"):
                style_parts.append(f"writes in {sent}")
            if style_parts:
                parts.append(f"Communication style: {'; '.join(style_parts)}")
        if interests := self.data.get("interests"):
            parts.append(f"Interests: {', '.join(interests)}")
        if goals := self.data.get("goals"):
            parts.append(f"Goals: {', '.join(goals)}")
        if worldview := self.data.get("worldview"):
            parts.append(f"Worldview: {worldview}")
        if quirks := self.data.get("quirks"):
            parts.append(f"Quirks: {', '.join(quirks)}")
        if decision := self.data.get("decision_style"):
            parts.append(f"Decision-making style: {decision}")

        return "\n".join(parts) if parts else "Profile is empty. Start an interview or ingest journals."

    def get_gap_topics(self) -> list[str]:
        """Identify topics with missing or thin data, for the interviewer."""
        gaps = []
        if not self.data.get("values"):
            gaps.append("values_and_beliefs")
        if not self.data.get("emotional_patterns"):
            gaps.append("emotional_patterns")
        if not self.data.get("communication_style", {}).get("tone"):
            gaps.append("communication_style")
        if not self.data.get("relationships"):
            gaps.append("relationships")
        if not self.data.get("goals"):
            gaps.append("goals_and_aspirations")
        if not self.data.get("interests"):
            gaps.append("humor_and_interests")
        if not self.data.get("decision_style"):
            gaps.append("decision_making")
        if not self.data.get("worldview"):
            gaps.append("worldview")
        if not self.data.get("fears"):
            gaps.append("fears_and_vulnerabilities")
        return gaps
