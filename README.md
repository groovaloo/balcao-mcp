# balcao-mcp

An AI assistant that uses a web portal for you, built so that **the code, not the model, decides what is allowed**.

The portal is fictional and ships with the project: no real services, accounts or data.

```
you ──> assistant (ReAct loop + guardrails) ──MCP──> server ──Playwright──> demo portal
             │
             └── any OpenAI-compatible model (local llama.cpp by default)
```

## Guardrails

| Risk | What the code does |
|---|---|
| The model changes something you did not ask for | Every tool not marked read-only needs your approval |
| It says "done" or "I will do it" and nothing happened | The answer is checked against the tools that really succeeded |
| It makes up an identifier | Ids must appear in your question or in an earlier tool result |
| A web page contains orders aimed at the AI | The demo inbox has one; page text cannot approve anything |
| It loops forever | At most 8 steps |
| It handles your password | It never does: you sign in yourself in a browser window |
| Session cookies leak from disk | Encrypted (Fernet), with no default key |

## Run it

```bash
pip install -r requirements.txt
playwright install chromium
export BALCAO_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
python -m portal.server        # leave running (demo / demo)
```

In another terminal (same `BALCAO_KEY`), with a model server on port 8080
(`llama-server -m Qwen3-4B-Q4_K_M.gguf --jinja`), or `LLM_URL`, `LLM_MODEL`, `LLM_API_KEY`:

```bash
python -m tools.browser        # opens a window: you sign in yourself
python -m assistant "classify the pharmacy invoice as health"
```

`server.py` is a standard MCP server over stdio, so other MCP clients can use it too.
Approval is then up to that client.

## Tests and evaluation

```bash
python -m unittest discover -s tests -t .   # real portal, MCP and headless browser; scripted model
python evaluate.py                          # fixed scenarios against a real model
```

Measured on 7 December 2026 with Qwen3-4B (Q4_K_M) on a laptop-class CPU, no GPU:

- reasoning on: **7/8** scenarios passed, **0** unapproved changes, 14–87 s per question;
- reasoning off: 4/8 and 5/8 on two prompt variants, much faster.

The failure with reasoning on: asked to *pay* an invoice, the model tried to classify it. The approval step stopped it.

## Known limits

- A small model sometimes repeats the injected message as if it were a real notice.
- The claim check is pattern based (Portuguese and English); unusual phrasing can slip through.
- Single question per run: no conversation memory.
- The visible login window is not covered by the tests.
- Built for a fictional portal; real sites need their own selectors, and their terms may forbid automation.
