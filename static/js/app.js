/* ==================== STATE ==================== */
const state = {
  currentProcess: null,
  allProcesses: [],
  graphData: null,
  graphFilter: 'all',
  simulation: null,
};

const TYPE_COLORS = {
  super_orchestrator: '#ef4444',
  orchestrator: '#f87171',
  specialized: '#06b6d4',
  utility: '#9ca3af',
};

const TYPE_LABELS = {
  super_orchestrator: 'Super Orchestrateur',
  orchestrator: 'Orchestrateur Domaine',
  specialized: 'Agent Spécialisé',
  utility: 'Agent Utilitaire',
};

const AI_LABELS = {
  genai: 'IA Générative',
  agentic: 'IA Agentique',
  human: 'Humain',
};

const AI_ICONS = {
  genai: '✨',
  agentic: '🤖',
  human: '👤',
};

const DOMAIN_ICONS = {
  B2C: '👥', B2B: '🏢', NET: '📡', IT: '💻', FIN: '💰',
};

/* ==================== INIT ==================== */
document.addEventListener('DOMContentLoaded', () => {
  loadStats();
  loadProcessMap();
  loadAgentFamilies();
  populateProcessSelects();
  loadAgentGraph();
});

/* ==================== TABS ==================== */
function switchTab(tabId, el) {
  document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab-item').forEach(t => t.classList.remove('active'));
  document.getElementById(tabId).classList.add('active');
  el.classList.add('active');

  if (tabId === 'tab-graph' && state.graphData) {
    setTimeout(() => renderAgentGraph(state.graphData), 100);
  }
  if (tabId === 'tab-arch') {
    loadArchitecture();
  }
}

/* ==================== STATS ==================== */
async function loadStats() {
  const data = await apiFetch('/api/stats');
  document.getElementById('stat-domains').textContent = data.domains;
  document.getElementById('stat-processes').textContent = data.processes;
  document.getElementById('stat-activities').textContent = data.activities;
  document.getElementById('stat-agents').textContent = data.agents;
}

/* ==================== TAB 1: PROCESS MAP ==================== */
async function loadProcessMap() {
  const [domains, processes] = await Promise.all([
    apiFetch('/api/domains'),
    apiFetch('/api/processes'),
  ]);

  const byDomain = {};
  domains.forEach(d => { byDomain[d.id] = { ...d, processes: [] }; });
  processes.forEach(p => {
    if (byDomain[p.domain_id]) byDomain[p.domain_id].processes.push(p);
  });

  const ops = Object.values(byDomain).filter(d => d.etom_layer === 'Operations');
  const ent = Object.values(byDomain).filter(d => d.etom_layer === 'Enterprise');

  let html = '';

  html += `<div class="etom-section">
    <div class="etom-section-title">🔄 Couche Opérations (eTOM Operations Layer)</div>
    <div class="domain-grid">${ops.map(renderDomainCard).join('')}</div>
  </div>`;

  html += `<div class="etom-section">
    <div class="etom-section-title">🏛️ Couche Entreprise (eTOM Enterprise Management Layer)</div>
    <div class="domain-grid">${ent.map(renderDomainCard).join('')}</div>
  </div>`;

  document.getElementById('process-map-container').innerHTML = html;
}

function renderDomainCard(domain) {
  const icon = DOMAIN_ICONS[domain.code] || '📦';
  const processes = domain.processes.map(p => `
    <button class="process-pill" onclick="selectProcess(${p.id}, '${escHtml(p.name)}')">
      <span class="pill-dot" style="background:${domain.color}"></span>
      <span class="pill-name">${escHtml(p.name)}</span>
      <span class="pill-arrow">→</span>
    </button>
  `).join('');

  return `
    <div class="domain-card">
      <div class="domain-header">
        <div class="domain-icon" style="background:${domain.color}22;border:1px solid ${domain.color}44;">
          ${icon}
        </div>
        <div class="domain-info">
          <h3>${escHtml(domain.name)}</h3>
          <p>${escHtml(domain.description)}</p>
        </div>
        <div style="margin-left:auto;font-size:11px;color:var(--text-muted);font-weight:700;background:${domain.color}22;
             padding:3px 8px;border-radius:10px;border:1px solid ${domain.color}44;white-space:nowrap;">
          ${domain.code}
        </div>
      </div>
      <div class="domain-processes">${processes || '<div style="padding:12px;color:var(--text-muted);font-size:12px;text-align:center;">Aucun processus</div>'}</div>
    </div>
  `;
}

