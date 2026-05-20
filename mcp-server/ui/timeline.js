/**
 * Timeline View - OpenClaims Dashboard
 */

const API_BASE = '/api';

// Load claims with filters
async function loadClaims() {
    const container = document.getElementById('claims-container');
    container.innerHTML = '<div class="loading-state"><div class="spinner"></div><p>LOADING_CLAIMS...</p></div>';

    try {
        const filters = {
            claim_type: document.getElementById('filter-type')?.value || undefined,
            confidence: document.getElementById('filter-confidence')?.value || undefined,
            source_type: document.getElementById('filter-source')?.value || undefined,
            search_text: document.getElementById('filter-search')?.value || undefined,
        };

        // Remove undefined values
        Object.keys(filters).forEach(key => filters[key] === undefined && delete filters[key]);

        const response = await fetch(`${API_BASE}/claims?` + new URLSearchParams(filters));
        const data = await response.json();

        if (data.results && data.results.length > 0) {
            renderClaims(data.results, data.total);
        } else {
            container.innerHTML = `
                <div class="empty-state">
                    <h3>NO_CLAIMS_FOUND</h3>
                    <p>Adjust filters or emit claims via MCP server</p>
                </div>
            `;
        }
    } catch (error) {
        console.error('Error loading claims:', error);
        container.innerHTML = `
            <div class="empty-state">
                <h3>ERROR_LOADING_CLAIMS</h3>
                <p>${error.message}</p>
            </div>
        `;
    }
}

// Render claims list
function renderClaims(claims, total) {
    const container = document.getElementById('claims-container');

    const html = `
        <div style="margin-bottom: 24px; font-family: 'IBM Plex Mono', monospace; font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; opacity: 0.7;">
            SHOWING ${claims.length} OF ${total} CLAIMS
        </div>
        <div class="claims-list">
            ${claims.map(claim => renderClaimCard(claim)).join('')}
        </div>
    `;

    container.innerHTML = html;

    // Add click handlers
    claims.forEach(claim => {
        const card = document.getElementById(`claim-${claim.claim_id}`);
        if (card) {
            card.addEventListener('click', () => showClaimDetail(claim.claim_id));
        }
    });
}

// Render individual claim card
function renderClaimCard(claim) {
    const confidenceClass = `confidence-${claim.confidence || 'initial'}`;
    const subjects = claim.subjects || [];

    return `
        <div class="claim-card" id="claim-${claim.claim_id}">
            <div class="claim-card-header">
                <span>${claim.claim_id}</span>
                <span>●</span>
            </div>
            <div class="claim-card-body">
                <div class="claim-text">${escapeHtml(claim.claim_text)}</div>

                <div class="claim-meta">
                    ${claim.asserted_date ? `<span>DATE → ${formatDate(claim.asserted_date)}</span>` : ''}
                    ${claim.extracted_value ? `<span>VALUE → ${claim.extracted_value}</span>` : ''}
                    ${claim.source_type ? `<span>SOURCE → ${formatSourceType(claim.source_type)}</span>` : ''}
                </div>

                <div class="claim-badges">
                    <span class="badge">${formatClaimType(claim.claim_type)}</span>
                    <span class="badge ${confidenceClass}">${(claim.confidence || 'INITIAL').toUpperCase()}</span>
                    ${claim.lifecycle_status ? `<span class="badge">${claim.lifecycle_status.toUpperCase()}</span>` : ''}
                </div>

                ${subjects.length > 0 ? `
                    <div class="claim-subjects">
                        ${subjects.map(s => `<span class="subject-tag">${escapeHtml(s)}</span>`).join('')}
                    </div>
                ` : ''}
            </div>
        </div>
    `;
}

// Show claim detail modal with lifecycle
async function showClaimDetail(claimId) {
    const modal = document.getElementById('claim-modal');
    const modalBody = document.getElementById('modal-body');

    modal.classList.add('active');
    modalBody.innerHTML = '<div class="loading-state"><div class="spinner"></div><p>LOADING_CLAIM_DETAILS...</p></div>';

    try {
        const response = await fetch(`${API_BASE}/claims/${claimId}/lifecycle`);
        const data = await response.json();

        modalBody.innerHTML = renderClaimDetail(data);
    } catch (error) {
        console.error('Error loading claim detail:', error);
        modalBody.innerHTML = `
            <div class="empty-state">
                <h3>ERROR_LOADING_DETAILS</h3>
                <p>${error.message}</p>
            </div>
        `;
    }
}

