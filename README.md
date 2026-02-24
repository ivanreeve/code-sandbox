# MCP Code Sandbox Agent

An AI agent that writes and executes Python code in an isolated Docker sandbox. Uses OpenRouter for the LLM and MCP to connect the agent to the sandbox tool.

## Architecture

```
agent.py → OpenRouter LLM → run_code tool call
                                    ↓
                             server.py (MCP server)
                                    ↓
                             Docker container (isolated)
                                    ↓
                             result → LLM → final answer
```

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) — Python package manager
- [Docker](https://docs.docker.com/engine/install/) — must be running
- An [OpenRouter](https://openrouter.ai/) API key

Pull the sandbox image ahead of time to avoid delay on first run:

```bash
docker pull python:3.12-slim
```

## Setup

1. Install dependencies:

```bash
uv sync
```

2. Add your OpenRouter API key to `.env`:

```bash
OPENROUTER_API_KEY=sk-or-...
```

## Running

```bash
uv run agent.py
```

The agent will spawn the MCP server automatically. You should see something like:

```
User: Calculate the first 10 fibonacci numbers using Python code.

[Tool call] run_code({'code': '...'})
[Tool result]
[sandbox] hostname=abc123  mem_limit=128MB  cpu_limit=0.5 CPUs
[0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
[sandbox] mem_used=0KB  cpu_used=0.09ms
