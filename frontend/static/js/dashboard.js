// Map Initialization
const map = L.map('attackMap').setView([20, 0], 2);
L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
    subdomains: 'abcd',
    maxZoom: 19
}).addTo(map);

// Chart Initialization
const ctxCountry = document.getElementById('countryChart').getContext('2d');
const countryChart = new Chart(ctxCountry, {
    type: 'bar',
    data: {
        labels: [],
        datasets: [{
            label: 'Attacks by Country',
            data: [],
            backgroundColor: '#00d4ff',
            borderColor: '#00d4ff',
            borderWidth: 1
        }]
    },
    options: {
        responsive: true,
        plugins: { legend: { display: false } }, // Hide legend to save space
        scales: {
            y: { beginAtZero: true, grid: { color: '#374151' }, ticks: { color: '#9ca3af' } },
            x: { grid: { display: false }, ticks: { color: '#9ca3af' } }
        }
    }
});

// State
let stats = {
    total: 0,
    countries: {}
};

// WebSocket Connection with Auto-Reconnect
const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
const wsUrl = `${protocol}//${window.location.host}/api/v1/ws/attacks`;
let ws;
let reconnectAttempts = 0;
const MAX_RECONNECT = 10;

function connectWebSocket() {
    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        console.log("Connected to Attack Feed");
        reconnectAttempts = 0;
        const statusEl = document.getElementById('connectionStatus');
        const indicatorEl = document.getElementById('liveIndicator');
        statusEl.textContent = "LIVE";
        statusEl.className = "text-lg font-bold text-accent-green";
        if (indicatorEl) {
            indicatorEl.className = "w-2.5 h-2.5 rounded-full bg-accent-green live-pulse";
        }
    };

    ws.onclose = () => {
        console.log("Disconnected");
        const statusEl = document.getElementById('connectionStatus');
        const indicatorEl = document.getElementById('liveIndicator');
        statusEl.textContent = "OFFLINE";
        statusEl.className = "text-lg font-bold text-red-500";
        if (indicatorEl) {
            indicatorEl.className = "w-2.5 h-2.5 rounded-full bg-red-500";
        }

        // Auto-reconnect with exponential backoff
        if (reconnectAttempts < MAX_RECONNECT) {
            const delay = Math.min(1000 * Math.pow(2, reconnectAttempts), 30000);
            reconnectAttempts++;
            statusEl.textContent = `RECONNECTING (${reconnectAttempts})...`;
            statusEl.className = "text-lg font-bold text-yellow-500";
            setTimeout(connectWebSocket, delay);
        }
    };

    ws.onmessage = (event) => {
        const attack = JSON.parse(event.data);
        handleAttack(attack);
    };
}

connectWebSocket();

function handleAttack(attack) {
    // 1. Update Stats
    stats.total++;
    document.getElementById('totalAttacks').textContent = stats.total.toLocaleString();

    stats.countries[attack.source_country] = (stats.countries[attack.source_country] || 0) + 1;

    // 2. Map Marker
    const color = getSeverityColor(attack.severity);
    const marker = L.circleMarker([attack.source_lat, attack.source_lng], {
        radius: 5,
        fillColor: color,
        color: color,
        weight: 1,
        opacity: 1,
        fillOpacity: 0.8
    }).addTo(map);

    // Pulse Effect (Simulated via CSS class on popup or independent overlay, 
    // but standard Leaflet circleMarker doesn't do CSS animation easily. 
    // We'll just fade it out)

    marker.bindPopup(`
        <div class="text-gray-900 font-bold">${attack.attack_type}</div>
        <div class="text-gray-700 text-sm">From: ${attack.source_country}</div>
        <div class="text-gray-700 text-xs">IP: ${attack.source_ip}</div>
    `);

    // Auto remove after 5 seconds to keep map clean
    setTimeout(() => {
        map.removeLayer(marker);
    }, 5000);

    // 3. Update Table
    const tableBody = document.getElementById('attackTableBody');
    const row = document.createElement('tr');
    row.className = "border-b border-gray-800 hover:bg-white/5 transition";
    row.innerHTML = `
        <td class="py-2 px-4 text-xs text-gray-400">${new Date(attack.timestamp).toLocaleTimeString()}</td>
        <td class="py-2 px-4 flex items-center gap-2">
            <img src="https://flagcdn.com/20x15/${attack.source_code.toLowerCase()}.png" alt="${attack.source_code}">
            ${attack.source_country}
        </td>
        <td class="py-2 px-4 text-accent-cyan font-mono text-xs">${attack.source_ip}</td>
        <td class="py-2 px-4 font-bold text-gray-300">${attack.attack_type}</td>
        <td class="py-2 px-4"><span class="px-2 py-0.5 rounded text-xs font-bold ${getSeverityBadge(attack.severity)}">${attack.severity}</span></td>
    `;

    // Add to top, remove old > 10
    tableBody.insertBefore(row, tableBody.firstChild);
    if (tableBody.children.length > 10) {
        tableBody.removeChild(tableBody.lastChild);
    }

    // 4. Update Chart (Throttle this in production, but ok for demo)
    updateChart();
}

function updateChart() {
    // Top 5 Countries
    const sorted = Object.entries(stats.countries)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 5);

    countryChart.data.labels = sorted.map(i => i[0]);
    countryChart.data.datasets[0].data = sorted.map(i => i[1]);
    countryChart.update('none');
}

function getSeverityColor(sev) {
    switch (sev) {
        case 'CRITICAL': return '#ff4444';
        case 'HIGH': return '#ff8800';
        case 'MEDIUM': return '#ffcc00';
        default: return '#00ff88';
    }
}

function getSeverityBadge(sev) {
    switch (sev) {
        case 'CRITICAL': return 'bg-red-900 text-red-300';
        case 'HIGH': return 'bg-orange-900 text-orange-300';
        case 'MEDIUM': return 'bg-yellow-900 text-yellow-300';
        default: return 'bg-green-900 text-green-300';
    }
}

// Check if using real data
async function checkDataSource() {
    try {
        const response = await fetch('/api/v1/attacks/recent?limit=1');
        const data = await response.json();

        const indicator = document.getElementById('data-source-indicator');
        if (!indicator) return;

        if (data.real_data) {
            indicator.innerHTML = `
                <div class="bg-green-900 border-l-4 border-green-500 p-4">
                    <div class="flex items-center">
                        <span class="text-2xl mr-3">🎯</span>
                        <div>
                            <p class="font-bold text-green-300">LIVE HONEYPOT DATA</p>
                            <p class="text-sm text-green-400">Displaying real attacks from deployed SSH honeypot</p>
                        </div>
                    </div>
                </div>
            `;
        } else {
            indicator.innerHTML = `
                <div class="bg-yellow-900 border-l-4 border-yellow-500 p-4">
                    <div class="flex items-center">
                        <span class="text-2xl mr-3">⚠️</span>
                        <div>
                            <p class="font-bold text-yellow-300">DEMO MODE</p>
                            <p class="text-sm text-yellow-400">Displaying simulated attack data</p>
                        </div>
                    </div>
                </div>
            `;
        }
    } catch (e) {
        console.error("Error checking data source:", e);
    }
}

// Call on page load
checkDataSource();