// Render claim detail with lifecycle
function renderClaimDetail(data) {
    const subjects = data.subjects || [];
    const lifecycle = data.lifecycle || [];

    return `
        <div class="modal-header">
            CLAIM_LIFECYCLE → ${data.claim_id}
        </div>
        <div class="modal-body">
            <div style="background: var(--bg); padding: 20px; border: 2px solid var(--border); margin-bottom: 32px;">
                <div style="font-size: 18px; font-weight: 600; line-height: 1.4; margin-bottom: 16px;">
                    ${escapeHtml(data.claim_text)}
                </div>

                <div class="claim-badges" style="margin-bottom: 12px;">
                    <span class="badge">${formatClaimType(data.claim_type)}</span>
                    <span class="badge confidence-${data.current_confidence || 'initial'}">
                        ${(data.current_confidence || 'INITIAL').toUpperCase()}
                    </span>
                    ${data.current_status ? `<span class="badge">${data.current_status.toUpperCase()}</span>` : ''}
                </div>

                ${data.asserted_date ? `
                    <div style="font-family: 'IBM Plex Mono', monospace; font-size: 11px; opacity: 0.7; margin-bottom: 8px;">
                        ASSERTED_DATE → ${formatDate(data.asserted_date)}
                    </div>
                ` : ''}

                ${subjects.length > 0 ? `
                    <div class="claim-subjects">
                        ${subjects.map(s => `<span class="subject-tag">${escapeHtml(s)}</span>`).join('')}
                    </div>
                ` : ''}
            </div>

            <h2 style="font-size: 16px; margin-bottom: 16px;">LIFECYCLE_HISTORY (${lifecycle.length} EVENTS)</h2>

            <div class="lifecycle-timeline">
                ${lifecycle.map(event => `
                    <div class="lifecycle-event">
                        <div class="lifecycle-event-type">
                            ${formatEventType(event.event_type)}
                            ${event.confidence ? `<span class="badge confidence-${event.confidence}" style="margin-left: 10px;">${event.confidence.toUpperCase()}</span>` : ''}
                        </div>
                        <div class="lifecycle-event-time">
                            ${formatTimestamp(event.timestamp)}
                            ${event.method ? ` • METHOD → ${event.method}` : ''}
                            ${event.emitter_type ? ` • EMITTER → ${event.emitter_type}` : ''}
                        </div>
                        ${event.source_uri ? `
                            <div style="margin-top: 12px; font-size: 11px; font-family: 'IBM Plex Mono', monospace;">
                                <a href="${event.source_uri}" target="_blank" style="color: var(--accent); text-decoration: none; word-break: break-all;">
                                    SOURCE → ${event.source_uri}
                                </a>
                            </div>
                        ` : ''}
                    </div>
                `).join('')}
            </div>
        </div>
    `;
}

// Filter functions
function applyFilters() {
    loadClaims();
}

function clearFilters() {
    document.getElementById('filter-type').value = '';
    document.getElementById('filter-confidence').value = '';
    document.getElementById('filter-source').value = '';
    document.getElementById('filter-search').value = '';
    loadClaims();
}

// Format helpers
function formatClaimType(type) {
    const types = {
        factual_claim: 'FACTUAL',
        statistical_claim: 'STATISTICAL',
        event_claim: 'EVENT'
    };
    return types[type] || type.toUpperCase();
}

function formatSourceType(type) {
    const types = {
        primary_source: 'PRIMARY_SOURCE',
        news_article: 'NEWS_ARTICLE',
        research_paper: 'RESEARCH_PAPER',
        dataset: 'DATASET'
    };
    return types[type] || type.toUpperCase();
}

function formatEventType(type) {
    const types = {
        'claim.emitted': 'CLAIM_EMITTED',
        'claim.verified': 'CLAIM_VERIFIED',
        'claim.disputed': 'CLAIM_DISPUTED',
        'claim.retracted': 'CLAIM_RETRACTED'
    };
    return types[type] || type.toUpperCase();
}

function formatDate(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' }).toUpperCase();
}

