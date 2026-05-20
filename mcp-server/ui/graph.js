/**
 * Graph View - D3.js force-directed graph
 * OpenClaims Dashboard - Brutalist Technical Aesthetic
 */

let graphSimulation = null;

async function loadGraph() {
    const container = document.querySelector('.graph-shell');
    const svg = d3.select('#graph-svg');

    // Clear existing
    svg.selectAll('*').remove();

    // Show loading
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'loading-state';
    loadingDiv.style.position = 'absolute';
    loadingDiv.style.top = '50%';
    loadingDiv.style.left = '50%';
    loadingDiv.style.transform = 'translate(-50%, -50%)';
    loadingDiv.innerHTML = '<div class="spinner"></div><p>LOADING_GRAPH...</p>';
    container.appendChild(loadingDiv);

    try {
        const subjectFilter = document.getElementById('graph-subject-filter')?.value || undefined;
        const maxDepth = document.getElementById('graph-depth')?.value || 2;

        const params = {
            max_depth: maxDepth
        };

        if (subjectFilter) {
            params.filter_by_subject = subjectFilter;
        }

        const response = await fetch(`${API_BASE}/graph?` + new URLSearchParams(params));
        const data = await response.json();

        // Remove loading
        if (loadingDiv.parentNode) {
            loadingDiv.parentNode.removeChild(loadingDiv);
        }

        if (data.nodes && data.nodes.length > 0) {
            renderGraph(data);
        } else {
            const emptyDiv = document.createElement('div');
            emptyDiv.className = 'empty-state';
            emptyDiv.style.position = 'absolute';
            emptyDiv.style.top = '50%';
            emptyDiv.style.left = '50%';
            emptyDiv.style.transform = 'translate(-50%, -50%)';
            emptyDiv.innerHTML = '<h3>NO_GRAPH_DATA</h3><p>Emit claims to see visualization</p>';
            container.appendChild(emptyDiv);
        }
    } catch (error) {
        console.error('Error loading graph:', error);
        if (loadingDiv.parentNode) {
            loadingDiv.parentNode.removeChild(loadingDiv);
        }
        const errorDiv = document.createElement('div');
        errorDiv.className = 'empty-state';
        errorDiv.style.position = 'absolute';
        errorDiv.style.top = '50%';
        errorDiv.style.left = '50%';
        errorDiv.style.transform = 'translate(-50%, -50%)';
        errorDiv.innerHTML = `<h3>ERROR_LOADING_GRAPH</h3><p>${error.message}</p>`;
        container.appendChild(errorDiv);
    }
}

