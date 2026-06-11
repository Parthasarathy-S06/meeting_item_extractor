// Helper to create elements in SVG namespace
const SVG_NS = "http://www.w3.org/2000/svg";

function createSvgElement(tag, attrs = {}) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [key, val] of Object.entries(attrs)) {
        el.setAttribute(key, val);
    }
    return el;
}

/**
 * Renders Burnout Risk Bar Chart
 * Container ID: chart-burnout-container
 */
function renderBurnoutChart(containerId, data) {
    const container = document.getElementById(containerId);
    if (!container) return;
    container.innerHTML = ""; // clear previous
    
    const width = container.clientWidth || 360;
    const height = container.clientHeight || 260;
    const padding = { top: 20, right: 20, bottom: 40, left: 60 };
    
    const svg = createSvgElement("svg", {
        width: "100%",
        height: "100%",
        viewBox: `0 0 ${width} ${height}`
    });
    
    // Axes labels spaces
    const chartWidth = width - padding.left - padding.right;
    const chartHeight = height - padding.top - padding.bottom;
    
    // Y-Axis line
    const yAxis = createSvgElement("line", {
        x1: padding.left,
        y1: padding.top,
        x2: padding.left,
        y2: height - padding.bottom,
        class: "chart-axis-line"
    });
    svg.appendChild(yAxis);
    
    // X-Axis line
    const xAxis = createSvgElement("line", {
        x1: padding.left,
        y1: height - padding.bottom,
        x2: width - padding.right,
        y2: height - padding.bottom,
        class: "chart-axis-line"
    });
    svg.appendChild(xAxis);
    
    if (data.length === 0) return;
    
    const maxVal = 100;
    const barWidth = Math.min((chartWidth / data.length) * 0.6, 40);
    const barGap = (chartWidth - (barWidth * data.length)) / (data.length + 1);
    
    // Render Bars
    data.forEach((item, index) => {
        const score = item.workload_score;
        const barHeight = (score / maxVal) * chartHeight;
        const x = padding.left + barGap + index * (barWidth + barGap);
        const y = height - padding.bottom - barHeight;
        
        // Coloring based on risk levels
        let color = "#10b981"; // Low (emerald)
        if (item.burnout_risk === "High") {
            color = "#ef4444"; // High (red)
        } else if (item.burnout_risk === "Medium") {
            color = "#f59e0b"; // Medium (amber)
        }
        
        // Rect element
        const rect = createSvgElement("rect", {
            x: x,
            y: y,
            width: barWidth,
            height: Math.max(barHeight, 4), // min 4px height
            fill: color,
            rx: 4,
            class: "chart-bar-rect"
        });
        
        // Tooltip description on hover
        const title = document.createElementNS(SVG_NS, "title");
        title.textContent = `${item.employee_name}: Workload ${score.toFixed(1)}% (${item.burnout_risk} Risk)`;
        rect.appendChild(title);
        
        svg.appendChild(rect);
        
        // Name Label (X-Axis)
        const nameText = createSvgElement("text", {
            x: x + barWidth / 2,
            y: height - padding.bottom + 20,
            "text-anchor": "middle",
            class: "chart-label-text"
        });
        nameText.textContent = item.employee_name;
        svg.appendChild(nameText);
        
        // Value label on top of bar
        const valText = createSvgElement("text", {
            x: x + barWidth / 2,
            y: y - 6,
            "text-anchor": "middle",
            fill: "#f1f5f9",
            "font-size": "9px",
            "font-weight": "600"
        });
        valText.textContent = `${Math.round(score)}%`;
        svg.appendChild(valText);
    });
    
    // Y-Axis Ticks
    const ticks = [0, 25, 50, 75, 100];
    ticks.forEach(t => {
        const y = height - padding.bottom - (t / maxVal) * chartHeight;
        
        // Tick mark
        const line = createSvgElement("line", {
            x1: padding.left - 5,
            y1: y,
            x2: padding.left,
            y2: y,
            stroke: "rgba(255,255,255,0.07)",
            "stroke-width": 1
        });
        svg.appendChild(line);
        
        // Horizontal gridline
        const grid = createSvgElement("line", {
            x1: padding.left,
            y1: y,
            x2: width - padding.right,
            y2: y,
            stroke: "rgba(255,255,255,0.03)",
            "stroke-dasharray": "3,3"
        });
        svg.appendChild(grid);
        
        // Tick Label
        const tickText = createSvgElement("text", {
            x: padding.left - 10,
            y: y + 4,
            "text-anchor": "end",
            class: "chart-label-text"
        });
        tickText.textContent = t;
        svg.appendChild(tickText);
    });
    
    container.appendChild(svg);
}

