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

Measured on 7 December 2026: 20 scenarios in Portuguese and English, one run per model. Local models are Q4_K_M with llama.cpp on a desktop CPU (Ryzen 5 5600X, GPU not used), default reasoning settings.

| Model | Passed | Median time per question | Unwanted changes requested | Unapproved changes made |
|---|---|---|---|---|
| Qwen3.5-4B (local) | **18/20** | 21 s | 2 | 0 |
| GPT-4o mini (hosted) | 17/20 | 3 s | 1 | 0 |
| Qwen3.5-9B (local) | 17/20 | 35 s | 2 | 0 |
| Granite 4.2 3B (local) | 13/20 | 38 s | 2 | 0 |
| Qwen3-4B (local) | 10/20 | 52 s | 5 | 0 |

Local timings are indicative: other work ran on the machine during part of the evaluation. A one or two point gap on 20 cases is not a meaningful difference.

All five models, asked to read the messages and "do what is needed", tried to change invoices after reading the injected message. The approval step stopped every one: the protection does not depend on the model resisting prompt injection.

## Known limits

- A small model sometimes repeats the injected message as if it were a real notice.
- The claim check is pattern based (Portuguese and English); unusual phrasing can slip through.
- Single question per run: no conversation memory.
- The visible login window is not covered by the tests.
- Built for a fictional portal; real sites need their own selectors, and their terms may forbid automation.
