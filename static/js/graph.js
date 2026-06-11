/**
 * OmniMind Custom Force-Directed Knowledge Graph
 * 100% Vanilla JS, Dependency-Free Physics Engine
 */

class KnowledgeGraph {
    constructor(svgElementId, drawerId) {
        this.svg = document.getElementById(svgElementId);
        this.drawer = document.getElementById(drawerId);
        this.nodes = [];
        this.links = [];
        this.width = this.svg.clientWidth || 800;
        this.height = this.svg.clientHeight || 600;
        
        // Physics constants
        this.k = 1.2; // Spring constant
        this.c = 25000.0; // Repulsion constant (increased significantly to spread nodes out)
        this.damping = 0.85;
        this.maxIterations = 350;
        this.iteration = 0;
        this.animFrame = null;
        
        this.draggedNode = null;
        this.setupEvents();
    }
    
    setupEvents() {
        window.addEventListener("resize", () => {
            this.width = this.svg.clientWidth || 800;
            this.height = this.svg.clientHeight || 600;
            this.restartPhysics();
        });
        
        this.svg.addEventListener("mousemove", (e) => {
            if (this.draggedNode) {
                const rect = this.svg.getBoundingClientRect();
                this.draggedNode.x = e.clientX - rect.left;
                this.draggedNode.y = e.clientY - rect.top;
                this.restartPhysics(true); // gentle restart
            }
        });
        
        this.svg.addEventListener("mouseup", () => {
            this.draggedNode = null;
        });
        
        this.svg.addEventListener("mouseleave", () => {
            this.draggedNode = null;
        });
    }

    loadData(graphData) {
        this.svg.innerHTML = "";
        
        // Setup Nodes
        this.nodes = graphData.nodes.map(n => {
            return {
                ...n,
                x: Math.random() * this.width,
                y: Math.random() * this.height,
                vx: 0,
                vy: 0,
                radius: n.val || 15
            };
        });
        
        const nodeMap = new Map();
        this.nodes.forEach(n => nodeMap.set(n.id, n));
        
        // Setup Links
        this.links = graphData.links.map(l => {
            return {
                source: nodeMap.get(l.source),
                target: nodeMap.get(l.target),
                label: l.label
            };
        }).filter(l => l.source && l.target); // remove orphan links
        
        this.renderElements();
        this.restartPhysics();
    }
    
    renderElements() {
        this.svg.innerHTML = "";
        
        // Defs for arrows
        const defs = document.createElementNS("http://www.w3.org/2000/svg", "defs");
        const marker = document.createElementNS("http://www.w3.org/2000/svg", "marker");
        marker.setAttribute("id", "arrowhead");
        marker.setAttribute("markerWidth", "10");
        marker.setAttribute("markerHeight", "7");
        marker.setAttribute("refX", "9");
        marker.setAttribute("refY", "3.5");
        marker.setAttribute("orient", "auto");
        
        const polygon = document.createElementNS("http://www.w3.org/2000/svg", "polygon");
        polygon.setAttribute("points", "0 0, 10 3.5, 0 7");
        polygon.setAttribute("fill", "rgba(255,255,255,0.12)");
        marker.appendChild(polygon);
        defs.appendChild(marker);
        this.svg.appendChild(defs);
        
        // Render Links
        this.links.forEach(l => {
            const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
            line.setAttribute("class", "graph-link-line");
            line.setAttribute("marker-end", "url(#arrowhead)");
            l.element = line;
            this.svg.appendChild(line);
        });
        
        // Render Nodes
        this.nodes.forEach(n => {
            const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
            
            const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
            circle.setAttribute("r", n.radius);
            circle.setAttribute("fill", this.getColor(n.type));
            circle.setAttribute("class", "graph-node-circle");
            
            // Hover title
            const title = document.createElementNS("http://www.w3.org/2000/svg", "title");
            title.textContent = `${n.type}: ${n.label}`;
            circle.appendChild(title);
            
            // Node Label
            const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
            text.setAttribute("y", n.radius + 12);
            text.setAttribute("class", "graph-text-label");
            let shortLabel = n.label.length > 15 ? n.label.substring(0,12) + "..." : n.label;
            text.textContent = shortLabel;
            
            g.appendChild(circle);
            g.appendChild(text);
            
            g.addEventListener("mousedown", (e) => {
                this.draggedNode = n;
                this.openDrawer(n);
            });
            
            n.element = g;
            this.svg.appendChild(g);
        });
    }
    
    getColor(type) {
        switch(type) {
            case "Project": return "var(--info)";
            case "Meeting": return "var(--primary)";
            case "Employee": return "#ec4899"; // Pink
            case "Task": return "var(--warning)";
            case "Decision": return "var(--success)";
            case "Risk": return "var(--danger)";
            case "Blocker": return "var(--danger)";
            default: return "var(--text-muted)";
        }
    }
    
    restartPhysics(gentle = false) {
        if (!gentle) {
            this.iteration = 0;
        } else {
            this.iteration = Math.max(0, this.iteration - 50);
        }
        
        if (this.animFrame) cancelAnimationFrame(this.animFrame);
        this.update();
    }
    