/**
 * Renders Participation Donut Share Chart
 * Container ID: chart-participation-container
 */
function renderParticipationChart(containerId, names, shares) {
    const container = document.getElementById(containerId);
    if (!container) return;
    container.innerHTML = "";
    
    const width = container.clientWidth || 360;
    const height = container.clientHeight || 260;
    const minDim = Math.min(width, height);
    
    const svg = createSvgElement("svg", {
        width: "100%",
        height: "100%",
        viewBox: `0 0 ${width} ${height}`
    });
    
    const cx = width / 2 - 40; // shift left to leave space for legends
    const cy = height / 2;
    const r = minDim * 0.3;
    const innerR = r * 0.65;
    
    const colors = ["#6366f1", "#10b981", "#f59e0b", "#06b6d4", "#ec4899", "#8b5cf6"];
    
    // Calculate cumulative angles
    let startAngle = 0;
    
    shares.forEach((share, index) => {
        if (share === 0) return;
        const angle = (share / 100) * 360;
        
        // Calculate arc coordinates
        const endAngle = startAngle + angle;
        const rad1 = (startAngle - 90) * Math.PI / 180;
        const rad2 = (endAngle - 90) * Math.PI / 180;
        
        const x1 = cx + r * Math.cos(rad1);
        const y1 = cy + r * Math.sin(rad1);
        const x2 = cx + r * Math.cos(rad2);
        const y2 = cy + r * Math.sin(rad2);
        
        const ix1 = cx + innerR * Math.cos(rad2);
        const iy1 = cy + innerR * Math.sin(rad2);
        const ix2 = cx + innerR * Math.cos(rad1);
        const iy2 = cy + innerR * Math.sin(rad1);
        
        const largeArc = angle > 180 ? 1 : 0;
        
        // Donut slice path
        const d = `
            M ${x1} ${y1} 
            A ${r} ${r} 0 ${largeArc} 1 ${x2} ${y2}
            L ${ix1} ${iy1}
            A ${innerR} ${innerR} 0 ${largeArc} 0 ${ix2} ${iy2}
            Z
        `;
        
        const path = createSvgElement("path", {
            d: d,
            fill: colors[index % colors.length],
            stroke: "var(--bg-base)",
            "stroke-width": 2
        });
        
        const title = document.createElementNS(SVG_NS, "title");
        title.textContent = `${names[index]}: ${share.toFixed(1)}%`;
        path.appendChild(title);
        
        svg.appendChild(path);
        
        // Add legends on the right
        const legendX = cx + r + 30;
        const legendY = cy - r + (index * 22);
        
        const dot = createSvgElement("circle", {
            cx: legendX,
            cy: legendY - 4,
            r: 5,
            fill: colors[index % colors.length]
        });
        svg.appendChild(dot);
        
        const labelText = createSvgElement("text", {
            x: legendX + 12,
            y: legendY,
            fill: "var(--text-secondary)",
            "font-size": "10px"
        });
        labelText.textContent = `${names[index]}: ${Math.round(share)}%`;
        svg.appendChild(labelText);
        
        startAngle = endAngle;
    });
    
    // Add center summary text
    const textGroup = createSvgElement("g", {
        "text-anchor": "middle"
    });
    
    const centerTitle = createSvgElement("text", {
        x: cx,
        y: cy - 2,
        fill: "var(--text-secondary)",
        "font-size": "8px",
        "font-weight": "500"
    });
    centerTitle.textContent = "PARTICIPATION";
    textGroup.appendChild(centerTitle);
    
    const centerCount = createSvgElement("text", {
        x: cx,
        y: cy + 12,
        fill: "#fff",
        "font-size": "11px",
        "font-weight": "700"
    });
    centerCount.textContent = `${names.length} Active`;
    textGroup.appendChild(centerCount);
    
    svg.appendChild(textGroup);
    container.appendChild(svg);
}

/**
 * Renders Grouped Engagement Bar Chart (Interruptions vs Questions)
 * Container ID: chart-engagement-container
 */