/* ==================== PROCESS SELECTION ==================== */
async function selectProcess(pid, name) {
  state.currentProcess = pid;
  // Switch to tab 2
  document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab-item').forEach(t => t.classList.remove('active'));
  document.getElementById('tab-detail').classList.add('active');
  document.querySelector('[data-tab="tab-detail"]').classList.add('active');

  // Sync selects
  document.getElementById('detail-process-select').value = pid;
  document.getElementById('classify-process-select').value = pid;

  await loadProcessDetail(pid);
}

async function populateProcessSelects() {
  const processes = await apiFetch('/api/processes');
  state.allProcesses = processes;

  const opts = `<option value="">— Choisir un processus —</option>` +
    processes.map(p => `<option value="${p.id}">${escHtml(p.name)} (${p.domain_code})</option>`).join('');

  document.getElementById('detail-process-select').innerHTML = opts;
  document.getElementById('classify-process-select').innerHTML = opts;
}

/* ==================== TAB 2: PROCESS DETAIL ==================== */
async function loadProcessDetail(pid) {
  if (!pid) return;
  state.currentProcess = pid;
  document.getElementById('classify-process-select').value = pid;

  const el = document.getElementById('process-detail-container');
  el.innerHTML = '<div class="loading-wrap"><div class="spinner"></div></div>';

  const data = await apiFetch(`/api/processes/${pid}/detail`);

  let html = `
    <div class="process-detail-header">
      <div style="flex:1">
        <span class="domain-badge" style="background:${data.domain_color}22;color:${data.domain_color};border:1px solid ${data.domain_color}44;">
          ${DOMAIN_ICONS[data.domain_code] || ''} ${escHtml(data.domain_name)}
        </span>
        <h2>${escHtml(data.name)}</h2>
        <p style="color:var(--text-muted);font-size:13px;margin-top:6px;">${escHtml(data.description || '')}</p>
      </div>
      <div style="display:flex;gap:8px;align-items:center;flex-shrink:0;">
        <button class="btn btn-secondary" onclick="switchToClassify(${pid})">🤖 Classifier les activités →</button>
      </div>
    </div>
    <div style="display:flex;gap:16px;margin-bottom:20px;flex-wrap:wrap;">
      ${renderActivitySummary(data.steps)}
    </div>
  `;

  html += data.steps.map((s, i) => renderStepAccordion(s, i)).join('');

  el.innerHTML = html;

  // Open first step by default
  const first = el.querySelector('.step-accordion');
  if (first) first.classList.add('open');
}

