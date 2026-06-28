document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const chatForm = document.getElementById('chat-form');
    const chatInput = document.getElementById('chat-input');
    const chatMessages = document.getElementById('chat-messages');
    const graphContainer = document.getElementById('graph-container');
    const searchInput = document.getElementById('graph-search');
    const resetZoomBtn = document.getElementById('reset-zoom');
    const typeFilters = document.getElementById('type-filters');
    const detailsDrawer = document.getElementById('details-drawer');
    const closeDrawerBtn = document.getElementById('close-drawer');
    const drawerContent = document.getElementById('drawer-content');
    
    // Application State
    let graphData = { nodes: [], links: [] };
    let filteredGraphData = { nodes: [], links: [] };
    let activeFilter = 'all';
    let graphInstance = null;
    let hoveredNode = null;
    let selectedNode = null;
    const highlightNodes = new Set();
    const highlightLinks = new Set();
    
    // Type Colors
    const typeColors = {
        'Thinker': '#3b82f6',
        'Core_Concept': '#10b981',
        'Concept': '#f59e0b',
        'Thesis_Argument': '#8b5cf6',
        'SchoolOfThought': '#ec4899',
        'Thought_Experiment': '#06b6d4',
        'SourceText': '#6b7280'
    };
    
    const typeLabels = {
        'Thinker': 'הוגה דעות',
        'Core_Concept': 'מושג ליבה',
        'Concept': 'מושג כללי',
        'Thesis_Argument': 'תזה / טיעון',
        'SchoolOfThought': 'אסכולה',
        'Thought_Experiment': 'ניסוי מחשבתי',
        'SourceText': 'טקסט מקור',
        'Historical_Epoch': 'תקופה היסטורית',
        'Methodology': 'מתודולוגיה',
        'Debate_Discourse': 'שיח / פולמוס'
    };

    // Auto-resize textarea in chat
    chatInput.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = (this.scrollHeight) + 'px';
    });

    // ==========================================================================
    // Fetch & Init Graph Data
    // ==========================================================================
    async function init() {
        try {
            const response = await fetch('/graph');
            graphData = await response.json();
            
            // Calculate degrees (number of links per node) for sizing
            const degrees = {};
            graphData.links.forEach(link => {
                const s = typeof link.source === 'object' ? link.source.id : link.source;
                const t = typeof link.target === 'object' ? link.target.id : link.target;
                degrees[s] = (degrees[s] || 0) + 1;
                degrees[t] = (degrees[t] || 0) + 1;
            });
            
            graphData.nodes.forEach(node => {
                node.degree = degrees[node.id] || 0;
                node.val = Math.max(4, Math.min(node.degree * 1.5 + 4, 18)); // scale size
            });

            filteredGraphData = JSON.parse(JSON.stringify(graphData));
            renderGraph();
        } catch (error) {
            console.error("Error loading graph data:", error);
            chatMessages.innerHTML += `<div class="message error">שגיאה בטעינת נתוני הגרף מהשרת.</div>`;
        }
    }

    // ==========================================================================
    // Graph Rendering (force-graph)
    // ==========================================================================
    function renderGraph() {
        const width = graphContainer.clientWidth;
        const height = graphContainer.clientHeight;
        
        graphInstance = ForceGraph()(graphContainer)
            .width(width)
            .height(height)
            .graphData(filteredGraphData)
            .nodeId('id')
            .nodeVal('val')
            .nodeColor(node => {
                if (highlightNodes.size && !highlightNodes.has(node)) {
                    return '#e5e7eb'; // dim non-highlighted nodes
                }
                return typeColors[node.type] || '#9ca3af';
            })
            .linkWidth(link => {
                if (highlightLinks.size && !highlightLinks.has(link)) {
                    return 0.5; // thin link
                }
                return highlightLinks.has(link) ? 2.5 : 1.2;
            })
            .linkColor(link => {
                if (highlightLinks.size && !highlightLinks.has(link)) {
                    return '#f3f4f6'; // dimmed link
                }
                return highlightLinks.has(link) ? '#3b82f6' : '#d1d5db';
            })
            .linkDirectionalParticles(link => highlightLinks.has(link) ? 4 : 0)
            .linkDirectionalParticleWidth(2.5)
            .linkDirectionalParticleSpeed(0.015)
            .linkDirectionalArrowLength(4)
            .linkDirectionalArrowRelPos(1)
            // Interaction
            .onNodeHover((node, prevNode) => {
                if (node === hoveredNode) return;
                
                // Clear highlights
                highlightNodes.clear();
                highlightLinks.clear();
                
                if (node) {
                    hoveredNode = node;
                    highlightNodes.add(node);
                    // Add direct neighbors
                    filteredGraphData.links.forEach(link => {
                        const s = typeof link.source === 'object' ? link.source.id : link.source;
                        const t = typeof link.target === 'object' ? link.target.id : link.target;
                        if (s === node.id) {
                            highlightNodes.add(link.target);
                            highlightLinks.add(link);
                        } else if (t === node.id) {
                            highlightNodes.add(link.source);
                            highlightLinks.add(link);
                        }
                    });
                } else {
                    hoveredNode = null;
                }
                
                updateGraphAppearance();
            })
            .onNodeClick(node => {
                selectEntity(node.id);
            })
            .nodeCanvasObject((node, ctx, globalScale) => {
                // Custom Canvas Drawing for text labels & nodes
                const label = node.title;
                const fontSize = Math.max(9 / globalScale, 3.5);
                ctx.font = `${fontSize}px Heebo, sans-serif`;
                
                const isHighlighted = !highlightNodes.size || highlightNodes.has(node);
                const isSelected = selectedNode && selectedNode.id === node.id;
                
                // Draw circle
                const size = node.val;
                ctx.beginPath();
                ctx.arc(node.x, node.y, size, 0, 2 * Math.PI, false);
                ctx.fillStyle = isHighlighted 
                    ? (typeColors[node.type] || '#9ca3af')
                    : '#e5e7eb';
                ctx.fill();
                
                // Outline if selected
                if (isSelected) {
                    ctx.strokeStyle = '#1e3a8a';
                    ctx.lineWidth = 1.5;
                    ctx.stroke();
                } else if (isHighlighted) {
                    ctx.strokeStyle = '#ffffff';
                    ctx.lineWidth = 0.8;
                    ctx.stroke();
                }
                
                // Node label text
                if (globalScale > 0.8 || isHighlighted) {
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'middle';
                    ctx.fillStyle = isHighlighted ? '#111827' : '#9ca3af';
                    
                    // Draw white background box for text for better readability
                    const textWidth = ctx.measureText(label).width;
                    const bPad = 2;
                    ctx.fillStyle = 'rgba(255, 255, 255, 0.75)';
                    ctx.fillRect(node.x - textWidth/2 - bPad, node.y - size - fontSize - bPad + 2, textWidth + bPad*2, fontSize + bPad);
                    
                    ctx.fillStyle = isHighlighted ? '#1f2937' : '#9ca3af';
                    ctx.fillText(label, node.x, node.y - size - fontSize/2 - 1);
                }
            })
            .nodePointerAreaPaint((node, color, ctx) => {
                ctx.fillStyle = color;
                ctx.beginPath();
                ctx.arc(node.x, node.y, node.val + 2, 0, 2 * Math.PI, false);
                ctx.fill();
            });

        // Slow down the simulation for stable, beautiful orbits
        graphInstance.d3Force('charge').strength(-150);
        graphInstance.d3Force('link').distance(70);
    }

    function updateGraphAppearance() {
        if (!graphInstance) return;
        graphInstance
            .nodeColor(graphInstance.nodeColor())
            .linkWidth(graphInstance.linkWidth())
            .linkColor(graphInstance.linkColor())
            .linkDirectionalParticles(graphInstance.linkDirectionalParticles());
    }

    // Resize Graph on window resize
    window.addEventListener('resize', () => {
        if (graphInstance) {
            graphInstance.width(graphContainer.clientWidth).height(graphContainer.clientHeight);
        }
    });

    // ==========================================================================
    // Filters & Search Actions
    // ==========================================================================
    // Filter click
    typeFilters.addEventListener('click', e => {
        if (!e.target.classList.contains('filter-btn')) return;
        
        document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
        e.target.classList.add('active');
        
        activeFilter = e.target.getAttribute('data-type');
        applyFiltersAndSearch();
    });

    // Search input typing
    searchInput.addEventListener('input', () => {
        applyFiltersAndSearch();
    });

    function applyFiltersAndSearch() {
        const query = searchInput.value.toLowerCase().trim();
        
        let filteredNodes = graphData.nodes;
        
        // 1. Filter by Type
        if (activeFilter !== 'all') {
            filteredNodes = filteredNodes.filter(n => n.type === activeFilter);
        }
        
        // 2. Filter by Search Query
        if (query) {
            filteredNodes = filteredNodes.filter(n => 
                n.title.toLowerCase().includes(query) || 
                n.description.toLowerCase().includes(query) ||
                (n.tags && n.tags.some(t => t.toLowerCase().includes(query)))
            );
        }
        
        const nodeIds = new Set(filteredNodes.map(n => n.id));
        
        // Filter links: keep link only if both source and target nodes are visible
        const filteredLinks = graphData.links.filter(l => {
            const s = typeof l.source === 'object' ? l.source.id : l.source;
            const t = typeof l.target === 'object' ? l.target.id : l.target;
            return nodeIds.has(s) && nodeIds.has(t);
        });
        
        filteredGraphData = {
            nodes: filteredNodes,
            links: filteredLinks
        };
        
        if (graphInstance) {
            graphInstance.graphData(filteredGraphData);
            
            // If query yields match, auto zoom to first matching node
            if (query && filteredNodes.length > 0) {
                const firstNode = filteredNodes[0];
                zoomToNode(firstNode);
            }
        }
    }

    // Zoom to Node
    function zoomToNode(nodeOrId) {
        if (!graphInstance) return;
        const node = typeof nodeOrId === 'string' ? graphData.nodes.find(n => n.id === nodeOrId) : nodeOrId;
        if (!node) return;
        
        // Wait for positions if node is newly mounted
        setTimeout(() => {
            graphInstance.centerAt(node.x, node.y, 1000);
            graphInstance.zoom(4, 1000);
        }, 50);
    }

    // Reset Zoom
    resetZoomBtn.addEventListener('click', () => {
        if (graphInstance) {
            graphInstance.zoomToFit(800, 50);
        }
    });

    // ==========================================================================
    // Entity Selection & Detail Drawer View
    // ==========================================================================
    async function selectEntity(entityId) {
        selectedNode = graphData.nodes.find(n => n.id === entityId);
        
        // Open drawer
        detailsDrawer.classList.add('open');
        drawerContent.innerHTML = `<div class="drawer-empty-state"><h4>טוען מידע...</h4></div>`;
        
        try {
            const response = await fetch(`/entity/${entityId}`);
            if (!response.ok) throw new Error("Entity not found");
            const data = await response.json();
            
            renderEntityDetails(data);
            zoomToNode(entityId);
            updateGraphAppearance();
        } catch (error) {
            console.error("Error loading entity details:", error);
            drawerContent.innerHTML = `<div class="drawer-empty-state"><h4 style="color:#ef4444">שגיאה בטעינת הפרטים עבור הישות ${entityId}</h4></div>`;
        }
    }

    function renderEntityDetails(entity) {
        const meta = entity.metadata;
        const bodyHtml = marked.parse(entity.body);
        
        // Translate tags to html badges
        let tagsHtml = '';
        if (meta.tags && Array.isArray(meta.tags)) {
            tagsHtml = meta.tags.map(t => `<span class="tag-badge">${t}</span>`).join('');
        }
        
        // Build properties grid
        let metaRows = '';
        if (meta.thinker) {
            metaRows += `
                <div class="meta-item">
                    <span class="meta-label">הוגה משויך:</span>
                    <span class="meta-value">${linkifyText(meta.thinker)}</span>
                </div>
            `;
        }
        if (meta.core_question) {
            metaRows += `
                <div class="meta-item">
                    <span class="meta-label">שאלת מפתח:</span>
                    <span class="meta-value">${meta.core_question}</span>
                </div>
            `;
        }
        if (meta.influenced_by && meta.influenced_by.length > 0) {
            const links = meta.influenced_by.map(item => linkifyText(item)).join(', ');
            metaRows += `
                <div class="meta-item">
                    <span class="meta-label">הושפע מ:</span>
                    <span class="meta-value">${links}</span>
                </div>
            `;
        }
        if (meta.foundational_to && meta.foundational_to.length > 0) {
            const links = meta.foundational_to.map(item => linkifyText(item)).join(', ');
            metaRows += `
                <div class="meta-item">
                    <span class="meta-label">היווה בסיס ל:</span>
                    <span class="meta-value">${links}</span>
                </div>
            `;
        }
        if (meta.source_document) {
            metaRows += `
                <div class="meta-item">
                    <span class="meta-label">מסמך מקור:</span>
                    <span class="meta-value">${meta.source_document}</span>
                </div>
            `;
        }
        if (tagsHtml) {
            metaRows += `
                <div class="meta-item">
                    <span class="meta-label">תגיות:</span>
                    <span class="meta-value">${tagsHtml}</span>
                </div>
            `;
        }

        const badgeColor = typeColors[meta.type] || '#9ca3af';
        
        drawerContent.innerHTML = `
            <div class="entity-header">
                <span class="entity-type-badge" style="background-color: ${badgeColor}22; color: ${badgeColor}">
                    ${typeLabels[meta.type] || meta.type}
                </span>
                <h2 class="entity-title">${meta.title || entity.id}</h2>
                ${meta.description ? `<p class="entity-desc">${meta.description}</p>` : ''}
            </div>
            
            ${metaRows ? `<div class="entity-meta-grid">${metaRows}</div>` : ''}
            
            <div class="entity-body">
                ${linkifyMarkdown(bodyHtml)}
            </div>
        `;
        
        // Add click listeners to wiki links within drawer
        drawerContent.querySelectorAll('.wiki-link').forEach(link => {
            link.addEventListener('click', e => {
                e.preventDefault();
                const targetId = link.getAttribute('data-target');
                selectEntity(targetId);
            });
        });
    }

    // Helper: Turn wiki link syntax [[Kant]] or [[Kant|Emmanuel]] into structured interactive anchor tags
    function linkifyText(text) {
        if (!text) return '';
        
        // Matches [[title]] or [[id|label]]
        return text.replace(/\[\[(.*?)\]\]/g, (match, p1) => {
            let target = p1.trim();
            let label = target;
            
            if (target.includes('|')) {
                const parts = target.split('|');
                target = parts[0].trim();
                label = parts[1].trim();
            }
            
            // Try to find matching node by title or ID
            const foundNode = graphData.nodes.find(n => 
                n.title.toLowerCase() === target.toLowerCase() || 
                n.id.toLowerCase() === target.toLowerCase() || 
                n.id.toLowerCase().replace(/_/g, ' ') === target.toLowerCase()
            );
            
            if (foundNode) {
                return `<a href="#" class="wiki-link" data-target="${foundNode.id}">${label}</a>`;
            }
            return label; // Fallback to raw text label if no matching concept is found in local graph
        });
    }

    // Helper: linkify already parsed HTML string body
    function linkifyMarkdown(htmlString) {
        // Find links styled as standard links but pointing to wiki references or match literal wiki link tags
        return htmlString.replace(/\[\[(.*?)\]\]/g, (match, p1) => {
            let target = p1.trim();
            let label = target;
            if (target.includes('|')) {
                const parts = target.split('|');
                target = parts[0].trim();
                label = parts[1].trim();
            }
            const foundNode = graphData.nodes.find(n => 
                n.title.toLowerCase() === target.toLowerCase() || 
                n.id.toLowerCase() === target.toLowerCase() ||
                n.id.toLowerCase().replace(/_/g, ' ') === target.toLowerCase()
            );
            if (foundNode) {
                return `<a href="#" class="wiki-link" data-target="${foundNode.id}">${label}</a>`;
            }
            return label;
        });
    }

    // Close drawer
    closeDrawerBtn.addEventListener('click', () => {
        detailsDrawer.classList.remove('open');
        selectedNode = null;
        updateGraphAppearance();
    });

    // ==========================================================================
    // Chat System & Queries
    // ==========================================================================
    chatForm.addEventListener('submit', async e => {
        e.preventDefault();
        const query = chatInput.value.trim();
        if (!query) return;
        
        // Append user message
        appendMessage(query, 'user');
        chatInput.value = '';
        chatInput.style.height = 'auto'; // Reset height
        
        // Append typing indicator
        const typingId = appendTypingIndicator();
        
        try {
            const response = await fetch('/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: query })
            });
            
            removeTypingIndicator(typingId);
            
            if (!response.ok) throw new Error("Server error");
            const data = await response.json();
            
            appendMessage(data.response, 'bot', data.sources_used);
        } catch (error) {
            console.error("Chat error:", error);
            removeTypingIndicator(typingId);
            appendMessage("אירעה שגיאה בחיבור לשרת או בקבלת תשובה. אנא נסה שנית.", 'bot');
        }
    });

    function appendMessage(text, sender, sources = []) {
        const msgDiv = document.createElement('div');
        msgDiv.classList.add('message', `${sender}-message`);
        
        if (sender === 'bot') {
            // Render markdown content inside bot answers
            const parsedContent = marked.parse(text);
            msgDiv.innerHTML = linkifyMarkdown(parsedContent);
            
            // Render sources if available
            if (sources && sources.length > 0) {
                const sourceMap = {
                    'local_okf': 'גרף ידע מקומי (OKF)',
                    'notebooklm': 'Google NotebookLM'
                };
                
                const sourcesList = sources.map(s => `<span class="source-tag">${sourceMap[s] || s}</span>`).join(' ');
                msgDiv.innerHTML += `
                    <div class="sources-used">
                        <span>מקורות:</span>
                        ${sourcesList}
                    </div>
                `;
            }
            
            // Add click listeners to wiki links in chat replies
            msgDiv.querySelectorAll('.wiki-link').forEach(link => {
                link.addEventListener('click', e => {
                    e.preventDefault();
                    const targetId = link.getAttribute('data-target');
                    selectEntity(targetId);
                });
            });
        } else {
            msgDiv.textContent = text;
        }
        
        chatMessages.appendChild(msgDiv);
        // Scroll to bottom
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function appendTypingIndicator() {
        const id = 'typing-' + Date.now();
        const indicator = document.createElement('div');
        indicator.id = id;
        indicator.classList.add('message', 'bot-message', 'typing-indicator');
        indicator.innerHTML = `
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        `;
        chatMessages.appendChild(indicator);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        return id;
    }

    function removeTypingIndicator(id) {
        const indicator = document.getElementById(id);
        if (indicator) {
            indicator.remove();
        }
    }

    // ==========================================================================
    // Kickoff Application
    // ==========================================================================
    init();
});
