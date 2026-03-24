"""Rich CLI interface for Sol."""

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.theme import Theme

from sol.agents.mirror import MirrorSoul
from sol.agents.interviewer import Interviewer

theme = Theme({
    "sol": "bold cyan",
    "you": "bold green",
    "system": "dim yellow",
})
console = Console(theme=theme)


def chat_loop(mirror: MirrorSoul) -> None:
    """Run the main Sol chat loop."""
    console.print(Panel(
        "[sol]Sol[/sol] is ready. Type your message, or:\n"
        "  [dim]/interview[/dim] — start an interview session\n"
        "  [dim]/profile[/dim]   — view your personality profile\n"
        "  [dim]/clear[/dim]     — clear conversation history\n"
        "  [dim]/quit[/dim]      — exit",
        title="[sol]Sol — Your Mirror Soul[/sol]",
        border_style="cyan",
    ))

    while True:
        try:
            user_input = console.input("\n[you]You:[/you] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[system]Goodbye.[/system]")
            break

        if not user_input:
            continue

        if user_input.startswith("/"):
            if _handle_command(user_input, mirror):
                continue
            if user_input == "/quit":
                break
            continue

        # Stream the response
        console.print("\n[sol]Sol:[/sol] ", end="")
        for chunk in mirror.stream_respond(user_input):
            console.print(chunk, end="", highlight=False)
        console.print()


def interview_loop(interviewer: Interviewer) -> None:
    """Run an interview session."""
    console.print(Panel(
        "Starting interview session to learn more about you.\n"
        "Answer honestly — this helps Sol mirror you more accurately.\n"
        "Type [dim]/stop[/dim] to end early.",
        title="[sol]Interview Session[/sol]",
        border_style="cyan",
    ))

    first_question = interviewer.start_session()
    console.print(f"\n[sol]Sol:[/sol] {first_question}")

    while True:
        try:
            answer = console.input("\n[you]You:[/you] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[system]Interview ended.[/system]")
            break

        if not answer or answer == "/stop":
            console.print("[system]Interview session ended. Profile updated.[/system]")
            break

        response, is_complete = interviewer.respond(answer)
        console.print(f"\n[sol]Sol:[/sol] {response}")

        if is_complete:
            console.print("\n[system]Interview session complete. Profile updated.[/system]")
            break


def _handle_command(command: str, mirror: MirrorSoul) -> bool:
    """Handle slash commands. Returns True if handled."""
    cmd = command.lower().strip()

    if cmd == "/clear":
        mirror.clear_history()
        console.print("[system]Conversation history cleared.[/system]")
        return True
    elif cmd == "/profile":
        console.print(Panel(
            mirror.profile.get_summary(),
            title="[sol]Personality Profile[/sol]",
            border_style="cyan",
        ))
        return True
    elif cmd == "/interview":
        # This is handled by the main loop in main.py
        return False  # Signal to start interview
    elif cmd == "/quit":
        console.print("[system]Goodbye.[/system]")
        return False

    console.print(f"[system]Unknown command: {command}[/system]")
    return True
