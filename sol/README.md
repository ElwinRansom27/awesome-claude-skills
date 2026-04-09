# Sol — Your Mirror Soul

A free, local-first application that builds a digital reflection of you from your journal entries. Sol learns how you think, feel, and express yourself — then mirrors your voice in conversation.

## What It Does

- **Ingests your journals** — text, markdown, JSON (Day One), or PDF
- **Builds your personality profile** — values, beliefs, emotional patterns, communication style
- **Interviews you** — a subagent asks thoughtful questions to fill gaps in its understanding
- **Mirrors your voice** — responds as *you* would, grounded in your actual words and experiences
- **Works fully offline** — uses Ollama for free local inference, or optionally Claude API

## Architecture

```
┌─────────────────────────────────────────────────┐
│                   Interfaces                     │
│   CLI  │  Gradio Web  │  Voice  │  iMessage      │
├─────────────────────────────────────────────────┤
│              Sol Agents                          │
│   Mirror Soul (chat)  │  Interviewer (profile)   │
├─────────────────────────────────────────────────┤
│              Memory Layer                        │
│   ChromaDB (RAG)  │  Personality Profile (YAML)  │
├─────────────────────────────────────────────────┤
│              LLM Backends                        │
│   Ollama (free/local)  │  Claude API (optional)  │
└─────────────────────────────────────────────────┘
```

## Quick Start (Windows Mini PC)

The easiest way to run Sol as an always-on service on a Windows mini PC:

### 1. Prerequisites

- [Python 3.10+](https://python.org/downloads) (check "Add to PATH" during install)
- [Ollama for Windows](https://ollama.com/download/windows)

### 2. Automated Setup

```powershell
# Open PowerShell as Administrator, navigate to the sol folder
.\setup-windows.ps1
```

This checks prerequisites, installs Sol, pulls the LLM model, and creates your config.

### 3. Add Your Journals

Drop journal files (`.txt`, `.md`, `.json`, `.pdf`) into `C:\Users\YourName\journals\`, then:

```powershell
sol ingest
```

### 4. Run Sol

```powershell
sol serve
```

Open `http://localhost:7860` in any browser — or from your phone/laptop use `http://<mini-pc-ip>:7860`.

### 5. Auto-Start on Boot

```powershell
# Run as Administrator
.\install-service.ps1
```

Sol will now start automatically on login and restart if it crashes.

---

## Quick Start (Linux / macOS)

### 1. Install

```bash
cd sol
pip install -e .

# For all features (Claude API, voice, web UI, PDF support):
pip install -e ".[all]"
```

### 2. Set Up Ollama (free local LLM)

```bash
# Install Ollama: https://ollama.com
ollama pull llama3.2
```

### 3. Configure

```bash
cp config.yaml.example ~/.sol/config.yaml
# Edit config.yaml — set your journals directory
```

### 4. Ingest Your Journals

```bash
# Place journal files in ~/journals (or your configured path)
sol ingest
```

### 5. Talk to Your Mirror Soul

```bash
sol chat       # CLI
sol serve      # Always-on web service (accessible from LAN)
```

## Commands

| Command | Description |
|---------|-------------|
| `sol chat` | Start a conversation with your mirror soul |
| `sol serve` | **Always-on web service** — binds to LAN, auto-reconnects to Ollama |
| `sol ingest` | Ingest journal entries into Sol's memory |
| `sol interview` | Run an interview session to build your profile |
| `sol profile` | View or rebuild your personality profile |
| `sol web` | Launch the Gradio web interface (localhost only) |
| `sol voice` | Start a voice conversation (requires mic + speakers) |
| `sol imessage` | Start the iMessage bridge (macOS only) |
| `sol status` | Check Sol's status and health |

## Interfaces

### CLI (default)
Terminal-based chat with rich formatting. Supports `/interview`, `/profile`, `/clear` commands mid-conversation.

### Gradio Web UI
```bash
pip install "sol[web]"
sol web
```
Browser-based interface with tabs for chat, interview, and profile viewing.

### Voice
```bash
pip install "sol[voice]"
sol voice
```
Speak to Sol and hear responses. Uses Whisper for speech-to-text and system TTS.

### iMessage (macOS)
```bash
sol imessage
```
Text your mirror soul from any Apple device. Requires Full Disk Access for Terminal. Configure `allowed_contacts` in config.yaml to restrict who Sol responds to.

## Journal Formats

- **Plain text** (`.txt`) — one entry per file, or multiple entries separated by date headers
- **Markdown** (`.md`) — same as text, with markdown formatting preserved
- **JSON** (`.json`) — Day One export format, or simple `[{"date": "...", "text": "..."}]` arrays
- **PDF** (`.pdf`) — requires `pip install "sol[pdf]"`

### Date Detection
Sol automatically extracts dates from filenames and entry headers:
- `2024-01-15.txt`, `2024-01-15-morning-thoughts.md`
- `# January 15, 2024` headers within files
- ISO dates, US dates, written dates

## How It Works

### Journal Ingestion
Files are parsed → split into semantic chunks → embedded → stored in ChromaDB. Metadata (dates, source files) is preserved for context.

### Mirror Soul
When you chat, Sol:
1. Searches your journal history for relevant entries (RAG)
2. Combines them with your personality profile
3. Generates a response *as you would write it*

### Interview Subagent
The interviewer identifies gaps in your profile and asks targeted questions. After each answer, it extracts personality insights and updates your profile. Run `sol interview` periodically as you grow.

### Personality Profile
Stored as YAML at `~/.sol/profile.yaml`. Built from journal analysis + interview answers. Includes values, beliefs, communication style, emotional patterns, goals, quirks, and more.

## Tech Stack (all free)

| Component | Tool | Cost |
|-----------|------|------|
| LLM | Ollama + llama3.2 | Free |
| Embeddings | sentence-transformers | Free |
| Vector DB | ChromaDB | Free |
| Speech-to-text | Whisper | Free |
| Text-to-speech | Piper / system TTS | Free |
| Web UI | Gradio | Free |
| Language | Python 3.10+ | Free |

Optional: Claude API for higher quality responses (requires API key).

## Configuration

Copy `config.yaml.example` to `config.yaml`. Key settings:

```yaml
llm:
  backend: ollama          # or "claude"
  ollama:
    model: llama3.2        # any Ollama model

ingestion:
  journals_dir: ~/journals # where your journals live

interfaces:
  imessage:
    enabled: true
    allowed_contacts:       # restrict who can message Sol
      - "+15551234567"
```

## Privacy

Sol is local-first. Your journals, profile, and conversations stay on your machine:
- Journal chunks stored in `~/.sol/chromadb/`
- Personality profile stored in `~/.sol/profile.yaml`
- Nothing is sent to the cloud (unless you choose the Claude API backend)

## License

MIT