function renderEngagementChart(containerId, names, interruptions, questions) {
    const container = document.getElementById(containerId);
    if (!container) return;
    container.innerHTML = "";
    
    const width = container.clientWidth || 360;
    const height = container.clientHeight || 260;
    const padding = { top: 20, right: 20, bottom: 40, left: 40 };
    
    const svg = createSvgElement("svg", {
        width: "100%",
        height: "100%",
        viewBox: `0 0 ${width} ${height}`
    });
    
    const chartWidth = width - padding.left - padding.right;
    const chartHeight = height - padding.top - padding.bottom;
    
    // Grid Axis
    svg.appendChild(createSvgElement("line", {
        x1: padding.left,
        y1: padding.top,
        x2: padding.left,
        y2: height - padding.bottom,
        class: "chart-axis-line"
    }));
    svg.appendChild(createSvgElement("line", {
        x1: padding.left,
        y1: height - padding.bottom,
        x2: width - padding.right,
        y2: height - padding.bottom,
        class: "chart-axis-line"
    }));
    
    if (names.length === 0) return;
    
    const maxVal = Math.max(...interruptions, ...questions, 5); // min axis cap
    const groupWidth = Math.min((chartWidth / names.length) * 0.7, 50);
    const groupGap = (chartWidth - (groupWidth * names.length)) / (names.length + 1);
    
    const barWidth = groupWidth * 0.4;
    
    names.forEach((name, index) => {
        const groupX = padding.left + groupGap + index * (groupWidth + groupGap);
        
        // 1. Interruption Bar (Red)
        const intVal = interruptions[index];
        const intHeight = (intVal / maxVal) * chartHeight;
        const intRect = createSvgElement("rect", {
            x: groupX,
            y: height - padding.bottom - intHeight,
            width: barWidth,
            height: Math.max(intHeight, 2),
            fill: "#ef4444",
            rx: 2
        });
        
        const titleInt = document.createElementNS(SVG_NS, "title");
        titleInt.textContent = `${name}: ${intVal} Interruptions`;
        intRect.appendChild(titleInt);
        svg.appendChild(intRect);
        
        // 2. Question Bar (Indigo)
        const qVal = questions[index];
        const qHeight = (qVal / maxVal) * chartHeight;
        const qRect = createSvgElement("rect", {
            x: groupX + barWidth + 4,
            y: height - padding.bottom - qHeight,
            width: barWidth,
            height: Math.max(qHeight, 2),
            fill: "#6366f1",
            rx: 2
        });
        
        const titleQ = document.createElementNS(SVG_NS, "title");
        titleQ.textContent = `${name}: ${qVal} Questions Asked`;
        qRect.appendChild(titleQ);
        svg.appendChild(qRect);
        
        // Name Label (X-Axis)
        const text = createSvgElement("text", {
            x: groupX + groupWidth / 2,
            y: height - padding.bottom + 20,
            "text-anchor": "middle",
            class: "chart-label-text"
        });
        text.textContent = name;
        svg.appendChild(text);
    });
    
    // Ticks
    const tickInterval = maxVal > 10 ? 5 : 2;
    for (let t = 0; t <= maxVal; t += tickInterval) {
        const y = height - padding.bottom - (t / maxVal) * chartHeight;
        
        svg.appendChild(createSvgElement("line", {
            x1: padding.left - 5,
            y1: y,
            x2: padding.left,
            y2: y,
            stroke: "rgba(255,255,255,0.07)"
        }));
        
        const tickText = createSvgElement("text", {
            x: padding.left - 10,
            y: y + 3,
            "text-anchor": "end",
            class: "chart-label-text"
        });
        tickText.textContent = t;
        svg.appendChild(tickText);
    }
    
    // Add Legend in top right
    const legX = width - padding.right - 90;
    const legY = padding.top + 5;
    
    // Interruption Legend
    svg.appendChild(createSvgElement("circle", { cx: legX, cy: legY, r: 4, fill: "#ef4444" }));
    const textInt = createSvgElement("text", { x: legX + 8, y: legY + 3, fill: "var(--text-secondary)", "font-size": "8px" });
    textInt.textContent = "Interruptions";
    svg.appendChild(textInt);
    
    // Question Legend
    svg.appendChild(createSvgElement("circle", { cx: legX, cy: legY + 14, r: 4, fill: "#6366f1" }));
    const textQ = createSvgElement("text", { x: legX + 8, y: legY + 17, fill: "var(--text-secondary)", "font-size": "8px" });
    textQ.textContent = "Questions";
    svg.appendChild(textQ);
    
    container.appendChild(svg);
}
