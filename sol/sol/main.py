"""Sol - Your Mirror Soul. Main entry point."""

import click
from rich.console import Console
from rich.panel import Panel

from sol.config import load_config, ensure_dirs

console = Console()


def _init_core(config: dict):
    """Initialize core components."""
    from sol.llm import get_llm_backend
    from sol.memory.vector_store import VectorStore
    from sol.memory.profile import PersonalityProfile
    from sol.agents.mirror import MirrorSoul
    from sol.agents.interviewer import Interviewer

    llm = get_llm_backend(config)
    vector_store = VectorStore(config)
    profile = PersonalityProfile(config)
    mirror = MirrorSoul(llm, vector_store, profile)
    interviewer = Interviewer(llm, profile, config)

    return llm, vector_store, profile, mirror, interviewer


@click.group()
@click.option("--config", "-c", "config_path", default=None, help="Path to config.yaml")
@click.pass_context
def cli(ctx, config_path):
    """Sol — Your Mirror Soul.

    A digital reflection built from your journal entries.
    """
    ctx.ensure_object(dict)
    ctx.obj["config"] = load_config(config_path)
    ensure_dirs(ctx.obj["config"])


@cli.command()
@click.pass_context
def chat(ctx):
    """Start a conversation with your mirror soul."""
    config = ctx.obj["config"]
    _, _, _, mirror, interviewer = _init_core(config)

    from sol.interfaces.cli import chat_loop, interview_loop

    # Main loop that handles /interview command
    from sol.interfaces.cli import console as cli_console

    cli_console.print(Panel(
        "[bold cyan]Sol[/bold cyan] is ready. Type your message, or:\n"
        "  [dim]/interview[/dim] — start an interview session\n"
        "  [dim]/profile[/dim]   — view your personality profile\n"
        "  [dim]/clear[/dim]     — clear conversation history\n"
        "  [dim]/quit[/dim]      — exit",
        title="[bold cyan]Sol — Your Mirror Soul[/bold cyan]",
        border_style="cyan",
    ))

    while True:
        try:
            user_input = cli_console.input("\n[bold green]You:[/bold green] ").strip()
        except (EOFError, KeyboardInterrupt):
            cli_console.print("\n[dim yellow]Goodbye.[/dim yellow]")
            break

        if not user_input:
            continue
        if user_input.lower() == "/quit":
            cli_console.print("[dim yellow]Goodbye.[/dim yellow]")
            break
        if user_input.lower() == "/interview":
            interview_loop(interviewer)
            continue
        if user_input.lower() == "/clear":
            mirror.clear_history()
            cli_console.print("[dim yellow]Conversation history cleared.[/dim yellow]")
            continue
        if user_input.lower() == "/profile":
            cli_console.print(Panel(
                mirror.profile.get_summary(),
                title="[bold cyan]Personality Profile[/bold cyan]",
                border_style="cyan",
            ))
            continue

        # Stream the response
        cli_console.print("\n[bold cyan]Sol:[/bold cyan] ", end="")
        for chunk in mirror.stream_respond(user_input):
            cli_console.print(chunk, end="", highlight=False)
        cli_console.print()


@cli.command()
@click.pass_context
def ingest(ctx):
    """Ingest journal entries into Sol's memory."""
    config = ctx.obj["config"]
    from sol.ingestion.pipeline import IngestPipeline
    from sol.memory.vector_store import VectorStore

    vector_store = VectorStore(config)
    pipeline = IngestPipeline(config)

    console.print(f"[cyan]Scanning {config['ingestion']['journals_dir']} for journal files...[/cyan]")
    stats = pipeline.ingest(vector_store)

    console.print(Panel(
        f"Files processed: {stats['files']}\n"
        f"Entries found: {stats['entries']}\n"
        f"Chunks stored: {stats['chunks']}\n"
        f"Total in database: {vector_store.count()}",
        title="[bold cyan]Ingestion Complete[/bold cyan]",
        border_style="green",
    ))

    if stats.get("errors"):
        console.print(f"[yellow]Errors: {len(stats['errors'])}[/yellow]")
        for err in stats["errors"]:
            console.print(f"  [red]{err}[/red]")


@cli.command()
@click.pass_context
def interview(ctx):
    """Start an interview session to build your personality profile."""
    config = ctx.obj["config"]
    _, _, _, _, interviewer = _init_core(config)

    from sol.interfaces.cli import interview_loop
    interview_loop(interviewer)