function renderGraph(data) {
    const container = document.querySelector('.graph-shell');
    const width = container.clientWidth;
    const height = container.clientHeight;

    const svg = d3.select('#graph-svg')
        .attr('width', width)
        .attr('height', height);

    // Clear previous simulation
    if (graphSimulation) {
        graphSimulation.stop();
    }

    // Create a group for zooming/panning
    const g = svg.append('g');

    // Add zoom behavior
    const zoom = d3.zoom()
        .scaleExtent([0.1, 4])
        .on('zoom', (event) => {
            g.attr('transform', event.transform);
        });

    svg.call(zoom);

    // Create arrow markers
    svg.append('defs').selectAll('marker')
        .data(['sourced_from'])
        .enter().append('marker')
        .attr('id', d => `arrow-${d}`)
        .attr('viewBox', '0 -5 10 10')
        .attr('refX', 30)
        .attr('refY', 0)
        .attr('markerWidth', 6)
        .attr('markerHeight', 6)
        .attr('orient', 'auto')
        .append('path')
        .attr('d', 'M0,-5L10,0L0,5')
        .attr('fill', getComputedStyle(document.documentElement).getPropertyValue('--fg').trim() || '#000');

    // Create force simulation
    graphSimulation = d3.forceSimulation(data.nodes)
        .force('link', d3.forceLink(data.edges)
            .id(d => d.id)
            .distance(180))
        .force('charge', d3.forceManyBody().strength(-500))
        .force('center', d3.forceCenter(width / 2, height / 2))
        .force('collision', d3.forceCollide().radius(50));

    // Create links
    const link = g.append('g')
        .selectAll('line')
        .data(data.edges)
        .enter().append('line')
        .attr('stroke', getComputedStyle(document.documentElement).getPropertyValue('--fg').trim() || '#000')
        .attr('stroke-width', 2)
        .attr('marker-end', d => `url(#arrow-${d.relationship})`);

    // Create nodes
    const node = g.append('g')
        .selectAll('g')
        .data(data.nodes)
        .enter().append('g')
        .call(d3.drag()
            .on('start', dragStarted)
            .on('drag', dragged)
            .on('end', dragEnded));

    // Add node circles
    node.append('circle')
        .attr('r', d => d.type === 'claim' ? 16 : 12)
        .attr('fill', d => getNodeColor(d))
        .attr('stroke', getComputedStyle(document.documentElement).getPropertyValue('--fg').trim() || '#000')
        .attr('stroke-width', 2);

    // Add labels
    node.append('text')
        .attr('dx', 22)
        .attr('dy', 5)
        .attr('font-family', "'IBM Plex Mono', monospace")
        .attr('font-size', '11px')
        .attr('font-weight', '700')
        .attr('fill', getComputedStyle(document.documentElement).getPropertyValue('--fg').trim() || '#000')
        .text(d => truncate(d.label, 40));

    // Add tooltips
    node.append('title')
        .text(d => getNodeTooltip(d));

    // Add click handler for claims
    node.on('click', (event, d) => {
        if (d.type === 'claim') {
            event.stopPropagation();
            showClaimDetail(d.id);
        }
    });

    // Update positions on tick
    graphSimulation.on('tick', () => {
        link
            .attr('x1', d => d.source.x)
            .attr('y1', d => d.source.y)
            .attr('x2', d => d.target.x)
            .attr('y2', d => d.target.y);

        node.attr('transform', d => `translate(${d.x},${d.y})`);
    });

    // Add legend
    const legend = svg.append('g')
        .attr('transform', `translate(20, ${height - 120})`);

    const accentColor = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#84ff00';
    const fgColor = getComputedStyle(document.documentElement).getPropertyValue('--fg').trim() || '#000';

    const legendData = [
        { type: 'claim', label: 'CLAIM', color: fgColor },
        { type: 'source', label: 'SOURCE', color: accentColor }
    ];

    const legendItems = legend.selectAll('g')
        .data(legendData)
        .enter().append('g')
        .attr('transform', (d, i) => `translate(0, ${i * 28})`);

    legendItems.append('circle')
        .attr('r', 10)
        .attr('fill', d => d.color)
        .attr('stroke', fgColor)
        .attr('stroke-width', 2);

    legendItems.append('text')
        .attr('x', 18)
        .attr('y', 5)
        .attr('fill', fgColor)
        .attr('font-family', "'IBM Plex Mono', monospace")
        .attr('font-size', '11px')
        .attr('font-weight', '700')
        .text(d => d.label);

    // Add node count
    svg.append('text')
        .attr('x', 20)
        .attr('y', 30)
        .attr('fill', fgColor)
        .attr('font-family', "'IBM Plex Mono', monospace")
        .attr('font-size', '11px')
        .attr('font-weight', '700')
        .attr('opacity', 0.7)
        .text(`${data.node_count} NODES • ${data.edge_count} EDGES`);
}

function getNodeColor(node) {
    const accentColor = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#84ff00';
    const fgColor = getComputedStyle(document.documentElement).getPropertyValue('--fg').trim() || '#000';

    if (node.type === 'source') {
        return accentColor;
    }

    // Claims are black/white with accent for high confidence
    if (node.confidence === 'high') {
        return accentColor;
    }

    return fgColor;
}

function getNodeTooltip(node) {
    if (node.type === 'claim') {
        return `${node.label}\nTYPE: ${node.claim_type}\nCONFIDENCE: ${node.confidence || 'unknown'}`;
    } else {
        return `${node.label}\nTYPE: ${node.source_type}`;
    }
}

function truncate(text, maxLength) {
    if (text.length <= maxLength) return text;
    return text.substring(0, maxLength) + '...';
}

// Drag functions
function dragStarted(event, d) {
    if (!event.active) graphSimulation.alphaTarget(0.3).restart();
    d.fx = d.x;
    d.fy = d.y;
}

function dragged(event, d) {
    d.fx = event.x;
    d.fy = event.y;
}

function dragEnded(event, d) {
    if (!event.active) graphSimulation.alphaTarget(0);
    d.fx = null;
    d.fy = null;
}