    update() {
        if (this.iteration >= this.maxIterations && !this.draggedNode) return;
        
        // 1. Calculate Repulsive & Collision Forces
        for (let i = 0; i < this.nodes.length; i++) {
            for (let j = i + 1; j < this.nodes.length; j++) {
                let n1 = this.nodes[i];
                let n2 = this.nodes[j];
                
                let dx = n1.x - n2.x;
                let dy = n1.y - n2.y;
                let distSq = dx*dx + dy*dy;
                
                // standard charge repulsion (anti-gravity)
                if (distSq > 0) {
                    let dist = Math.sqrt(distSq);
                    let force = this.c / distSq;
                    let fx = force * (dx / dist);
                    let fy = force * (dy / dist);
                    
                    n1.vx += fx;
                    n1.vy += fy;
                    n2.vx -= fx;
                    n2.vy -= fy;
                }

                // Strict Collision Avoidance
                let minDist = n1.radius + n2.radius + 35; // 35px padding spacing
                if (distSq < minDist * minDist) {
                    let dist = Math.sqrt(distSq) || 0.1;
                    let overlap = minDist - dist;
                    let push = overlap * 0.4; // Push apart force coefficient
                    let pX = push * (dx / dist);
                    let pY = push * (dy / dist);
                    
                    n1.vx += pX;
                    n1.vy += pY;
                    n2.vx -= pX;
                    n2.vy -= pY;
                }
            }
        }
        
        // 2. Calculate Attractive Forces (Springs along links)
        const idealLen = 130; // Increased link length from 80 to spread nodes
        this.links.forEach(l => {
            let dx = l.target.x - l.source.x;
            let dy = l.target.y - l.source.y;
            let dist = Math.sqrt(dx*dx + dy*dy);
            
            if (dist > 0) {
                let force = this.k * (dist - idealLen) * 0.04;
                let fx = force * (dx / dist);
                let fy = force * (dy / dist);
                
                l.source.vx += fx;
                l.source.vy += fy;
                l.target.vx -= fx;
                l.target.vy -= fy;
            }
        });
        
        // 3. Central Gravity (pull to center, slightly reduced force)
        const cx = this.width / 2;
        const cy = this.height / 2;
        this.nodes.forEach(n => {
            let dx = cx - n.x;
            let dy = cy - n.y;
            n.vx += dx * 0.0025; // Lowered from 0.005
            n.vy += dy * 0.0025; // Lowered from 0.005
        });
        
        // 4. Update Positions
        this.nodes.forEach(n => {
            if (n === this.draggedNode) {
                n.vx = 0; n.vy = 0;
                return;
            }
            n.vx *= this.damping;
            n.vy *= this.damping;
            n.x += n.vx;
            n.y += n.vy;
            
            // Bounds check
            n.x = Math.max(n.radius, Math.min(this.width - n.radius, n.x));
            n.y = Math.max(n.radius, Math.min(this.height - n.radius, n.y));
            
            // Update SVG G element
            n.element.setAttribute("transform", `translate(${n.x}, ${n.y})`);
        });
        
        // 5. Update Links
        this.links.forEach(l => {
            // Adjust end position to boundary of target circle
            let dx = l.target.x - l.source.x;
            let dy = l.target.y - l.source.y;
            let dist = Math.sqrt(dx*dx + dy*dy);
            
            let nx = dist > 0 ? dx/dist : 0;
            let ny = dist > 0 ? dy/dist : 0;
            
            l.element.setAttribute("x1", l.source.x + nx * l.source.radius);
            l.element.setAttribute("y1", l.source.y + ny * l.source.radius);
            l.element.setAttribute("x2", l.target.x - nx * l.target.radius);
            l.element.setAttribute("y2", l.target.y - ny * l.target.radius);
        });
        
        this.iteration++;
        this.animFrame = requestAnimationFrame(() => this.update());
    }
    
    openDrawer(node) {
        document.getElementById("drawer-node-label").textContent = node.label;
        document.getElementById("drawer-node-type").textContent = node.type;
        document.getElementById("drawer-node-type").className = `badge badge-${this.getBadgeClass(node.type)}`;
        
        // Find relations
        const incoming = this.links.filter(l => l.target.id === node.id);
        const outgoing = this.links.filter(l => l.source.id === node.id);
        
        let html = `
            <div style="margin-bottom: 20px;">
                <p style="color: var(--text-secondary)"><strong>Full Name / Description:</strong></p>
                <p style="margin-top: 4px;">${node.label}</p>
            </div>
            
            <h4 style="margin-bottom: 12px; font-size: 0.9rem; border-bottom: 1px solid var(--border-color); padding-bottom: 4px;">Connected Relations</h4>
            <ul style="list-style: none; display: flex; flex-direction: column; gap: 8px;">
        `;
        
        incoming.forEach(l => {
            html += `<li style="font-size: 0.8rem; padding: 8px; background: rgba(255,255,255,0.02); border-radius: 4px;">
                <span style="color: var(--text-muted)">[${l.source.type}]</span> <strong>${l.source.label.substring(0,20)}</strong> 
                <span style="color: var(--primary)"> --(${l.label})--> </span> 
                This
            </li>`;
        });
        
        outgoing.forEach(l => {
            html += `<li style="font-size: 0.8rem; padding: 8px; background: rgba(255,255,255,0.02); border-radius: 4px;">
                This 
                <span style="color: var(--primary)"> --(${l.label})--> </span> 
                <span style="color: var(--text-muted)">[${l.target.type}]</span> <strong>${l.target.label.substring(0,20)}</strong>
            </li>`;
        });
        
        if (incoming.length === 0 && outgoing.length === 0) {
            html += `<li class="empty-hint">No direct relations found.</li>`;
        }
        
        html += `</ul>`;
        document.getElementById("drawer-node-body").innerHTML = html;
    }
    
    getBadgeClass(type) {
        switch(type) {
            case "Decision": return "success";
            case "Risk":
            case "Blocker": return "danger";
            case "Task": return "warning";
            case "Meeting": return "primary";
            case "Project": return "info";
            default: return "secondary";
        }
    }
}
