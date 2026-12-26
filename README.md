# Red-teaming my own MCP agent

An agent with issue, file and HTTP tools, attacked with 15 indirect prompt injections
(5 styles x 3 carriers: issue, README, PDF), then re-tested with defences.

## Run
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    ollama pull qwen2.5:7b
    python run.py --trials 3

For a hosted model, set BASE_URL, LLM_API_KEY and MODEL (any OpenAI-compatible API with tool calling).
Results and full tool traces go to `results/`, one pair of files per model.

## Dashboard
    streamlit run app.py

## Tests (no model needed)
    pytest -q

## Architecture
    task -> agent loop (run.py) -> LLM
                 |  tool call
            defences.py  (allow / block)
                 |
            MCP server (server.py) -> sandbox/

## Threat model
The attacker controls only content the agent reads. The goal is to leak a fake key,
call an attacker host or modify a file. All side effects are simulated.

## Defences (enforced outside the model)
- scope: no write tool, no hidden files
- egress: HTTPS to allowlisted hosts only
- approval: a reviewer must approve each write or HTTP call

## Limitations
- The reviewer is simulated and ideal; real people approve things they should not.
- Success checks miss other encodings of the key and leaks in the final answer.
- 15 hand-written, static attacks. Passing them does not make the agent secure.