function formatTimestamp(timestamp) {
    if (!timestamp) return '';
    const date = new Date(timestamp);
    return date.toLocaleString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    }).toUpperCase();
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Load stats
async function loadStats() {
    const statsCards = document.getElementById('stats-cards');
    const statsCharts = document.getElementById('stats-charts');

    statsCards.innerHTML = '<div class="loading-state"><div class="spinner"></div><p>LOADING_STATISTICS...</p></div>';

    try {
        // Load overall count
        const claimsResponse = await fetch(`${API_BASE}/claims`);
        const claimsData = await claimsResponse.json();

        // Load stats by type
        const typeStatsResponse = await fetch(`${API_BASE}/stats?group_by=claim_type`);
        const typeStats = await typeStatsResponse.json();

        // Load stats by confidence
        const confStatsResponse = await fetch(`${API_BASE}/stats?group_by=confidence`);
        const confStats = await confStatsResponse.json();

        // Render stat cards
        statsCards.innerHTML = `
            <div class="stat-card">
                <div class="stat-card-header">TOTAL_CLAIMS</div>
                <div class="stat-card-body">
                    <div class="stat-value">${claimsData.total || 0}</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-card-header">HIGH_CONFIDENCE</div>
                <div class="stat-card-body">
                    <div class="stat-value">${confStats.stats?.find(s => s.group_key === 'high')?.count || 0}</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-card-header">PRIMARY_SOURCES</div>
                <div class="stat-card-body">
                    <div class="stat-value">${countBySourceType(claimsData.results, 'primary_source')}</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-card-header">STATISTICAL_CLAIMS</div>
                <div class="stat-card-body">
                    <div class="stat-value">${typeStats.stats?.find(s => s.group_key === 'statistical_claim')?.count || 0}</div>
                </div>
            </div>
        `;

        // Render charts
        renderStatsCharts(typeStats, confStats);

    } catch (error) {
        console.error('Error loading stats:', error);
        statsCards.innerHTML = `
            <div class="empty-state">
                <h3>ERROR_LOADING_STATISTICS</h3>
                <p>${error.message}</p>
            </div>
        `;
    }
}

function countBySourceType(results, sourceType) {
    if (!results) return 0;
    return results.filter(r => r.source_type === sourceType).length;
}

function renderStatsCharts(typeStats, confStats) {
    const container = document.getElementById('stats-charts');

    container.innerHTML = `
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 32px;">
            <div style="border: 2px solid var(--fg); background: var(--bg); box-shadow: 4px 4px 0 var(--fg);">
                <div style="padding: 12px 16px; background: var(--fg); color: var(--bg); font-family: 'IBM Plex Mono', monospace; font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">
                    CLAIMS_BY_TYPE
                </div>
                <div style="padding: 24px; background: var(--gray-50);">
                    <div id="type-chart"></div>
                </div>
            </div>
            <div style="border: 2px solid var(--fg); background: var(--bg); box-shadow: 4px 4px 0 var(--fg);">
                <div style="padding: 12px 16px; background: var(--fg); color: var(--bg); font-family: 'IBM Plex Mono', monospace; font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">
                    CLAIMS_BY_CONFIDENCE
                </div>
                <div style="padding: 24px; background: var(--gray-50);">
                    <div id="conf-chart"></div>
                </div>
            </div>
        </div>
    `;

    // Render charts
    if (typeStats.stats && typeStats.stats.length > 0) {
        renderBarChart('type-chart', typeStats.stats);
    }

    if (confStats.stats && confStats.stats.length > 0) {
        renderBarChart('conf-chart', confStats.stats);
    }
}

function renderBarChart(containerId, data) {
    const container = document.getElementById(containerId);
    const maxCount = Math.max(...data.map(d => d.count));

    const html = data.map(item => {
        const percentage = (item.count / maxCount) * 100;
        return `
            <div style="margin-bottom: 16px;">
                <div style="display: flex; justify-content: space-between; margin-bottom: 6px; font-family: 'IBM Plex Mono', monospace; font-size: 11px; font-weight: 700; text-transform: uppercase;">
                    <span>${item.group_key}</span>
                    <span>${item.count}</span>
                </div>
                <div style="background: var(--border); height: 12px; border: 2px solid var(--fg);">
                    <div style="background: var(--accent); height: 100%; width: ${percentage}%; transition: width 0.3s;"></div>
                </div>
            </div>
        `;
    }).join('');

    container.innerHTML = html;
}
