from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from mcp_client import NotebookLMMCPClient
from router import SmartRouter
import uvicorn
from contextlib import asynccontextmanager
from pathlib import Path
import re

# Global client instance
mcp_client = NotebookLMMCPClient()
smart_router = SmartRouter(mcp_client)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Start the MCP Client and connection to NotebookLM
    try:
        await mcp_client.start()
        print("✅ Connection to NotebookLM MCP Server established.")
    except Exception as e:
        print(f"❌ Failed to connect to NotebookLM MCP Server: {e}")
    
    yield
    
    # Shutdown: Stop the MCP client
    print("Stopping NotebookLM MCP Server connection...")
    await mcp_client.stop()
    print("✅ Connection closed.")

app = FastAPI(
    title="Local OKF NotebookLM API Server",
    description="Backend API to interact with Google NotebookLM via Model Context Protocol (MCP)",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    notebook_id: Optional[str] = None

class ChatResponse(BaseModel):
    status: str
    response: str
    notebook_id: Optional[str] = None
    error: Optional[str] = None

# Static routes for the Web UI
@app.get("/", response_class=HTMLResponse, summary="Serve Web UI Frontend")
async def read_index():
    return FileResponse("index.html")

@app.get("/style.css", summary="Serve CSS Stylesheet")
async def read_style():
    return FileResponse("style.css")

@app.get("/app.js", summary="Serve Frontend JavaScript")
async def read_js():
    return FileResponse("app.js")

@app.get("/notebook", summary="Get Default Notebook ID")
async def get_notebook_id():
    """Retrieve the active Notebook ID connected to the MCP Server"""
    try:
        notebook_id = await mcp_client.get_notebook_id()
        return {"notebook_id": notebook_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat", response_model=ChatResponse, summary="Send message to smart GraphRAG router")
async def chat_with_notebook(request: ChatRequest):
    """Sends a query through the SmartRouter combining local OKF and NotebookLM"""
    try:
        res = await smart_router.chat(request.message, request.notebook_id)
        return ChatResponse(
            status="success",
            response=res.get("response", ""),
            notebook_id=request.notebook_id
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/graph", summary="Get Knowledge Graph Nodes and Links")
async def get_graph():
    """Parses files in vault/ to construct nodes and connection links"""
    vault_path = Path("./vault")
    if not vault_path.exists():
        return {"nodes": [], "links": []}
        
    nodes = []
    links = []
    title_to_id = {}
    files_data = []
    
    for file_path in vault_path.glob("*.md"):
        try:
            content = file_path.read_text(encoding="utf-8")
            node_id = file_path.stem
            
            frontmatter = {}
            body = content
            match = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
            if match:
                fm_text = match.group(1)
                body = content[match.end():]
                for line in fm_text.splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        k = k.strip()
                        v = v.strip().strip('"').strip("'")
                        if v.startswith("[") and v.endswith("]"):
                            items = []
                            for item in re.findall(r'"([^"]*)"|\'([^\']*)\'', v):
                                items.append(item[0] or item[1])
                            frontmatter[k] = items
                        else:
                            frontmatter[k] = v
            
            title = frontmatter.get("title", node_id)
            title_to_id[title] = node_id
            title_to_id[title.lower()] = node_id
            title_to_id[node_id] = node_id
            title_to_id[node_id.lower()] = node_id
            
            nodes.append({
                "id": node_id,
                "title": title,
                "type": frontmatter.get("type", "Concept"),
                "description": frontmatter.get("description", ""),
                "thinker": frontmatter.get("thinker", ""),
                "tags": frontmatter.get("tags", []),
                "source_document": frontmatter.get("source_document", "")
            })
            files_data.append((node_id, frontmatter, body))
        except Exception as e:
            print(f"Error parsing file {file_path.name}: {e}")
            
    seen_links = set()
    
    def add_link(source, target, link_type="general"):
        if not source or not target or source == target:
            return
        link_key = (source, target, link_type)
        if link_key not in seen_links:
            seen_links.add(link_key)
            links.append({
                "source": source,
                "target": target,
                "type": link_type
            })
            
    def clean_ref(ref_str):
        ref = ref_str.replace("[[", "").replace("]]", "").strip()
        if "|" in ref:
            ref = ref.split("|")[0].strip()
        return ref

    for node_id, fm, body in files_data:
        influenced_by = fm.get("influenced_by", [])
        if isinstance(influenced_by, list):
            for item in influenced_by:
                ref = clean_ref(item)
                target_id = title_to_id.get(ref) or title_to_id.get(ref.lower())
                if target_id:
                    add_link(target_id, node_id, "influences")
                    
        foundational_to = fm.get("foundational_to", [])
        if isinstance(foundational_to, list):
            for item in foundational_to:
                ref = clean_ref(item)
                target_id = title_to_id.get(ref) or title_to_id.get(ref.lower())
                if target_id:
                    add_link(node_id, target_id, "foundational")
                    
        thinker = fm.get("thinker")
        if thinker:
            ref = clean_ref(thinker)
            target_id = title_to_id.get(ref) or title_to_id.get(ref.lower())
            if target_id:
                add_link(target_id, node_id, "created_by")
                
        wiki_links = re.findall(r"\[\[(.*?)\]\]", body)
        for link in wiki_links:
            ref = link
            if "|" in link:
                ref = link.split("|")[0].strip()
            target_id = title_to_id.get(ref) or title_to_id.get(ref.lower())
            if target_id:
                add_link(node_id, target_id, "mentions")
                
    return {"nodes": nodes, "links": links}

@app.get("/entity/{entity_id}", summary="Get Full Entity Content")
async def get_entity(entity_id: str):
    """Retrieves and parses the Markdown file content of an entity by ID"""
    file_path = Path(f"./vault/{entity_id}.md")
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Entity not found")
        
    try:
        content = file_path.read_text(encoding="utf-8")
        frontmatter = {}
        body = content
        
        match = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
        if match:
            fm_text = match.group(1)
            body = content[match.end():]
            for line in fm_text.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if v.startswith("[") and v.endswith("]"):
                        items = []
                        for item in re.findall(r'"([^"]*)"|\'([^\']*)\'', v):
                            items.append(item[0] or item[1])
                        frontmatter[k] = items
                    else:
                        frontmatter[k] = v
                        
        return {
            "id": entity_id,
            "metadata": frontmatter,
            "body": body
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health", summary="Health check endpoint")
async def health():
    return {"status": "ok", "mcp_connection": mcp_client.session is not None}

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)