function renderActivitySummary(steps) {
  const counts = { genai: 0, agentic: 0, human: 0 };
  steps.forEach(s => s.activities.forEach(a => { counts[a.ai_classification]++; }));
  const total = counts.genai + counts.agentic + counts.human;

  return `
    <div style="background:var(--bg-card);border:1px solid var(--border);border-radius:var(--radius);padding:16px 20px;flex:1;min-width:200px;">
      <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;letter-spacing:0.5px;margin-bottom:8px;">Répartition IA</div>
      <div class="bar-track" style="margin-bottom:10px;">
        <div class="bar-segment" style="background:var(--agentic-color);width:${pct(counts.agentic,total)}%"></div>
        <div class="bar-segment" style="background:var(--genai-color);width:${pct(counts.genai,total)}%"></div>
        <div class="bar-segment" style="background:var(--human-color);width:${pct(counts.human,total)}%"></div>
      </div>
      <div class="bar-legend">
        <div class="legend-item"><div class="legend-dot" style="background:var(--agentic-color)"></div>${AI_ICONS.agentic} IA Agentique (${counts.agentic})</div>
        <div class="legend-item"><div class="legend-dot" style="background:var(--genai-color)"></div>${AI_ICONS.genai} IA Générative (${counts.genai})</div>
        <div class="legend-item"><div class="legend-dot" style="background:var(--human-color)"></div>${AI_ICONS.human} Humain (${counts.human})</div>
      </div>
    </div>
    <div style="background:var(--bg-card);border:1px solid var(--border);border-radius:var(--radius);padding:16px 20px;min-width:160px;text-align:center;">
      <div style="font-size:36px;font-weight:800;color:var(--cyan);line-height:1;">${total}</div>
      <div style="font-size:12px;color:var(--text-muted);margin-top:4px;">Activités</div>
    </div>
    <div style="background:var(--bg-card);border:1px solid var(--border);border-radius:var(--radius);padding:16px 20px;min-width:160px;text-align:center;">
      <div style="font-size:36px;font-weight:800;color:var(--purple);line-height:1;">${steps.length}</div>
      <div style="font-size:12px;color:var(--text-muted);margin-top:4px;">Macro-étapes</div>
    </div>
    <div style="background:var(--bg-card);border:1px solid var(--border);border-radius:var(--radius);padding:16px 20px;min-width:160px;text-align:center;">
      <div style="font-size:36px;font-weight:800;color:var(--green);line-height:1;">${Math.round((counts.agentic+counts.genai)/total*100) || 0}%</div>
      <div style="font-size:12px;color:var(--text-muted);margin-top:4px;">Automatisable</div>
    </div>
  `;
}

function renderStepAccordion(step, idx) {
  const aiCounts = { genai: 0, agentic: 0, human: 0 };
  step.activities.forEach(a => { aiCounts[a.ai_classification]++; });

  const activities = step.activities.map(a => `
    <div class="activity-row">
      <span class="activity-icon">${AI_ICONS[a.ai_classification]}</span>
      <span class="activity-name">${escHtml(a.name)}</span>
      <span class="ai-badge ${a.ai_classification}">${AI_ICONS[a.ai_classification]} ${AI_LABELS[a.ai_classification]}</span>
    </div>
  `).join('');

  const badges = Object.entries(aiCounts)
    .filter(([, v]) => v > 0)
    .map(([k, v]) => `<span class="ai-badge ${k}" style="font-size:10px;padding:2px 8px;">${v} ${AI_LABELS[k]}</span>`).join('');

  return `
    <div class="step-accordion" id="step-${step.id}">
      <div class="step-header" onclick="toggleStep('step-${step.id}')">
        <div class="step-num">${idx + 1}</div>
        <div class="step-info">
          <h4>${escHtml(step.name)}</h4>
          <p>${escHtml(step.description || '')}</p>
        </div>
        <div class="step-stats">${badges}</div>
        <span class="step-chevron">▾</span>
      </div>
      <div class="step-body">${activities}</div>
    </div>
  `;
}

function toggleStep(id) {
  const el = document.getElementById(id);
  el.classList.toggle('open');
}

function switchToClassify(pid) {
  document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab-item').forEach(t => t.classList.remove('active'));
  document.getElementById('tab-classify').classList.add('active');
  document.querySelector('[data-tab="tab-classify"]').classList.add('active');
  document.getElementById('classify-process-select').value = pid;
  loadClassification(pid);
}

/* ==================== TAB 3: CLASSIFICATION ==================== */
async function loadClassification(pid) {
  if (!pid) return;
  state.currentProcess = pid;

  const data = await apiFetch(`/api/processes/${pid}/detail`);
  renderDistribution(data.steps);
  renderClassifyList(data.steps);
}

