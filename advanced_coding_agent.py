"""
advanced_coding_agent.py - Coding agent with vector-based project memory.

Compatible with:
  langchain-ollama >= 0.3   (replaces langchain_community Ollama classes)
  langchain-chroma >= 0.2   (replaces langchain_community Chroma, works with chromadb 1.x)
  chromadb        >= 1.0

Indexes all source files in the project directory into ChromaDB so the agent
can retrieve semantically relevant context before executing a task.

REQUIREMENT: `nomic-embed-text` must be pulled in Ollama:
    ollama pull nomic-embed-text
"""

import hashlib
import os

from langchain_ollama import OllamaLLM, OllamaEmbeddings   # replaces langchain_community versions
from langchain_chroma import Chroma                         # replaces langchain_community.vectorstores.Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter

from coding_agent import build_agent_executor


# ─────────────────────────────────────────────
#  Constants
# ─────────────────────────────────────────────

CODE_EXTENSIONS = {".py", ".js", ".ts", ".html", ".css", ".json", ".md", ".yaml", ".toml"}

SKIP_DIRS = {
    ".git", ".venv", "venv", "env", "__pycache__",
    "node_modules", "project_memory_db", ".mypy_cache",
}


# ─────────────────────────────────────────────
#  Project memory
# ─────────────────────────────────────────────

class ProjectMemory:
    """Indexes source files into ChromaDB for semantic retrieval."""

    def __init__(
        self,
        project_path: str = ".",
        db_path: str = "./project_memory_db",
        embed_model: str = "nomic-embed-text",
    ):
        self.project_path = project_path
        self.embeddings   = OllamaEmbeddings(model=embed_model)
        self.vectorstore  = Chroma(
            collection_name="project_memory",
            embedding_function=self.embeddings,
            persist_directory=db_path,
        )
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, chunk_overlap=200
        )

    # ------------------------------------------------------------------
    def index_project(self) -> int:
        """Walk project, chunk every source file, upsert into ChromaDB.
        Returns total chunks stored."""
        chunks_added = 0

        for root, dirs, files in os.walk(self.project_path):
            # Prune directories we never want to index
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]

            for filename in files:
                if not any(filename.endswith(ext) for ext in CODE_EXTENSIONS):
                    continue

                filepath = os.path.join(root, filename)
                try:
                    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                except OSError:
                    continue

                chunks = self.splitter.split_text(content)
                for i, chunk in enumerate(chunks):
                    doc_id = hashlib.md5(f"{filepath}:{i}".encode()).hexdigest()
                    self.vectorstore.add_texts(
                        texts=[chunk],
                        metadatas=[{"file": filepath, "chunk": i}],
                        ids=[doc_id],
                    )
                    chunks_added += 1

        return chunks_added

    # ------------------------------------------------------------------
    def query(self, question: str, k: int = 5) -> str:
        """Return the top-k most relevant code snippets as formatted text."""
        try:
            docs = self.vectorstore.similarity_search(question, k=k)
        except Exception:
            return "(no relevant context found — run index_project first)"

        if not docs:
            return "(no relevant context found)"

        return "\n\n".join(
            f"[{doc.metadata.get('file', '?')}]\n{doc.page_content}"
            for doc in docs
        )


# ─────────────────────────────────────────────
#  High-level agent
# ─────────────────────────────────────────────

class CodingAgent:
    """Wraps ProjectMemory + ReAct executor for context-aware task execution."""

    def __init__(
        self,
        project_path: str = ".",
        model: str = "qwen2.5-coder:7b",
        db_path: str = "./project_memory_db",
        auto_index: bool = True,
    ):
        self.llm      = OllamaLLM(model=model, temperature=0.1, num_predict=2048)
        self.memory   = ProjectMemory(project_path=project_path, db_path=db_path)
        self.executor = build_agent_executor(model=model)

        if auto_index:
            print("🗃  Indexing project files…")
            n = self.memory.index_project()
            print(f"   → {n} chunks indexed from '{project_path}'")

    # ------------------------------------------------------------------
    def plan(self, description: str) -> str:
        """Ask the LLM to write a brief implementation plan."""
        prompt = (
            "You are planning a coding task. Be brief and specific.\n\n"
            f"Task: {description}\n\n"
            "Write a numbered implementation plan covering:\n"
            "1. Files to create or modify\n"
            "2. External dependencies (if any)\n"
            "3. Key functions / classes needed\n"
            "4. How to verify it works\n\n"
            "Plan:"
        )
        return self.llm.invoke(prompt)

    # ------------------------------------------------------------------
    def execute(self, task: str) -> str:
        """Execute a task with retrieved project context + LLM-generated plan."""
        context = self.memory.query(task)
        plan    = self.plan(task)

        print(f"\n📋 Implementation Plan:\n{plan}\n{'─'*50}\n")

        enriched = (
            f"=== Relevant existing code ===\n{context}\n\n"
            f"=== Implementation plan ===\n{plan}\n\n"
            f"=== Task ===\n{task}\n\n"
            "Follow the plan step by step. "
            "Use PowerShell-compatible commands (use `python`, not `python3`). "
            "Verify each step before proceeding."
        )

        result = self.executor.invoke({"input": enriched})

        # Re-index after changes so next call has fresh context
        self.memory.index_project()

        return result["output"]


# ─────────────────────────────────────────────
#  CLI demo
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("🤖 Advanced Coding Agent (with project memory)")
    print("   Embedding model : nomic-embed-text")
    print("   Coding model    : qwen2.5-coder:7b\n")

    agent = CodingAgent(project_path=".")

    result = agent.execute(
        """
        Create a simple REST API for a todo application using FastAPI:
        - Use an in-memory list (no database needed for now)
        - Endpoints: GET /todos, POST /todos, DELETE /todos/{id}
        - Each todo has: id (int), title (str), completed (bool)
        - Save as todo_api.py
        - Create todo_requirements.txt with: fastapi, uvicorn
        - Do NOT start the server
        """
    )
    print(f"\n🏁 Result: {result}")
