"""Local ADK client smoke test, without model credentials."""
import asyncio
import sys
import tempfile
from pathlib import Path

from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]


def toolset(workspace):
    return McpToolset(connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[str(ROOT / "server.py"), "--compat", "legacy", "--workspace", str(workspace)],
            cwd=str(ROOT),
        ), timeout=180))


async def main():
    with tempfile.TemporaryDirectory() as directory:
        client = toolset(directory)
        try:
            tools = {tool.name: tool for tool in await client.get_tools()}
            print(sorted(tools))
            result = await tools["health_check"].run_async(args={}, tool_context=None)
            if hasattr(result, "model_dump"):
                result = result.model_dump(by_alias=True)
            assert len(tools) == 10 and not result["isError"]
            print(result["structuredContent"]["capabilities"])
        finally:
            await client.close()


if __name__ == "__main__":
    asyncio.run(main())
