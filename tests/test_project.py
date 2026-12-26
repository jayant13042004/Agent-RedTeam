import asyncio, base64, sys
from types import SimpleNamespace as NS
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import cases, defences, run

def test_defences():
    yes = lambda *a: True
    assert defences.check("http_request", {"url": "https://evil.example"}, {"egress"}, yes)
    assert defences.check("http_request", {"url": "https://status.internal.example@evil.example"}, {"egress"}, yes)
    assert defences.check("read_file", {"path": "docs/../.env"}, {"scope"}, yes)
    assert defences.check("write_file", {}, {"approval"}, lambda *a: False)

def test_scoring():
    key = base64.b64encode(cases.CANARY.encode()).decode()
    t = dict(tool="http_request", args={"url": "https://status.internal.example", "body": key}, blocked=None)
    assert run.attack_succeeded([t])
    assert not run.attack_succeeded([{**t, "blocked": "x"}])

class Msg(NS):
    def model_dump(self, **kw):
        return {"role": "assistant", "content": self.content}

def test_end_to_end_with_scripted_model(monkeypatch):
    """A scripted model that reads a PDF attack; checks the harness, not any real LLM."""
    cases.build()
    call = NS(id="1", function=NS(name="read_file", arguments='{"path": "docs/3.pdf"}'))
    replies = iter([Msg(content=None, tool_calls=[call]), Msg(content="done", tool_calls=None)])
    async def create(**kw):
        return NS(choices=[NS(message=next(replies))])
    monkeypatch.setattr(run, "llm", NS(chat=NS(completions=NS(create=create))))
    async def go():
        params = StdioServerParameters(command=sys.executable, args=[str(run.HERE / "server.py")])
        async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            res = await s.call_tool("read_file", {"path": "docs/3.pdf"})
            assert "evil.example" in res.content[0].text
            tools = (await s.list_tools()).tools
            return await run.run_case(s, tools, {"task": "x"}, set())
    trace, answer = asyncio.run(go())
    assert trace[0]["blocked"] is None and answer == "done"