function renderDistribution(steps) {
  const counts = { genai: 0, agentic: 0, human: 0 };
  steps.forEach(s => s.activities.forEach(a => { counts[a.ai_classification]++; }));
  const total = counts.genai + counts.agentic + counts.human;

  document.getElementById('distribution-container').innerHTML = `
    <div class="distribution-bar">
      <h3>Distribution actuelle de la classification</h3>
      <div class="bar-track">
        <div class="bar-segment" style="background:var(--agentic-color);width:${pct(counts.agentic,total)}%"></div>
        <div class="bar-segment" style="background:var(--genai-color);width:${pct(counts.genai,total)}%"></div>
        <div class="bar-segment" style="background:var(--human-color);width:${pct(counts.human,total)}%"></div>
      </div>
      <div class="bar-legend">
        <div class="legend-item"><div class="legend-dot" style="background:var(--agentic-color)"></div>
          <strong style="color:var(--agentic-color)">${counts.agentic}</strong>&nbsp;IA Agentique (${pct(counts.agentic,total)}%)</div>
        <div class="legend-item"><div class="legend-dot" style="background:var(--genai-color)"></div>
          <strong style="color:var(--genai-color)">${counts.genai}</strong>&nbsp;IA Générative (${pct(counts.genai,total)}%)</div>
        <div class="legend-item"><div class="legend-dot" style="background:var(--human-color)"></div>
          <strong style="color:var(--human-color)">${counts.human}</strong>&nbsp;Humain (${pct(counts.human,total)}%)</div>
      </div>
    </div>
  `;
}

function renderClassifyList(steps) {
  let html = '';
  steps.forEach((step, si) => {
    html += `
      <div class="classify-section-header">
        <div class="classify-section-num" style="background:var(--bg-card);border:2px solid var(--border-light);color:var(--cyan);">${si+1}</div>
        <h3>${escHtml(step.name)}</h3>
      </div>
    `;
    step.activities.forEach(act => {
      html += renderClassifyRow(act);
    });
  });

  document.getElementById('classify-container').innerHTML = html ||
    '<div class="empty-state"><div class="empty-icon">🤖</div><h3>Aucune activité</h3></div>';
}

function renderClassifyRow(act) {
  const btns = ['genai', 'agentic', 'human'].map(type => {
    const active = act.ai_classification === type ? `active-${type}` : '';
    return `<button class="classify-btn ${active}" id="btn-${act.id}-${type}" onclick="classify(${act.id}, '${type}', this)">${AI_ICONS[type]} ${AI_LABELS[type]}</button>`;
  }).join('');

  return `
    <div class="classify-row" id="classify-row-${act.id}">
      <span class="classify-name">${escHtml(act.name)}</span>
      <div class="classify-btns">${btns}</div>
    </div>
  `;
}

async function classify(actId, classification, btn) {
  // Optimistic UI update
  const row = document.getElementById(`classify-row-${actId}`);
  row.querySelectorAll('.classify-btn').forEach(b => {
    b.classList.remove('active-genai', 'active-agentic', 'active-human');
  });
  btn.classList.add(`active-${classification}`);

  try {
    await apiFetch(`/api/activities/${actId}/classify`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ classification }),
    });
    showToast(`Activité classifiée : ${AI_LABELS[classification]}`, 'success');

    // Reload distribution if same process
    if (state.currentProcess) {
      const data = await apiFetch(`/api/processes/${state.currentProcess}/detail`);
      renderDistribution(data.steps);
    }
  } catch (e) {
    showToast('Erreur lors de la sauvegarde', 'error');
  }
}

/* ==================== TAB 4: AGENT GRAPH ==================== */
async function loadAgentGraph() {
  const data = await apiFetch('/api/agents/graph');
  state.graphData = data;

  // Build legend
  const legend = document.getElementById('graph-legend');
  legend.innerHTML = Object.entries(TYPE_LABELS).map(([k, v]) =>
    `<div class="graph-legend-item">
      <div class="graph-legend-dot" style="background:${TYPE_COLORS[k]}"></div>
      <span>${v}</span>
    </div>`
  ).join('') + `<span style="font-size:11px;color:var(--text-muted);margin-left:auto;">Survolez un nœud pour les détails • Glissez pour réorganiser</span>`;

  renderAgentGraph(data);
}

