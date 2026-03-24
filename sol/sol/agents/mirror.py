"""Mirror Soul - the core Sol agent that speaks as you."""

from pathlib import Path

from sol.llm.base import LLMBackend, Message
from sol.memory.vector_store import VectorStore
from sol.memory.profile import PersonalityProfile


PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "mirror_system.txt"


class MirrorSoul:
    """The mirror soul agent - responds as the user would."""

    def __init__(self, llm: LLMBackend, vector_store: VectorStore, profile: PersonalityProfile):
        self.llm = llm
        self.vector_store = vector_store
        self.profile = profile
        self.conversation_history: list[Message] = []
        self._system_template = PROMPT_PATH.read_text()

    def _build_system_prompt(self, query: str) -> str:
        """Build the system prompt with profile and relevant journal context."""
        # Retrieve relevant journal entries
        journal_context = "No journal entries ingested yet."
        if self.vector_store.count() > 0:
            results = self.vector_store.search(query, n_results=8)
            if results:
                entries = []
                for i, r in enumerate(results, 1):
                    date_str = r["metadata"].get("date", "undated")
                    entries.append(f"[{date_str}] {r['text']}")
                journal_context = "\n\n---\n\n".join(entries)

        return self._system_template.format(
            profile_summary=self.profile.get_summary(),
            journal_context=journal_context,
        )

    def respond(self, user_input: str) -> str:
        """Generate a response as the mirror soul."""
        system_prompt = self._build_system_prompt(user_input)

        messages = [Message(role="system", content=system_prompt)]
        # Include recent conversation for continuity (last 20 messages)
        messages.extend(self.conversation_history[-20:])
        messages.append(Message(role="user", content=user_input))

        response = self.llm.generate(messages)

        # Track conversation
        self.conversation_history.append(Message(role="user", content=user_input))
        self.conversation_history.append(Message(role="assistant", content=response))

        return response

    def stream_respond(self, user_input: str):
        """Stream a response token by token."""
        system_prompt = self._build_system_prompt(user_input)

        messages = [Message(role="system", content=system_prompt)]
        messages.extend(self.conversation_history[-20:])
        messages.append(Message(role="user", content=user_input))

        full_response = []
        for chunk in self.llm.stream(messages):
            full_response.append(chunk)
            yield chunk

        self.conversation_history.append(Message(role="user", content=user_input))
        self.conversation_history.append(Message(role="assistant", content="".join(full_response)))

    def clear_history(self) -> None:
        """Reset conversation history."""
        self.conversation_history.clear()
