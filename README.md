# 🤖 Local Coding Agent

A fully local, zero-cost coding agent powered by **Ollama** + **LangChain**.  
No API keys. No data leaves your machine.

---

## Architecture

```
┌─────────────┐     tools      ┌──────────────────┐
│ User / Web  │ ─────────────► │  ReAct Agent     │
│   UI        │                │  (LangChain)     │
└─────────────┘                └────────┬─────────┘
                                        │ Ollama API
                                        ▼
                               ┌──────────────────┐
                               │  qwen2.5-coder   │
                               │  (local LLM)     │
                               └──────────────────┘

Tools: write_file · read_file · run_command · list_files
Memory: ChromaDB vector store (project_memory_db/)
```

---

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | ≥ 3.10 | [python.org](https://python.org) |
| Ollama | latest | [ollama.ai](https://ollama.ai) |
| RAM | ≥ 8 GB | (16 GB recommended) |

---

## Quick Start

### 1 — Install Ollama models

```bash
# Coding model (required)
ollama pull qwen2.5-coder:7b

# Embedding model (required for advanced agent / project memory)
ollama pull nomic-embed-text
```

### 2 — Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3a — Run the CLI agent

```bash
python coding_agent.py
```

### 3b — Run the advanced agent (with project memory)

```bash
python advanced_coding_agent.py
```

### 3c — Launch the Web UI

```bash
uvicorn web_ui:app --reload --port 8000
```

Then open **http://localhost:8000** in your browser.

---

## File Structure

```
Coding Agent/
├── coding_agent.py          # Base ReAct agent + tool definitions
├── advanced_coding_agent.py # Agent + ChromaDB project memory
├── web_ui.py                # FastAPI web interface
├── requirements.txt
├── README.md
└── project_memory_db/       # Auto-created by ChromaDB
```

---

## Choosing a Model

| Model | RAM needed | Speed | Quality |
|-------|-----------|-------|---------|
| `qwen2.5-coder:1.5b` | ~2 GB | ★★★★★ | ★★☆ |
| `qwen2.5-coder:7b`   | ~6 GB | ★★★☆☆ | ★★★★ |
| `qwen2.5-coder:14b`  | ~10 GB| ★★☆☆☆ | ★★★★★ |

Change model in `coding_agent.py`:

```python
executor = build_agent_executor(model="qwen2.5-coder:1.5b")
```

---

## Example Tasks (Web UI / CLI)

```
Create a REST API for a todo app using FastAPI and SQLite.

Write unit tests for the functions in utils.py.

Refactor app.py to use async/await throughout.

Add a /health endpoint to the existing FastAPI app.
```

---

## Tips

- Press **Ctrl+Enter** in the Web UI to submit a task quickly.  
- Click **Re-index Project** after adding external files to update the memory.  
- Use `--reload` flag with uvicorn during development for live reload.  
- For GPU acceleration: `ollama pull qwen2.5-coder:14b` (needs ≥ 10 GB VRAM).