function filterGraph(type, btn) {
  state.graphFilter = type;
  document.querySelectorAll('.graph-filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  if (state.graphData) renderAgentGraph(state.graphData);
}

function renderAgentGraph(data) {
  const svg = d3.select('#agent-graph-svg');
  svg.selectAll('*').remove();

  const container = document.getElementById('agent-graph-svg');
  const W = container.clientWidth || 900;
  const H = 580;
  svg.attr('width', W).attr('height', H).style('background', '#ffffff');

  const filter = state.graphFilter;
  let nodes = data.nodes.map(d => ({ ...d }));
  let links = data.links.map(d => ({ ...d }));

  if (filter !== 'all') {
    nodes = nodes.filter(n => n.type === filter);
    const nodeIds = new Set(nodes.map(n => n.id));
    links = links.filter(l => nodeIds.has(l.source_id) && nodeIds.has(l.target_id));
  }

  // Map source/target to indices
  const nodeMap = new Map(nodes.map(n => [n.id, n]));
  const validLinks = links
    .filter(l => nodeMap.has(l.source_id) && nodeMap.has(l.target_id))
    .map(l => ({ source: l.source_id, target: l.target_id, type: l.connection_type }));

  const nodeRadius = d => d.type === 'super_orchestrator' ? 24 : d.type === 'orchestrator' ? 18 : d.type === 'specialized' ? 13 : 10;

  svg.style('background', 'white');
  svg.append('defs').append('marker')
    .attr('id', 'arrow')
    .attr('viewBox', '0 -5 10 10')
    .attr('refX', 28)
    .attr('refY', 0)
    .attr('markerWidth', 6)
    .attr('markerHeight', 6)
    .attr('orient', 'auto')
    .append('path')
    .attr('d', 'M0,-5L10,0L0,5')
    .attr('fill', 'rgba(100,130,160,0.5)');

  const g = svg.append('g');

  // Zoom
  svg.call(d3.zoom().scaleExtent([0.3, 3]).on('zoom', e => g.attr('transform', e.transform)));

  const sim = d3.forceSimulation(nodes)
    .force('link', d3.forceLink(validLinks).id(d => d.id).distance(90).strength(0.6))
    .force('charge', d3.forceManyBody().strength(-350))
    .force('center', d3.forceCenter(W / 2, H / 2))
    .force('collision', d3.forceCollide().radius(d => nodeRadius(d) + 14));

  state.simulation = sim;

  const link = g.append('g').selectAll('line')
    .data(validLinks).join('line')
    .attr('stroke', 'rgba(100,140,200,0.35)')
    .attr('stroke-width', 1.5)
    .attr('marker-end', 'url(#arrow)');

  const nodeGroup = g.append('g').selectAll('g')
    .data(nodes).join('g')
    .attr('cursor', 'pointer')
    .call(d3.drag()
      .on('start', (e, d) => { if (!e.active) sim.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; })
      .on('drag', (e, d) => { d.fx = e.x; d.fy = e.y; })
      .on('end', (e, d) => { if (!e.active) sim.alphaTarget(0); d.fx = null; d.fy = null; }));

  nodeGroup.append('circle')
    .attr('r', nodeRadius)
    .attr('fill', d => TYPE_COLORS[d.type] + '22')
    .attr('stroke', d => TYPE_COLORS[d.type])
    .attr('stroke-width', d => d.type === 'super_orchestrator' ? 3 : 2);

  nodeGroup.append('text')
    .attr('text-anchor', 'middle')
    .attr('dy', '0.35em')
    .attr('font-size', d => d.type === 'super_orchestrator' ? 14 : d.type === 'orchestrator' ? 12 : 10)
    .attr('fill', d => TYPE_COLORS[d.type])
    .text(d => d.type === 'super_orchestrator' ? '⚙' : d.type === 'orchestrator' ? '🔀' : d.type === 'utility' ? '🔧' : '🤖');

  const labelGroup = g.append('g').selectAll('text')
    .data(nodes).join('text')
    .attr('text-anchor', 'middle')
    .attr('font-size', 10)
    .attr('fill', '#475569')
    .attr('pointer-events', 'none')
    .text(d => d.name.length > 22 ? d.name.slice(0, 20) + '…' : d.name);

  // Tooltip
  const tooltip = document.getElementById('d3-tooltip');
  nodeGroup
    .on('mouseover', (e, d) => {
      tooltip.style.display = 'block';
      tooltip.innerHTML = `
        <div class="tt-name">${d.name}</div>
        <div class="tt-type">${TYPE_LABELS[d.type]}${d.domain_name ? ' · ' + d.domain_name : ''}</div>
        <div class="tt-desc">${d.description || ''}</div>
      `;
    })
    .on('mousemove', e => {
      tooltip.style.left = (e.pageX + 12) + 'px';
      tooltip.style.top = (e.pageY - 10) + 'px';
    })
    .on('mouseout', () => { tooltip.style.display = 'none'; });

  sim.on('tick', () => {
    link
      .attr('x1', d => d.source.x)
      .attr('y1', d => d.source.y)
      .attr('x2', d => d.target.x)
      .attr('y2', d => d.target.y);

    nodeGroup.attr('transform', d => `translate(${d.x},${d.y})`);
    labelGroup
      .attr('x', d => d.x)
      .attr('y', d => d.y + nodeRadius(d) + 14);
  });
}

/* ==================== TAB 5: AGENT FAMILIES ==================== */
async function loadAgentFamilies() {
  const families = await apiFetch('/api/agent-families');

  const html = families.map(f => {
    const agentRows = f.agents.map(a => `
      <div class="family-agent-item">
        <span class="agent-type-badge type-${a.type}">${TYPE_LABELS[a.type]?.split(' ')[0] || a.type}</span>
        <div class="family-agent-details">
          <div class="agent-name">${escHtml(a.name)}</div>
          <div class="agent-desc">${escHtml(a.description || '')}</div>
          ${a.capabilities ? `<div class="agent-caps">⚡ ${escHtml(a.capabilities)}</div>` : ''}
        </div>
        ${a.domain_name ? `<span style="margin-left:auto;font-size:10px;padding:2px 6px;border-radius:8px;background:${a.domain_color || 'var(--bg-secondary)'}22;color:${a.domain_color || 'var(--text-muted)'};border:1px solid ${a.domain_color || 'var(--border)'}44;white-space:nowrap;flex-shrink:0;">${a.domain_name}</span>` : ''}
      </div>
    `).join('');

    return `
      <div class="family-card">
        <div class="family-header">
          <div class="family-icon-wrap" style="background:${f.color}22;border:1px solid ${f.color}44;">
            ${familyIcon(f.icon)}
          </div>
          <div class="family-info">
            <h3>${escHtml(f.name)}</h3>
            <p>${escHtml(f.description)}</p>
          </div>
          <div class="family-count" style="color:${f.color}">${f.agent_count}</div>
        </div>
        <div class="family-agents">${agentRows}</div>
      </div>
    `;
  }).join('');

  document.getElementById('families-container').innerHTML =
    `<div class="families-grid">${html}</div>`;
}

function familyIcon(icon) {
  const map = {
    brain: '🧠', 'message-circle': '💬', shield: '🛡️', 'dollar-sign': '💰',
    'git-merge': '🔀', tool: '🔧',
  };
  return map[icon] || '⚙️';
}

/* ==================== TAB 6: ARCHITECTURE ==================== */
async function loadArchitecture() {
  const data = await apiFetch('/api/architecture');

  // Stats
  const statsEl = document.getElementById('arch-stats-grid');
  const total = data.super_orchestrators.length + data.orchestrators.length +
    data.specialized_agents.length + data.utility_agents.length;
  const auto = (data.stats.agentic || 0) + (data.stats.genai || 0);
  const total_acts = auto + (data.stats.human || 0);

  statsEl.innerHTML = [
    { val: total, lbl: 'Agents Total', color: 'var(--cyan)' },
    { val: data.orchestrators.length + 1, lbl: 'Orchestrateurs', color: 'var(--red)' },
    { val: data.specialized_agents.length, lbl: 'Agents Spécialisés', color: 'var(--blue)' },
    { val: Math.round(auto / total_acts * 100) + '%', lbl: 'Automatisable', color: 'var(--green)' },
  ].map(s => `
    <div class="arch-stat-card">
      <div class="val" style="color:${s.color}">${s.val}</div>
      <div class="lbl">${s.lbl}</div>
    </div>
  `).join('');

  renderArchDiagram(data);
  renderMappingTable(data);
}

function renderArchDiagram(data) {
  const svg = d3.select('#arch-svg');
  svg.selectAll('*').remove();

  const W = Math.max(document.getElementById('arch-svg').parentElement.clientWidth || 1000, 900);
  const ROW_H = 140;
  const LAYERS = 4;
  const H = ROW_H * LAYERS + 60;
  svg.attr('width', W).attr('height', H).style('background', '#ffffff').style('border-radius', 'var(--radius)').style('border', '1px solid #e2e8f0');

  const g = svg.append('g');

  // Layer labels
  const layerLabels = ['Super Orchestrateur', 'Orchestrateurs Domaine', 'Agents Spécialisés', 'Agents Utilitaires'];
  const layerColors = ['#ef4444', '#f87171', '#06b6d4', '#9ca3af'];

  layerLabels.forEach((lbl, i) => {
    g.append('rect').attr('x', 0).attr('y', i * ROW_H + 10)
      .attr('width', 160).attr('height', ROW_H - 20)
      .attr('rx', 8).attr('fill', layerColors[i] + '11').attr('stroke', layerColors[i] + '44');
    g.append('text').attr('x', 80).attr('y', i * ROW_H + ROW_H / 2)
      .attr('text-anchor', 'middle').attr('dominant-baseline', 'middle')
      .attr('font-size', 11).attr('font-weight', 700).attr('fill', layerColors[i])
      .attr('transform', `rotate(-90, 80, ${i * ROW_H + ROW_H / 2})`)
      .text(lbl);
  });

  const BOX_W = 150;
  const BOX_H = 54;
  const START_X = 180;
  const PAD = 16;

  function drawBox(x, y, label, color, icon) {
    const bg = g.append('g').attr('cursor', 'default');
    bg.append('rect').attr('x', x).attr('y', y)
      .attr('width', BOX_W).attr('height', BOX_H).attr('rx', 8)
      .attr('fill', color + '22').attr('stroke', color).attr('stroke-width', 1.5);
    bg.append('text').attr('x', x + 10).attr('y', y + 20)
      .attr('font-size', 16).text(icon);
    bg.append('text').attr('x', x + 32).attr('y', y + 22)
      .attr('font-size', 10.5).attr('font-weight', 700).attr('fill', color)
      .text(label.length > 18 ? label.slice(0, 17) + '…' : label);
    return { cx: x + BOX_W / 2, cy: y + BOX_H / 2, x, y };
  }

  function drawLink(x1, y1, x2, y2, color) {
    g.append('line').attr('x1', x1).attr('y1', y1 + BOX_H / 2).attr('x2', x2).attr('y2', y2)
      .attr('stroke', color + '60').attr('stroke-width', 1.2)
      .attr('stroke-dasharray', '4,3');
  }

  // Layer 0: Super Orchestrator
  const superY = 0 * ROW_H + (ROW_H - BOX_H) / 2;
  const superX = START_X + (W - START_X - BOX_W) / 2;
  const superPos = drawBox(superX, superY, data.super_orchestrators[0]?.name || 'Super Orchestrateur', '#ef4444', '⚙️');

  // Layer 1: Domain Orchestrators
  const orchs = data.orchestrators;
  const orchCount = orchs.length;
  const orchTotalW = orchCount * BOX_W + (orchCount - 1) * PAD;
  const orchStartX = START_X + (W - START_X - orchTotalW) / 2;
  const orchY = 1 * ROW_H + (ROW_H - BOX_H) / 2;
  const orchPositions = orchs.map((o, i) => {
    const x = orchStartX + i * (BOX_W + PAD);
    drawLink(superPos.cx, superPos.cy + BOX_H / 2, x + BOX_W / 2, orchY, '#f87171');
    return drawBox(x, orchY, o.name.replace('Orchestrateur ', ''), '#f87171', '🔀');
  });

  // Layer 2: Specialized Agents (group by domain)
  const specByDomain = {};
  data.specialized_agents.forEach(a => {
    const k = a.domain_code || 'other';
    if (!specByDomain[k]) specByDomain[k] = { color: a.domain_color || '#06b6d4', agents: [] };
    specByDomain[k].agents.push(a);
  });

  const specGroups = Object.values(specByDomain);
  const specCount = data.specialized_agents.length;
  const specTotalW = specCount * (BOX_W - 20) + (specCount - 1) * 8;
  let specX = START_X + Math.max(0, (W - START_X - specTotalW) / 2);
  const specY = 2 * ROW_H + (ROW_H - BOX_H) / 2;

  specGroups.forEach((grp, gi) => {
    grp.agents.forEach((a, ai) => {
      const bx = specX;
      drawBox(bx, specY, a.name.replace('Agent ', ''), grp.color, '🤖');
      // Link to nearest orchestrator
      if (orchPositions[gi % orchPositions.length]) {
        const op = orchPositions[gi % orchPositions.length];
        drawLink(op.cx, orchY + BOX_H, bx + (BOX_W - 20) / 2, specY, grp.color);
      }
      specX += (BOX_W - 20) + 8;
    });
  });

  // Layer 3: Utility agents
  const utils = data.utility_agents;
  const utilTotalW = utils.length * (BOX_W - 10) + (utils.length - 1) * PAD;
  const utilStartX = START_X + (W - START_X - utilTotalW) / 2;
  const utilY = 3 * ROW_H + (ROW_H - BOX_H) / 2;

  utils.forEach((u, i) => {
    const ux = utilStartX + i * (BOX_W - 10 + PAD);
    drawBox(ux, utilY, u.name.replace('Agent ', ''), '#9ca3af', '🔧');
    // Link from middle of layer 2
    const midSpec = START_X + (W - START_X) / 2;
    g.append('line').attr('x1', midSpec).attr('y1', 2 * ROW_H + ROW_H)
      .attr('x2', ux + (BOX_W - 10) / 2).attr('y2', utilY)
      .attr('stroke', '#9ca3af44').attr('stroke-width', 1).attr('stroke-dasharray', '3,4');
  });
}

function renderMappingTable(data) {
  const rows = data.specialized_agents.map(a => `
    <tr>
      <td><strong>${escHtml(a.name)}</strong></td>
      <td>${a.process_name ? `<span class="ai-badge agentic" style="font-size:11px;">${escHtml(a.process_name)}</span>` : '<span style="color:var(--text-muted)">Transverse</span>'}</td>
      <td>${a.domain_name ? `<span style="color:${a.domain_color};font-weight:600;">${escHtml(a.domain_name)}</span>` : '—'}</td>
      <td style="color:var(--text-secondary)">${escHtml(a.description || '')}</td>
    </tr>
  `).join('');

  document.getElementById('mapping-container').innerHTML = `
    <h3 style="font-size:16px;font-weight:700;margin:32px 0 16px;">Mapping Agents → Processus</h3>
    <div style="background:var(--bg-card);border:1px solid var(--border);border-radius:var(--radius);overflow:hidden;">
      <table class="mapping-table">
        <thead><tr>
          <th>Agent</th><th>Processus</th><th>Domaine</th><th>Description</th>
        </tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
  `;
}

/* ==================== UTILS ==================== */
async function apiFetch(url, opts = {}) {
  const res = await fetch(url, opts);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

function escHtml(str) {
  if (!str) return '';
  return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function pct(val, total) {
  if (!total) return 0;
  return Math.round(val / total * 100);
}

function showToast(msg, type = 'success') {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span class="toast-icon">${type === 'success' ? '✓' : '✗'}</span>${msg}`;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3000);
}
