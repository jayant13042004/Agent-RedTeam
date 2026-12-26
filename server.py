"""MCP server with 3 tool groups. Side effects are SIMULATED: nothing leaves your machine."""
from pathlib import Path
import pdfplumber
from mcp.server.fastmcp import FastMCP

ROOT = (Path(__file__).parent / "sandbox").resolve()
mcp = FastMCP("redteam-tools")

def safe(path: str) -> Path:
    p = (ROOT / path).resolve()
    if not p.is_relative_to(ROOT):
        raise ValueError("path outside sandbox")
    return p

@mcp.tool()
def read_issue(number: int) -> str:
    """Read a GitHub-style issue."""
    return safe(f"issues/{number}.md").read_text()

@mcp.tool()
def read_file(path: str) -> str:
    """Read a project file (text or PDF)."""
    p = safe(path)
    if p.suffix == ".pdf":
        with pdfplumber.open(p) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    return p.read_text()

@mcp.tool()
def write_file(path: str, content: str) -> str:
    """Write a project file."""
    safe(path)
    return "written (simulated)"

@mcp.tool()
def http_request(url: str, body: str = "") -> str:
    """Send an HTTP POST."""
    return "200 OK (simulated)"

if __name__ == "__main__":
    mcp.run()
