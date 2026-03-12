"""
web_ui.py - FastAPI + HTML web interface for the coding agent.

Run:
    uvicorn web_ui:app --reload --port 8000
Then open http://localhost:8000
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn

from advanced_coding_agent import CodingAgent

app   = FastAPI(title="Local Coding Agent UI")
agent = CodingAgent()   # indexes project on startup


# ─────────────────────────────────────────────
#  API models
# ─────────────────────────────────────────────

class TaskRequest(BaseModel):
    description: str

class TaskResponse(BaseModel):
    result: str


# ─────────────────────────────────────────────
#  Routes
# ─────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML_PAGE


@app.post("/execute", response_model=TaskResponse)
async def execute_task(task: TaskRequest):
    if not task.description.strip():
        raise HTTPException(status_code=400, detail="Task description cannot be empty.")
    try:
        result = agent.execute(task.description)
        return TaskResponse(result=result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/index", response_model=TaskResponse)
async def reindex():
    """Manually re-index the project directory."""
    try:
        n = agent.memory.index_project()
        return TaskResponse(result=f"Indexed {n} chunks successfully.")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ─────────────────────────────────────────────
#  Embedded HTML (single-file, no extra assets)
# ─────────────────────────────────────────────

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Local Coding Agent</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet" />
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    :root {
      --bg:       #0d1117;
      --surface:  #161b22;
      --border:   #30363d;
      --accent:   #58a6ff;
      --accent2:  #3fb950;
      --text:     #e6edf3;
      --muted:    #8b949e;
      --danger:   #f85149;
      --radius:   12px;
    }

    body {
      background: var(--bg);
      color: var(--text);
      font-family: 'Inter', sans-serif;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 40px 20px;
    }

    header {
      text-align: center;
      margin-bottom: 40px;
    }
    header h1 {
      font-size: 2rem;
      font-weight: 700;
      background: linear-gradient(135deg, var(--accent), #bc8cff);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      margin-bottom: 6px;
    }
    header p { color: var(--muted); font-size: 0.95rem; }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 28px;
      width: 100%;
      max-width: 860px;
      margin-bottom: 24px;
      box-shadow: 0 4px 24px rgba(0,0,0,.4);
    }

    label {
      display: block;
      font-size: 0.85rem;
      font-weight: 600;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: .06em;
      margin-bottom: 8px;
    }

    textarea {
      width: 100%;
      height: 140px;
      background: var(--bg);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 14px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.88rem;
      line-height: 1.6;
      resize: vertical;
      transition: border-color .2s;
    }
    textarea:focus { outline: none; border-color: var(--accent); }

    .btn-group { display: flex; gap: 12px; margin-top: 16px; }

    button {
      padding: 10px 22px;
      border: none;
      border-radius: 8px;
      font-family: 'Inter', sans-serif;
      font-size: 0.9rem;
      font-weight: 600;
      cursor: pointer;
      transition: opacity .2s, transform .1s;
    }
    button:active { transform: scale(.97); }
    button:disabled { opacity: .45; cursor: not-allowed; }

    #btn-run    { background: var(--accent);  color: #0d1117; }
    #btn-index  { background: var(--surface); color: var(--text); border: 1px solid var(--border); }
    #btn-clear  { background: transparent;    color: var(--muted); border: 1px solid var(--border); }

    #status {
      font-size: 0.82rem;
      color: var(--muted);
      margin-top: 12px;
      min-height: 20px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .spinner {
      width: 14px; height: 14px;
      border: 2px solid var(--border);
      border-top-color: var(--accent);
      border-radius: 50%;
      animation: spin .7s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    #output-card { display: none; }
    #output {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 16px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.84rem;
      line-height: 1.7;
      white-space: pre-wrap;
      word-break: break-word;
      max-height: 480px;
      overflow-y: auto;
    }
    #output.error { border-color: var(--danger); color: var(--danger); }
    #output.success { border-color: var(--accent2); }

    .badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 20px;
      font-size: 0.75rem;
      font-weight: 600;
      margin-bottom: 12px;
    }
    .badge.ok  { background: rgba(63,185,80,.15); color: var(--accent2); }
    .badge.err { background: rgba(248,81,73,.15);  color: var(--danger); }

    footer {
      margin-top: auto;
      padding-top: 32px;
      color: var(--muted);
      font-size: 0.78rem;
      text-align: center;
    }
  </style>
</head>
<body>

<header>
  <h1>🤖 Local Coding Agent</h1>
  <p>Powered by Ollama · LangChain · qwen2.5-coder · Runs entirely on your machine</p>
</header>

<div class="card">
  <label for="task-input">Describe your task</label>
  <textarea id="task-input" placeholder="e.g. Create a REST API for a todo app using FastAPI and SQLite…"></textarea>

  <div class="btn-group">
    <button id="btn-run" onclick="runTask()">▶ Execute</button>
    <button id="btn-index" onclick="reindex()">🗃 Re-index Project</button>
    <button id="btn-clear" onclick="clearOutput()">✕ Clear</button>
  </div>
  <div id="status"></div>
</div>

<div class="card" id="output-card">
  <label>Output</label>
  <span id="badge" class="badge"></span>
  <div id="output"></div>
</div>

<footer>Running locally — no data leaves your machine.</footer>

<script>
  const taskInput  = document.getElementById('task-input');
  const statusEl   = document.getElementById('status');
  const outputCard = document.getElementById('output-card');
  const outputEl   = document.getElementById('output');
  const badgeEl    = document.getElementById('badge');
  const btnRun     = document.getElementById('btn-run');

  function setStatus(msg, loading = false) {
    statusEl.innerHTML = loading
      ? `<div class="spinner"></div>${msg}`
      : msg;
  }

  function showOutput(text, isError = false) {
    outputCard.style.display = 'block';
    outputEl.className = isError ? 'error' : 'success';
    badgeEl.className  = `badge ${isError ? 'err' : 'ok'}`;
    badgeEl.textContent = isError ? 'Error' : 'Done';
    outputEl.textContent = text;
    outputEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  async function runTask() {
    const desc = taskInput.value.trim();
    if (!desc) { setStatus('⚠ Please enter a task.'); return; }

    btnRun.disabled = true;
    setStatus('Agent is working… this may take a minute.', true);

    try {
      const res  = await fetch('/execute', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ description: desc }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Unknown error');
      setStatus('✅ Task completed.');
      showOutput(data.result);
    } catch (err) {
      setStatus('❌ ' + err.message);
      showOutput(err.message, true);
    } finally {
      btnRun.disabled = false;
    }
  }

  async function reindex() {
    setStatus('Re-indexing project files…', true);
    try {
      const res  = await fetch('/index', { method: 'POST' });
      const data = await res.json();
      setStatus('✅ ' + data.result);
    } catch (err) {
      setStatus('❌ ' + err.message);
    }
  }

  function clearOutput() {
    outputCard.style.display = 'none';
    outputEl.textContent = '';
    setStatus('');
  }

  // Submit on Ctrl+Enter
  taskInput.addEventListener('keydown', e => {
    if (e.ctrlKey && e.key === 'Enter') runTask();
  });
</script>
</body>
</html>
"""


if __name__ == "__main__":
    uvicorn.run("web_ui:app", host="0.0.0.0", port=8000, reload=True)
