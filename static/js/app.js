/**
 * OmniMind Main Application Logic
 * Wired to actual FastAPI backend endpoints
 */

document.addEventListener("DOMContentLoaded", () => {
    // 1. Initialize Icons
    if (typeof lucide !== 'undefined') {
        lucide.createIcons();
    }

    // 2. Global State
    let knowledgeGraph = null;
    let activeMeetingId = null;

    // 3. Navigation & Routing
    const navItems = document.querySelectorAll('.nav-item');
    const pages = document.querySelectorAll('.page-section');

    function switchPage(pageId) {
        navItems.forEach(nav => nav.classList.remove('active'));
        const activeNav = document.querySelector(`.nav-item[data-page="${pageId}"]`);
        if (activeNav) activeNav.classList.add('active');

        pages.forEach(page => page.classList.remove('active'));
        const activePage = document.getElementById(`page-${pageId}`);
        if (activePage) activePage.classList.add('active');

        const titleEl = document.getElementById('dock-active-title');
        const viewSelector = document.getElementById('dashboard-view-selectors');
        
        if (activeNav) {
            if (titleEl) titleEl.textContent = activeNav.getAttribute('title') || 'Overview';
        }

        // Show/hide company view tab selector based on whether we are on the dashboard
        if (viewSelector) {
            if (pageId === "dashboard") {
                viewSelector.classList.remove('hidden');
            } else {
                viewSelector.classList.add('hidden');
            }
        }

        if (pageId === "dashboard") loadDashboard();
        if (pageId === "analytics") loadAnalytics();
        if (pageId === "graph") loadGraph();
        if (pageId === "meetings") loadMeetings();
        if (pageId === "tasks") loadTasks();
        if (pageId === "decisions") loadDecisions();
    }

    navItems.forEach(nav => {
        nav.addEventListener('click', (e) => {
            e.preventDefault();
            const pageId = nav.getAttribute('data-page');
            switchPage(pageId);
        });
    });

    // 3.5. Company & Personal view toggles on Dashboard
    const viewTabs = document.querySelectorAll('.view-tab');
    const companyView = document.getElementById('dashboard-company-view');
    const personalView = document.getElementById('dashboard-personal-view');
    
    viewTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            viewTabs.forEach(t => {
                t.classList.remove('active');
                const dot = t.querySelector('.dot-indicator');
                if (dot) dot.remove();
            });
            
            tab.classList.add('active');
            
            if (tab.getAttribute('data-view') === 'company') {
                const dotSpan = document.createElement('span');
                dotSpan.className = 'dot-indicator';
                tab.insertBefore(dotSpan, tab.firstChild);
                if (companyView) companyView.classList.remove('hidden');
                if (personalView) personalView.classList.add('hidden');
            } else {
                if (companyView) companyView.classList.add('hidden');
                if (personalView) personalView.classList.remove('hidden');
            }
        });
    });

    // 3.6. Interactive Team Swap Dashboard Data
    const teamsData = {
        marketing: {
            name: "Marketing Team",
            score: "79%",
            efficiency: "89%",
            counts: { members: 4, tasks: 6, decisions: 6, risks: 9 },
            stats: { comm: 8.6, owner: 5.3, effort: 9.1, quality: 7.7 },
            leds: [40, 50, 70, 60, 80, 75, 90, 85, 79, 70, 60, 50, 65, 75, 80, 70, 85, 90, 80, 75, 60, 45, 55, 70, 80, 65, 50, 40, 30, 20],
            members: [
                { name: "Mia Collins", role: "Copywriter", initial: "MC", color: "#8b5cf6", class: "mia" },
                { name: "Sophia Reed", role: "Creative Designer", initial: "SR", color: "#ec4899", class: "sophia" },
                { name: "Ryan Walker", role: "Head of Marketing", initial: "RW", color: "#f59e0b", class: "ryan" },
                { name: "Chloe Adams", role: "Social Media Manager", initial: "CA", color: "#10b981", class: "chloe" }
            ]
        },
        sales: {
            name: "Sales Team",
            score: "88%",
            efficiency: "92%",
            counts: { members: 6, tasks: 8, decisions: 6, risks: 33 },
            stats: { comm: 9.2, owner: 8.0, effort: 8.5, quality: 9.0 },
            leds: [70, 75, 80, 85, 90, 88, 85, 82, 80, 85, 90, 92, 88, 85, 80, 75, 78, 82, 85, 88, 90, 85, 80, 75, 70, 72, 75, 78, 80, 82],
            members: [
                { name: "James Davis", role: "Sales Director", initial: "JD", color: "#3b82f6", class: "mia" },
                { name: "Mary King", role: "Account Exec", initial: "MK", color: "#10b981", class: "sophia" },
                { name: "Steven Lee", role: "Business Dev", initial: "SL", color: "#f59e0b", class: "ryan" },
                { name: "David Miller", role: "Customer Success", initial: "DM", color: "#ec4899", class: "chloe" }
            ]
        },
        analytics: {
            name: "Analytics Team",
            score: "71%",
            efficiency: "80%",
            counts: { members: 7, tasks: 4, decisions: 4, risks: 12 },
            stats: { comm: 7.5, owner: 6.8, effort: 7.2, quality: 7.0 },
            leds: [50, 55, 60, 65, 70, 71, 68, 65, 60, 58, 55, 50, 48, 52, 55, 58, 60, 62, 65, 68, 70, 65, 60, 55, 50, 45, 40, 35, 30, 25],
            members: [
                { name: "Patricia Lopez", role: "Data Scientist", initial: "PL", color: "#ec4899", class: "mia" },
                { name: "Thomas Robinson", role: "BI Engineer", initial: "TR", color: "#8b5cf6", class: "sophia" },
                { name: "Xiao Gao", role: "ML Researcher", initial: "XG", color: "#06b6d4", class: "ryan" },
                { name: "Rahul Sen", role: "Analyst", initial: "RS", color: "#3b82f6", class: "chloe" }
            ]
        },
        operations: {
            name: "Operations Team",
            score: "83%",
            efficiency: "85%",
            counts: { members: 4, tasks: 6, decisions: 7, risks: 23 },
            stats: { comm: 8.0, owner: 7.9, effort: 8.2, quality: 8.8 },
            leds: [60, 65, 70, 75, 80, 83, 80, 78, 75, 78, 80, 82, 85, 83, 80, 78, 75, 72, 75, 78, 80, 82, 85, 80, 78, 75, 70, 65, 60, 55],
            members: [
                { name: "Amelie Bernard", role: "Ops Lead", initial: "AB", color: "#10b981", class: "mia" },
                { name: "Charles Dubois", role: "Project Manager", initial: "CD", color: "#6366f1", class: "sophia" },
                { name: "Emily Fisher", role: "HR Specialist", initial: "EF", color: "#f59e0b", class: "ryan" },
                { name: "Priya Nair", role: "Team Coordinator", initial: "PN", color: "#ec4899", class: "chloe" }
            ]
        },
        production: {
            name: "Production Team",
            score: "91%",
            efficiency: "94%",
            counts: { members: 5, tasks: 4, decisions: 0, risks: 18 },
            stats: { comm: 9.5, owner: 8.8, effort: 9.0, quality: 9.2 },
            leds: [80, 83, 85, 88, 90, 91, 89, 88, 85, 87, 90, 92, 94, 91, 88, 85, 83, 85, 88, 90, 91, 88, 85, 82, 80, 78, 75, 72, 70, 68],
            members: [
                { name: "George Hill", role: "Product Designer", initial: "GH", color: "#3b82f6", class: "mia" },
                { name: "Irene Jones", role: "QA Lead", initial: "IJ", color: "#ec4899", class: "sophia" },
                { name: "Kevin Lewis", role: "Release Engineer", initial: "KL", color: "#8b5cf6", class: "ryan" },
                { name: "Sarah Jenkins", role: "Release Manager", initial: "SJ", color: "#10b981", class: "chloe" }
            ]
        }
    };

    let currentCenterTeam = 'marketing';

    function selectTeam(newTeamKey) {
        if (newTeamKey === currentCenterTeam) return;
        
        const oldTeamKey = currentCenterTeam;
        const oldData = teamsData[oldTeamKey];
        const newData = teamsData[newTeamKey];
        
        currentCenterTeam = newTeamKey;
        
        // Update center card text & metrics
        const nameEl = document.getElementById('active-team-name');
        const scoreEl = document.getElementById('active-team-score-text');
        const effEl = document.getElementById('active-team-efficiency');
        
        if (nameEl) nameEl.textContent = newData.name;
        if (scoreEl) scoreEl.textContent = newData.score;
        if (effEl) effEl.textContent = newData.efficiency;
        
        const cMem = document.getElementById('active-count-members');
        const cTask = document.getElementById('active-count-tasks');
        const cDec = document.getElementById('active-count-decisions');
        const cRisk = document.getElementById('active-count-risks');
        
        if (cMem) cMem.textContent = newData.counts.members;
        if (cTask) cTask.textContent = newData.counts.tasks;
        if (cDec) cDec.textContent = newData.counts.decisions;
        if (cRisk) cRisk.textContent = newData.counts.risks;
        
        const sComm = document.getElementById('active-stat-comm');
        const sOwner = document.getElementById('active-stat-owner');
        const sEff = document.getElementById('active-stat-effort');
        const sQual = document.getElementById('active-stat-quality');
        
        if (sComm) sComm.textContent = newData.stats.comm;
        if (sOwner) sOwner.textContent = newData.stats.owner;
        if (sEff) sEff.textContent = newData.stats.effort;
        if (sQual) sQual.textContent = newData.stats.quality;
        
        // Re-render LED bars
        const ledsContainer = document.getElementById('led-bars-container');
        if (ledsContainer) {
            ledsContainer.innerHTML = '';
            newData.leds.forEach(heightVal => {
                const bar = document.createElement('div');
                bar.className = 'led-bar';
                bar.style.height = `${heightVal}%`;
                ledsContainer.appendChild(bar);
            });
        }
        
        // Update expanded member badges
        const membersContainer = document.getElementById('expanded-team-members-container');
        if (membersContainer) {
            membersContainer.innerHTML = '';
            newData.members.forEach((m) => {
                const badge = document.createElement('div');
                badge.className = `member-badge ${m.class}`;
                badge.innerHTML = `
                    <div class="member-info-bubble">
                        <strong>${m.name}</strong>
                        <span>${m.role}</span>
                    </div>
                    <div class="avatar-bubble large" style="--color: ${m.color};">
                        <span class="avatar-initial">${m.initial}</span>
                    </div>
                `;
                membersContainer.appendChild(badge);
            });
        }
        
        // Update the small card that was clicked to now show the old center team's data
        const clickedSmallCard = document.querySelector(`.team-card.small-card[data-team="${newTeamKey}"]`);
        if (clickedSmallCard) {
            clickedSmallCard.setAttribute('data-team', oldTeamKey);
            const titleH4 = clickedSmallCard.querySelector('h4');
            if (titleH4) titleH4.textContent = oldData.name;
            
            const statsRow = clickedSmallCard.querySelector('.card-stats-row');
            if (statsRow) {
                statsRow.innerHTML = `
                    <span><i data-lucide="users"></i> ${oldData.counts.members}</span>
                    <span><i data-lucide="check-square"></i> ${oldData.counts.tasks}</span>
                    <span><i data-lucide="git-pull-request"></i> ${oldData.counts.decisions}</span>
                    <span><i data-lucide="alert-circle"></i> ${oldData.counts.risks}</span>
                `;
            }
            
            // Re-render floating avatars for this small card
            const avatarGroup = clickedSmallCard.previousElementSibling;
            if (avatarGroup && avatarGroup.classList.contains('floating-avatars')) {
                avatarGroup.innerHTML = '';
                oldData.members.slice(0, 3).forEach(m => {
                    avatarGroup.innerHTML += `
                        <div class="avatar-bubble" style="--color: ${m.color};"><span class="avatar-initial">${m.initial}</span></div>
                    `;
                });
            }
            
            if (typeof lucide !== 'undefined') lucide.createIcons();
        }
    }

    // Bind click events dynamically on the entire grid
    const gridContainer = document.querySelector('.teams-dashboard-grid');
    if (gridContainer) {
        gridContainer.addEventListener('click', (e) => {
            const smallCard = e.target.closest('.team-card.small-card');
            if (smallCard) {
                const teamKey = smallCard.getAttribute('data-team');
                if (teamKey) selectTeam(teamKey);
            }
        });
    }

    // 4. Modal Handling
    const uploadBtn = document.getElementById('btn-global-upload');
    const modal = document.getElementById('upload-meeting-modal');
    const closeBtn = document.getElementById('btn-close-modal');
    const cancelBtn = document.getElementById('btn-cancel-modal');
    const fileInput = document.getElementById('input-meeting-file');
    const dropZone = document.getElementById('file-drop-zone');

    function openModal() { modal.classList.remove('hidden'); }
    function closeModal() { modal.classList.add('hidden'); }

    uploadBtn.addEventListener('click', openModal);
    closeBtn.addEventListener('click', closeModal);
    cancelBtn.addEventListener('click', closeModal);

    dropZone.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            document.getElementById('selected-filename-text').textContent = e.target.files[0].name;
            document.getElementById('selected-filename-text').classList.remove('hidden');
            dropZone.querySelector('.drop-text').classList.add('hidden');
        }
    });

    // Tab switching for meeting detail
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            btn.classList.add('active');
            const tabId = btn.getAttribute('data-tab');
            document.getElementById(`tab-${tabId}`).classList.add('active');
        });
    });

    // Summary sub-tab switching
    document.querySelectorAll('.btn-sub-tab').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.btn-sub-tab').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            const summaryType = btn.getAttribute('data-summary-type');
            if (activeMeetingId && window._activeMeetingData) {
                const d = window._activeMeetingData;
                const box = document.getElementById('meeting-summary-markdown');
                if (summaryType === 'executive') box.textContent = d.summary_executive || 'No executive summary available.';
                else if (summaryType === 'detailed') box.textContent = d.summary_detailed || 'No detailed summary available.';
                else box.textContent = d.summary_short || 'No short summary available.';
            }
        });
    });

    // ========== DATA FETCHING ==========

    // DASHBOARD — uses /api/analytics/overview + /api/decisions + /api/tasks/predictions/high-risk
    async function loadDashboard() {
        try {
            const [overviewRes, decisionsRes, alertsRes, blockersRes] = await Promise.all([
                fetch('/api/analytics/overview'),
                fetch('/api/decisions'),
                fetch('/api/tasks/predictions/high-risk'),
                fetch('/api/meetings')
            ]);

            const overview = await overviewRes.json();
            const decisions = await decisionsRes.json();
            const alerts = await alertsRes.json();

            // Metrics cards
            document.getElementById('metric-meetings').textContent = overview.total_meetings;
            document.getElementById('metric-tasks').textContent = overview.open_tasks;
            document.getElementById('metric-blockers').textContent = overview.active_blockers;
            document.getElementById('metric-health').textContent = Math.round(overview.project_health_score) + '%';

            // ML Deadline Miss Alerts
            const alertsContainer = document.getElementById('deadline-alerts-container');
            alertsContainer.innerHTML = '';
            document.getElementById('miss-warnings-count').textContent = `${alerts.length} warnings`;

            if (alerts.length === 0) {
                alertsContainer.innerHTML = '<p class="empty-hint">No high-risk deadline warnings detected. All tasks on track.</p>';
            } else {
                alerts.forEach(alert => {
                    alertsContainer.innerHTML += `
                        <div class="alert-item risk-high">
                            <i data-lucide="alert-triangle"></i>
                            <div class="alert-content">
                                <strong>High Risk: ${alert.description}</strong>
                                <span>Owner: ${alert.owner ? alert.owner.name : 'Unassigned'} | Miss Probability: ${alert.prediction_probability.toFixed(0)}%</span>
                            </div>
                        </div>
                    `;
                });
            }

            // Decision Conflicts
            const conflictContainer = document.getElementById('conflict-alerts-container');
            conflictContainer.innerHTML = '';
            let conflictsCount = 0;
            const recentDecisionsContainer = document.getElementById('dashboard-decisions-feed');
            recentDecisionsContainer.innerHTML = '';

            decisions.forEach(d => {
                if (d.has_conflict) {
                    conflictsCount++;
                    conflictContainer.innerHTML += `
                        <div class="alert-item risk-medium">
                            <i data-lucide="git-merge"></i>
                            <div class="alert-content">
                                <strong>Conflict: ${d.description}</strong>
                                <span>${d.conflict_desc || 'Contradicting decision detected'}</span>
                            </div>
                        </div>
                    `;
                }
                if (recentDecisionsContainer.children.length < 5) {
                    recentDecisionsContainer.innerHTML += `
                        <div class="feed-item">
                            <div class="feed-icon"><i data-lucide="check"></i></div>
                            <div class="feed-content">
                                <p>${d.description}</p>
                                <span class="feed-meta">By ${d.maker_name} in ${d.project}</span>
                            </div>
                        </div>
                    `;
                }
            });
            document.getElementById('conflict-alerts-count').textContent = `${conflictsCount} conflicts`;

            if (conflictsCount === 0) {
                conflictContainer.innerHTML = '<p class="empty-hint">No decision conflicts detected across meetings.</p>';
            }

            // Dashboard Blockers table — use overview data
            // (We don't have a dedicated blocker API in dashboard, show a summary)

            if (typeof lucide !== 'undefined') lucide.createIcons();

        } catch (err) {
            console.error("Dashboard load error:", err);
        }
    }

    // ANALYTICS — uses /api/analytics/burnout + /api/analytics/communication + /api/analytics/quality-rankings
    async function loadAnalytics() {
        try {
            const [burnoutRes, commRes, rankRes] = await Promise.all([
                fetch('/api/analytics/burnout'),
                fetch('/api/analytics/communication'),
                fetch('/api/analytics/quality-rankings')
            ]);

            const burnoutData = await burnoutRes.json();
            const commData = await commRes.json();
            const rankings = await rankRes.json();

            // Burnout chart
            if (burnoutData && burnoutData.length > 0) {
                renderBurnoutChart('chart-burnout-container', burnoutData);
            }

            // Participation donut
            if (commData.names && commData.talk_times) {
                renderParticipationChart('chart-participation-container', commData.names, commData.talk_times);
            }

            // Engagement grouped bars
            if (commData.names && commData.interruptions && commData.questions) {
                renderEngagementChart('chart-engagement-container', commData.names, commData.interruptions, commData.questions);
            }

            // Communication health bar
            if (commData.communication_health !== undefined) {
                const healthVal = Math.round(commData.communication_health);
                document.getElementById('val-communication-health').textContent = `${healthVal}/100`;
                document.getElementById('communication-health-fill').style.width = `${healthVal}%`;
            }

            // Meeting quality rankings
            const rankList = document.getElementById('meeting-rankings-list');
            rankList.innerHTML = '';
            rankings.forEach((m, i) => {
                const barColor = m.score >= 70 ? 'var(--success)' : m.score >= 40 ? 'var(--warning)' : 'var(--danger)';
                rankList.innerHTML += `
                    <div class="ranking-row">
                        <span class="rank-position">#${i + 1}</span>
                        <div class="rank-info">
                            <strong>${m.title}</strong>
                            <span class="rank-meta">${m.project} · ${m.date}</span>
                        </div>
                        <div class="rank-bar-container">
                            <div class="rank-bar" style="width: ${m.score}%; background: ${barColor};"></div>
                        </div>
                        <span class="rank-score">${Math.round(m.score)}</span>
                    </div>
                `;
            });

        } catch (err) {
            console.error("Analytics load error:", err);
        }
    }

    // KNOWLEDGE GRAPH — uses /api/graph
    async function loadGraph() {
        try {
            const res = await fetch('/api/graph');
            const graphData = await res.json();
            if (!knowledgeGraph) {
                knowledgeGraph = new KnowledgeGraph("knowledge-graph-svg", "graph-detail-drawer");
            }
            knowledgeGraph.loadData(graphData);
        } catch(err) {
            console.error("Graph load error:", err);
        }
    }

    // TASKS KANBAN — uses /api/tasks + /api/tasks/accountability
    async function loadTasks() {
        try {
            const [tasksRes, leaderRes] = await Promise.all([
                fetch('/api/tasks'),
                fetch('/api/tasks/accountability')
            ]);

            const tasks = await tasksRes.json();
            const leaderboard = await leaderRes.json();

            const pendingCol = document.getElementById('cards-pending');
            const compCol = document.getElementById('cards-completed');
            pendingCol.innerHTML = '';
            compCol.innerHTML = '';
            let pCount = 0, cCount = 0;

            tasks.forEach(t => {
                const ownerName = t.owner ? t.owner.name : 'Unassigned';
                const card = `
                    <div class="kanban-card glass">
                        <div class="kanban-card-header">
                            <span class="badge ${t.status === 'Pending' ? 'badge-warning' : 'badge-success'}">${t.status}</span>
                            <span class="badge badge-${t.priority === 'High' ? 'danger' : t.priority === 'Medium' ? 'warning' : 'info'}">${t.priority}</span>
                        </div>
                        <p class="task-desc">${t.description}</p>
                        <div class="task-meta">
                            <span class="task-owner"><i data-lucide="user"></i> ${ownerName}</span>
                            <span class="task-due"><i data-lucide="calendar"></i> ${t.deadline || 'No Date'}</span>
                        </div>
                        ${t.prediction_probability > 50 ? `<div class="miss-warning"><i data-lucide="alert-triangle"></i> ${t.prediction_probability.toFixed(0)}% miss risk</div>` : ''}
                    </div>
                `;
                if (t.status === 'Completed' || t.status === 'Done') {
                    compCol.innerHTML += card;
                    cCount++;
                } else {
                    pendingCol.innerHTML += card;
                    pCount++;
                }
            });

            document.getElementById('count-pending').textContent = pCount;
            document.getElementById('count-completed').textContent = cCount;

            // Accountability Leaderboard
            const leaderContainer = document.getElementById('accountability-leaderboard-container');
            leaderContainer.innerHTML = '';
            leaderboard.forEach((emp, i) => {
                const medal = i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : `#${i+1}`;
                leaderContainer.innerHTML += `
                    <div class="leaderboard-row">
                        <span class="lb-rank">${medal}</span>
                        <div class="lb-info">
                            <strong>${emp.name}</strong>
                            <span class="lb-meta">${emp.tasks_completed}/${emp.tasks_assigned} completed · ${emp.tasks_delayed} delayed</span>
                        </div>
                        <div class="lb-score-container">
                            <div class="lb-score-bar" style="width: ${emp.accountability_score}%;"></div>
                        </div>
                        <span class="lb-score-val">${Math.round(emp.accountability_score)}</span>
                    </div>
                `;
            });

            if (typeof lucide !== 'undefined') lucide.createIcons();

        } catch(err) {
            console.error("Tasks load error:", err);
        }
    }

    // MEETINGS LIST — uses /api/meetings
    async function loadMeetings() {
        try {
            const res = await fetch('/api/meetings');
            const meetings = await res.json();

            const list = document.getElementById('meetings-list-container');
            list.innerHTML = '';

            meetings.forEach(m => {
                const durationMin = Math.round((m.duration || 0) / 60);
                const scoreColor = m.quality_score >= 70 ? 'success' : m.quality_score >= 40 ? 'warning' : 'danger';
                list.innerHTML += `
                    <div class="meeting-card glass" data-id="${m.id}" onclick="window.selectMeeting(${m.id})">
                        <div class="mc-header">
                            <span class="badge badge-info">${m.project}</span>
                            <span class="mc-date">${m.date}</span>
                        </div>
                        <h4>${m.title}</h4>
                        <div class="mc-footer">
                            <span>${durationMin} min</span>
                            <span class="badge badge-${scoreColor}">Score: ${Math.round(m.quality_score)}</span>
                        </div>
                    </div>
                `;
            });

        } catch(err) {
            console.error("Meetings load error:", err);
        }
    }

    // SELECT A MEETING — uses /api/meetings/:id
    window.selectMeeting = async function(id) {
        activeMeetingId = id;
        document.getElementById('meeting-empty-state').classList.add('hidden');
        document.getElementById('meeting-active-pane').classList.remove('hidden');

        try {
            const res = await fetch(`/api/meetings/${id}`);
            const data = await res.json();
            window._activeMeetingData = data;

            document.getElementById('active-meeting-title').textContent = data.title;
            document.getElementById('active-meeting-project').textContent = data.project;
            document.getElementById('active-meeting-date').textContent = data.date;
            document.getElementById('active-meeting-duration').textContent = Math.round((data.duration || 0) / 60) + ' min';
            document.getElementById('active-meeting-score').textContent = Math.round(data.quality_score);
            document.getElementById('active-meeting-dec-density').textContent = (data.decision_density || 0).toFixed(1);
            document.getElementById('active-meeting-act-density').textContent = (data.action_item_density || 0).toFixed(1);

            // Summary (default: executive)
            document.getElementById('meeting-summary-markdown').textContent = data.summary_executive || data.summary_detailed || data.summary_short || 'No summary available.';

            // Transcript
            const transcriptDiv = document.getElementById('meeting-transcript-scroller');
            transcriptDiv.innerHTML = '';
            if (data.statements && data.statements.length > 0) {
                data.statements.forEach(s => {
                    const catClass = s.category === 'Decision' ? 'decision' :
                                     s.category === 'Action Item' ? 'action' :
                                     s.category === 'Risk' ? 'risk' :
                                     s.category === 'Blocker' ? 'blocker' : 'general';
                    const mins = Math.floor(s.start_time / 60);
                    const secs = s.start_time % 60;
                    transcriptDiv.innerHTML += `
                        <div class="transcript-segment ${catClass}">
                            <div class="seg-time">${mins}:${String(secs).padStart(2, '0')}</div>
                            <div class="seg-speaker">${s.speaker_name}</div>
                            <div class="seg-text">${s.text}</div>
                            <span class="badge badge-${catClass === 'decision' ? 'success' : catClass === 'action' ? 'warning' : catClass === 'risk' || catClass === 'blocker' ? 'danger' : 'secondary'}">${s.category}</span>
                        </div>
                    `;
                });
            } else {
                transcriptDiv.innerHTML = '<p class="empty-hint">No parsed transcript segments available.</p>';
            }

            // Extracted Intelligence: Action Items
            const taskList = document.getElementById('meeting-action-items-list');
            taskList.innerHTML = '';
            if (data.action_items && data.action_items.length > 0) {
                data.action_items.forEach(t => {
                    taskList.innerHTML += `
                        <div class="kanban-card glass">
                            <p>${t.description}</p>
                            <div class="task-meta">
                                <span class="badge badge-warning">${t.owner ? t.owner.name : 'Unassigned'}</span>
                                <span>${t.deadline || ''}</span>
                            </div>
                        </div>
                    `;
                });
            } else {
                taskList.innerHTML = '<p class="empty-hint">No action items extracted from this meeting.</p>';
            }

            // Extracted Intelligence: Decisions
            const decList = document.getElementById('meeting-decisions-list');
            decList.innerHTML = '';
            if (data.decisions && data.decisions.length > 0) {
                data.decisions.forEach(d => {
                    decList.innerHTML += `
                        <div class="kanban-card glass">
                            <p>${d.description}</p>
                            <div class="task-meta">
                                <span class="badge badge-success">${d.maker_name}</span>
                                <span class="badge badge-${d.importance === 'High' ? 'danger' : 'info'}">${d.importance}</span>
                            </div>
                            ${d.has_conflict ? `<div class="miss-warning"><i data-lucide="alert-triangle"></i> Conflict detected</div>` : ''}
                        </div>
                    `;
                });
            } else {
                decList.innerHTML = '<p class="empty-hint">No decisions extracted from this meeting.</p>';
            }

            if (typeof lucide !== 'undefined') lucide.createIcons();

        } catch(err) {
            console.error("Meeting detail error:", err);
        }
    };

    // DECISIONS LOG — uses /api/decisions + /api/decisions/conflicts
    async function loadDecisions() {
        try {
            const [decRes, conflictRes] = await Promise.all([
                fetch('/api/decisions'),
                fetch('/api/decisions/conflicts')
            ]);

            const decisions = await decRes.json();
            const conflicts = await conflictRes.json();

            // Decisions table
            const tbody = document.getElementById('decisions-log-tbody');
            tbody.innerHTML = '';
            decisions.forEach(d => {
                tbody.innerHTML += `
                    <tr class="${d.has_conflict ? 'row-conflict' : ''}">
                        <td>${d.description}</td>
                        <td>${d.maker_name}</td>
                        <td><span class="badge badge-info">${d.project}</span></td>
                        <td><span class="badge badge-${d.importance === 'High' ? 'danger' : d.importance === 'Medium' ? 'warning' : 'info'}">${d.importance}</span></td>
                        <td>${d.has_conflict ? '<span class="badge badge-danger">⚠ Conflict</span>' : '<span class="badge badge-success">✓ OK</span>'}</td>
                    </tr>
                `;
            });

            // Conflict center
            const conflictContainer = document.getElementById('conflict-center-container');
            conflictContainer.innerHTML = '';
            if (conflicts.length === 0) {
                conflictContainer.innerHTML = '<p class="empty-hint">No conflicts detected across your organization\'s decision history. Excellent alignment!</p>';
            } else {
                conflicts.forEach(c => {
                    conflictContainer.innerHTML += `
                        <div class="conflict-card glass">
                            <div class="conflict-header">
                                <i data-lucide="alert-triangle" class="text-danger"></i>
                                <strong>${c.description}</strong>
                            </div>
                            <p class="conflict-detail">${c.conflict_desc || ''}</p>
                            ${c.conflict_resolution ? `<p class="conflict-resolution"><i data-lucide="lightbulb"></i> <em>${c.conflict_resolution}</em></p>` : ''}
                            <span class="badge badge-danger">${c.conflict_severity || 'High'} Severity</span>
                        </div>
                    `;
                });
            }

            // Decision search filter
            const searchInput = document.getElementById('decisions-search');
            searchInput.addEventListener('input', () => {
                const q = searchInput.value.toLowerCase();
                tbody.querySelectorAll('tr').forEach(row => {
                    row.style.display = row.textContent.toLowerCase().includes(q) ? '' : 'none';
                });
            });

            if (typeof lucide !== 'undefined') lucide.createIcons();

        } catch(err) {
            console.error("Decisions load error:", err);
        }
    }

    // RAG MEMORY SEARCH — uses /api/search (POST)
    const searchBtn = document.getElementById('btn-memory-search');
    const searchInput = document.getElementById('memory-query-input');
    const filterBtns = document.querySelectorAll('.btn-filter-pill');
    let activeFilter = "";

    filterBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            filterBtns.forEach(b => b.classList.remove('active'));
            e.target.classList.add('active');
            activeFilter = e.target.getAttribute('data-filter');
        });
    });

    searchBtn.addEventListener('click', async () => {
        const query = searchInput.value.trim();
        if (!query) return;

        document.getElementById('memory-results-pane').classList.remove('hidden');
        document.getElementById('rag-answer-body').innerHTML = '<div class="spinner"></div><p>Querying organizational memory...</p>';
        document.getElementById('search-citations-container').innerHTML = '';

        try {
            const res = await fetch('/api/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query: query, category_filter: activeFilter || null })
            });
            const data = await res.json();

            document.getElementById('rag-answer-body').innerHTML = `<p>${data.answer}</p>`;

            const citationsDiv = document.getElementById('search-citations-container');
            if (data.results && data.results.length > 0) {
                data.results.forEach(cit => {
                    citationsDiv.innerHTML += `
                        <div class="citation-card glass">
                            <div class="citation-header">
                                <span class="badge badge-secondary">${cit.category}</span>
                                <span class="citation-score">Similarity: ${(cit.score * 100).toFixed(0)}%</span>
                            </div>
                            <p class="citation-text">"${cit.text}"</p>
                            <div class="citation-meta">
                                <span><i data-lucide="user"></i> ${cit.speaker}</span>
                                <span><i data-lucide="video"></i> ${cit.meeting_title}</span>
                            </div>
                        </div>
                    `;
                });
            } else {
                citationsDiv.innerHTML = '<p class="empty-hint">No matching statements found in the knowledge base.</p>';
            }

            if (typeof lucide !== 'undefined') lucide.createIcons();

        } catch(err) {
            console.error("Memory search error:", err);
            document.getElementById('rag-answer-body').innerHTML = '<p class="text-danger">Error querying memory. Check console.</p>';
        }
    });

    // Allow pressing Enter in search box
    searchInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') searchBtn.click();
    });

    // Upload Meeting Submit
    document.getElementById('upload-meeting-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const loader = document.getElementById('upload-loader');
        const actions = document.querySelector('.form-actions');

        const titleVal = document.getElementById('input-meeting-title').value;
        const projectVal = document.getElementById('input-meeting-project').value;
        const dateVal = document.getElementById('input-meeting-date').value;
        const fileVal = fileInput.files[0];

        if (!fileVal) {
            alert('Please select a file to upload.');
            return;
        }

        loader.classList.remove('hidden');
        actions.classList.add('hidden');

        const formData = new FormData();
        formData.append('file', fileVal);
        formData.append('title', titleVal);
        formData.append('project', projectVal);
        if (dateVal) formData.append('meeting_date', dateVal);

        try {
            const res = await fetch('/api/meetings/upload', {
                method: 'POST',
                body: formData
            });

            if (res.ok) {
                closeModal();
                loader.classList.add('hidden');
                actions.classList.remove('hidden');
                document.getElementById('upload-meeting-form').reset();
                document.getElementById('selected-filename-text').classList.add('hidden');
                dropZone.querySelector('.drop-text').classList.remove('hidden');
                // Refresh current page
                loadDashboard();
            } else {
                const err = await res.json();
                alert('Upload failed: ' + (err.detail || 'Unknown error'));
                loader.classList.add('hidden');
                actions.classList.remove('hidden');
            }
        } catch(err) {
            console.error("Upload error:", err);
            loader.classList.add('hidden');
            actions.classList.remove('hidden');
        }
    });

    // Initialize first page
    switchPage('dashboard');
});