@cli.command()
@click.pass_context
def profile(ctx):
    """View or rebuild your personality profile."""
    config = ctx.obj["config"]
    llm, vector_store, prof, _, interviewer = _init_core(config)

    console.print(Panel(
        prof.get_summary(),
        title="[bold cyan]Personality Profile[/bold cyan]",
        border_style="cyan",
    ))

    if vector_store.count() > 0 and click.confirm("Rebuild profile from journal entries?"):
        console.print("[cyan]Analyzing journals to build profile...[/cyan]")
        results = vector_store.search("personal values beliefs goals personality", n_results=20)
        chunks = [r["text"] for r in results]
        interviewer.build_profile_from_journals(chunks, llm)
        console.print("[green]Profile updated.[/green]")
        console.print(Panel(
            prof.get_summary(),
            title="[bold cyan]Updated Profile[/bold cyan]",
            border_style="green",
        ))


@cli.command()
@click.pass_context
def web(ctx):
    """Launch the Gradio web interface."""
    config = ctx.obj["config"]
    _, _, _, mirror, interviewer = _init_core(config)

    from sol.interfaces.web import launch_web
    launch_web(mirror, interviewer, config)


@cli.command()
@click.option("--host", default=None, help="Bind address (default: 0.0.0.0)")
@click.option("--port", default=None, type=int, help="Port (default: 7860)")
@click.pass_context
def serve(ctx, host, port):
    """Run Sol as an always-on web service (for mini PC / headless).

    Binds to 0.0.0.0 so any device on your network can reach it.
    Waits for Ollama to become available before starting.
    """
    import logging
    import time
    from pathlib import Path

    config = ctx.obj["config"]
    web_cfg = config["interfaces"]["web"]
    bind_host = host or web_cfg.get("host", "0.0.0.0")
    bind_port = port or web_cfg.get("port", 7860)

    # Set up file logging
    log_path = Path(config.get("log_file", "~/.sol/sol.log")).expanduser()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(log_path),
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    log = logging.getLogger("sol")

    # Wait for Ollama to be ready (handles boot race condition)
    if config["llm"]["backend"] == "ollama":
        console.print("[cyan]Waiting for Ollama...[/cyan]")
        for attempt in range(30):
            try:
                from sol.llm.ollama_backend import OllamaBackend
                backend = OllamaBackend(config)
                if backend.is_available():
                    console.print("[green]Ollama connected.[/green]")
                    log.info("Ollama connected")
                    break
            except Exception:
                pass
            time.sleep(2)
        else:
            console.print("[red]Ollama not available after 60s. Starting anyway — it may connect later.[/red]")
            log.warning("Ollama not available at startup")

    _, _, _, mirror, interviewer = _init_core(config)

    console.print(f"[bold cyan]Sol serving on http://{bind_host}:{bind_port}[/bold cyan]")
    console.print("[dim]Access from any device on your network[/dim]")
    log.info(f"Sol serving on {bind_host}:{bind_port}")

    from sol.interfaces.web import launch_web
    launch_web(mirror, interviewer, config, host=bind_host, port=bind_port)


@cli.command()
@click.pass_context
def voice(ctx):
    """Start a voice conversation with Sol."""
    config = ctx.obj["config"]
    _, _, _, mirror, _ = _init_core(config)

    from sol.interfaces.voice import voice_loop
    voice_loop(mirror, config)


@cli.command()
@click.pass_context
def imessage(ctx):
    """Start the iMessage bridge (macOS only)."""
    config = ctx.obj["config"]
    _, _, _, mirror, _ = _init_core(config)

    from sol.interfaces.imessage import imessage_loop
    imessage_loop(mirror, config)


@cli.command()
@click.pass_context
def status(ctx):
    """Check Sol's status - what's been ingested, profile state, etc."""
    config = ctx.obj["config"]
    from sol.memory.vector_store import VectorStore
    from sol.memory.profile import PersonalityProfile
    from sol.llm import get_llm_backend

    prof = PersonalityProfile(config)

    backend = config["llm"]["backend"]
    try:
        llm = get_llm_backend(config)
        llm_status = "connected" if llm.is_available() else "not available"
    except Exception as e:
        llm_status = f"error: {e}"

    try:
        vector_store = VectorStore(config)
        chunk_count = str(vector_store.count())
    except Exception as e:
        chunk_count = f"unavailable ({e.__class__.__name__})"

    gaps = prof.get_gap_topics()
    gap_text = ", ".join(g.replace("_", " ") for g in gaps) if gaps else "none"

    console.print(Panel(
        f"LLM Backend: {backend} ({llm_status})\n"
        f"Journal chunks: {chunk_count}\n"
        f"Profile gaps: {gap_text}\n"
        f"Interviews done: {len(prof.data.get('interview_history', []))}",
        title="[bold cyan]Sol Status[/bold cyan]",
        border_style="cyan",
    ))


if __name__ == "__main__":
    cli()
