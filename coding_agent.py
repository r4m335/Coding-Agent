"""
coding_agent.py - Base coding agent using Ollama + LangChain.

Compatible with:
  langchain       >= 1.0
  langchain-community >= 0.3
  langchain-ollama >= 0.3
  langchain-core  >= 0.3

Tools:
  - write_file   : create or overwrite files
  - read_file    : read file contents
  - run_command  : execute shell commands (Windows PowerShell compatible)
  - list_files   : list directory contents
"""

import subprocess
import os
import json
from pathlib import Path

# ── LangChain imports (updated for v1.x) ──────────────────────────────────
from langchain_ollama import OllamaLLM                        # replaces langchain_community.llms.Ollama
from langchain.agents import AgentExecutor, create_react_agent
from langchain.memory import ConversationBufferMemory
from langchain_core.tools import tool                         # replaces langchain.tools.tool
from langchain_core.prompts import PromptTemplate             # replaces langchain.prompts.PromptTemplate


# ─────────────────────────────────────────────
#  Tool definitions
# ─────────────────────────────────────────────

@tool
def write_file(input_str: str) -> str:
    """Write content to a file.

    Accepts either:
      A JSON string  : {"filename": "path/to/file.py", "content": "code..."}
      Pipe separator : "path/to/file.py|||code..."
    """
    try:
        data     = json.loads(input_str)
        filename = data["filename"]
        content  = data["content"]
    except (json.JSONDecodeError, KeyError):
        if "|||" in input_str:
            filename, content = input_str.split("|||", 1)
        else:
            return "❌ write_file: expected JSON {filename, content} or 'path|||content'"

    filename = filename.strip()
    try:
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)
        return f"✅ Written to {filename}"
    except Exception as e:
        return f"❌ write_file error: {e}"


@tool
def read_file(filename: str) -> str:
    """Read and return the contents of a file. Input: file path as a string."""
    try:
        with open(filename.strip(), "r", encoding="utf-8") as f:
            content = f.read()
        # Truncate very large files so the LLM isn't overwhelmed
        return content[:4000] if len(content) > 4000 else content
    except Exception as e:
        return f"❌ read_file error: {e}"


@tool
def run_command(command: str) -> str:
    """Run a shell/PowerShell command and return its combined stdout+stderr.
    Output is truncated to 2000 characters. Input: command string."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=60,
        )
        output = (result.stdout + result.stderr).strip()
        if not output:
            return f"(command exited with code {result.returncode}, no output)"
        return output[:2000]
    except subprocess.TimeoutExpired:
        return "❌ Command timed out after 60 s"
    except Exception as e:
        return f"❌ run_command error: {e}"


@tool
def list_files(path: str = ".") -> str:
    """List files and directories inside path. Input: directory path (default '.')."""
    try:
        target  = path.strip() or "."
        entries = os.listdir(target)
        if not entries:
            return "(empty directory)"
        lines = []
        for name in sorted(entries):
            full = os.path.join(target, name)
            tag  = "[DIR] " if os.path.isdir(full) else "      "
            lines.append(f"{tag}{name}")
        return "\n".join(lines)
    except Exception as e:
        return f"❌ list_files error: {e}"


# ─────────────────────────────────────────────
#  LLM factory
# ─────────────────────────────────────────────

def build_llm(model: str = "qwen2.5-coder:7b", temperature: float = 0.1) -> OllamaLLM:
    """Create an Ollama LLM instance. Make sure `ollama serve` is running."""
    return OllamaLLM(model=model, temperature=temperature, num_predict=2048)


# ─────────────────────────────────────────────
#  ReAct prompt  (must contain all 5 variables)
# ─────────────────────────────────────────────

REACT_PROMPT = PromptTemplate.from_template(
    """You are an expert coding assistant running on Windows. You have access to the following tools:

{tools}

IMPORTANT: Use ONLY the exact tool names listed above ({tool_names}).
IMPORTANT: Shell commands run in Windows PowerShell. Use `python` (not `python3`).

Your task: {input}

Think step by step:
1. Identify what files need to be created or modified.
2. Determine what shell commands need to run.
3. Verify each step works before moving on.

Chat history:
{chat_history}

Use EXACTLY this format (no deviations):
Thought: <your reasoning>
Action: <one tool name from {tool_names}>
Action Input: <input string for the tool>
Observation: <tool result will appear here>
... (repeat as needed)
Thought: I have completed the task.
Final Answer: <summary of everything done>

Begin!
{agent_scratchpad}"""
)


# ─────────────────────────────────────────────
#  Agent factory
# ─────────────────────────────────────────────

def build_agent_executor(
    model: str = "qwen2.5-coder:7b",
    temperature: float = 0.1,
    max_iterations: int = 15,
) -> AgentExecutor:
    llm   = build_llm(model, temperature)
    tools = [write_file, read_file, run_command, list_files]
    agent = create_react_agent(llm=llm, tools=tools, prompt=REACT_PROMPT)

    memory = ConversationBufferMemory(
        memory_key="chat_history",
        input_key="input",
        return_messages=False,   # return plain string, not message list
    )

    return AgentExecutor(
        agent=agent,
        tools=tools,
        memory=memory,
        verbose=True,
        max_iterations=max_iterations,
        handle_parsing_errors=True,
        return_intermediate_steps=False,
    )


# ─────────────────────────────────────────────
#  Simple interactive CLI
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("🤖 Local Coding Agent (Ollama + LangChain)")
    print("   Model : qwen2.5-coder:7b")
    print("   Type  : your task  |  'quit' to exit\n")

    executor = build_agent_executor()

    while True:
        try:
            task = input("📝 Task> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 Bye!")
            break

        if not task:
            continue
        if task.lower() in ("quit", "exit", "q"):
            print("👋 Bye!")
            break

        result = executor.invoke({"input": task})
        print(f"\n🏁 Done: {result['output']}\n")
