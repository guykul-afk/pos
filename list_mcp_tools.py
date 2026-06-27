import asyncio
from mcp_client import NotebookLMMCPClient

async def list_tools():
    client = NotebookLMMCPClient()
    try:
        await client.start()
        if client.session:
            # list_tools is a standard MCP client session method
            tools = await client.session.list_tools()
            print("Available Tools in NotebookLM MCP Server:")
            for tool in tools.tools:
                print(f"- {tool.name}: {tool.description}")
                print(f"  Input Schema: {tool.inputSchema}")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        await client.stop()

if __name__ == "__main__":
    asyncio.run(list_tools())
