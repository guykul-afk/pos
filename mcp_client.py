import asyncio
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from loguru import logger

# Ensure logs are formatted nicely
logger.remove()
logger.add(sys.stderr, format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | {message}", level="INFO")

class NotebookLMMCPClient:
    """Python Client to interact with the NotebookLM MCP Server"""
    
    def __init__(self, config_path: str = "notebooklm-config.json"):
        self.config_path = str(Path(config_path).absolute())
        self.session: Optional[ClientSession] = None
        self._client_context = None
        
        # Resolve python executable in venv
        if os.name == "nt":
            self.python_exe = str(Path("venv/Scripts/python.exe").absolute())
        else:
            self.python_exe = str(Path("venv/bin/python").absolute())
            
    async def start(self) -> None:
        """Start the MCP server sub-process and initialize connection"""
        logger.info("Starting NotebookLM MCP server process...")
        
        server_params = StdioServerParameters(
            command=self.python_exe,
            args=["-m", "notebooklm_mcp.server", self.config_path],
            env=os.environ.copy()
        )
        
        # Store context manager to keep stdio active
        self._client_context = stdio_client(server_params)
        read, write = await self._client_context.__aenter__()
        
        self.session = ClientSession(read, write)
        await self.session.__aenter__()
        
        logger.info("Initializing MCP Session...")
        await self.session.initialize()
        logger.info("MCP Session initialized successfully.")
        
    async def get_notebook_id(self) -> str:
        """Get the default notebook ID"""
        if not self.session:
            raise RuntimeError("Client not started")
        result = await self.session.call_tool("get_default_notebook")
        return result.content[0].text if result.content else ""
        
    async def chat(self, message: str, notebook_id: Optional[str] = None) -> Dict[str, Any]:
        """Send a message to NotebookLM using the MCP server"""
        if not self.session:
            raise RuntimeError("Client not started")
            
        logger.info(f"Sending message to NotebookLM: {message}")
        
        # Prepare parameters
        payload = {
            "request": {
                "message": message
            }
        }
        if notebook_id:
            payload["request"]["notebook_id"] = notebook_id
            
        result = await self.session.call_tool("chat_with_notebook", arguments=payload)
        
        # Parse result text
        if result.content and len(result.content) > 0:
            import json
            try:
                # FastMCP tools return stringified JSON dictionary as text
                return json.loads(result.content[0].text)
            except json.JSONDecodeError:
                return {"status": "success", "response": result.content[0].text}
        
        return {"status": "error", "message": "Empty response received"}

    async def stop(self) -> None:
        """Gracefully stop the session and terminate the process"""
        logger.info("Stopping MCP session...")
        if self.session:
            await self.session.__aexit__(None, None, None)
        if self._client_context:
            await self._client_context.__aexit__(None, None, None)
        logger.info("MCP session stopped.")

# Quick CLI test to verify everything works end-to-end
async def test_client():
    client = NotebookLMMCPClient()
    try:
        await client.start()
        notebook_id = await client.get_notebook_id()
        logger.info(f"Default notebook ID: {notebook_id}")
        
        # Try chatting
        res = await client.chat("מה הם מקורות המידע המרכזיים שלי במחברת הזו?")
        print("\n=== Response from NotebookLM ===")
        print(res.get("response", res))
        print("================================")
    except Exception as e:
        logger.error(f"Test failed: {e}")
    finally:
        await client.stop()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        asyncio.run(test_client())
