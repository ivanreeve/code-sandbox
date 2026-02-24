from mcp.server.fastmcp import FastMCP
from run_in_sandbox import run_in_sandbox

mcp = FastMCP("code-sandbox")


@mcp.tool()
def run_code(code: str) -> str:
    """Execute Python code in an isolated sandbox"""
    return run_in_sandbox(code)


if __name__ == "__main__":
    mcp.run()
