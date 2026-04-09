"""Gradio web interface for Sol."""

from sol.agents.mirror import MirrorSoul
from sol.agents.interviewer import Interviewer


def launch_web(
    mirror: MirrorSoul,
    interviewer: Interviewer,
    config: dict,
    host: str | None = None,
    port: int | None = None,
) -> None:
    """Launch the Gradio web interface."""
    try:
        import gradio as gr
    except ImportError:
        raise ImportError("Web interface requires gradio. Install with: pip install 'sol[web]'")

    web_cfg = config["interfaces"]["web"]
    server_host = host or web_cfg.get("host", "127.0.0.1")
    server_port = port or web_cfg.get("port", 7860)

    def chat_fn(message: str, history: list) -> str:
        return mirror.respond(message)

    def interview_fn(message: str, history: list) -> str:
        if not history:
            return interviewer.start_session()
        response, _ = interviewer.respond(message)
        return response

    def get_profile() -> str:
        return mirror.profile.get_summary()

    with gr.Blocks(title="Sol — Your Mirror Soul", theme=gr.themes.Soft()) as app:
        gr.Markdown("# Sol — Your Mirror Soul")
        gr.Markdown("*A digital reflection built from your journal entries*")

        with gr.Tabs():
            with gr.Tab("Chat with Sol"):
                gr.ChatInterface(
                    fn=chat_fn,
                    chatbot=gr.Chatbot(height=500, label="Sol"),
                    textbox=gr.Textbox(placeholder="Talk to your mirror soul...", label="You"),
                )

            with gr.Tab("Interview"):
                gr.Markdown("Help Sol understand you better by answering a few questions.")
                gr.ChatInterface(
                    fn=interview_fn,
                    chatbot=gr.Chatbot(height=500, label="Interview"),
                    textbox=gr.Textbox(placeholder="Your answer...", label="You"),
                )

            with gr.Tab("Profile"):
                gr.Markdown("## Your Personality Profile")
                profile_display = gr.Textbox(
                    value=get_profile,
                    label="Current Profile",
                    lines=20,
                    interactive=False,
                )
                gr.Button("Refresh").click(fn=get_profile, outputs=profile_display)

    app.launch(
        server_name=server_host,
        server_port=server_port,
        share=web_cfg.get("share", False),
    )
