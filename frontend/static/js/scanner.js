const API_BASE = "http://localhost:8000/api/v1";

async function scanUrl() {
    const urlInput = document.getElementById('urlInput').value;
    const resultArea = document.getElementById('resultArea');
    const loadingArea = document.getElementById('loadingArea');
    const scanBtn = document.getElementById('scanBtn');

    if (!urlInput) return alert("Please enter a URL");

    // Reset UI
    resultArea.classList.add('hidden');
    loadingArea.classList.remove('hidden');
    scanBtn.disabled = true;
    scanBtn.innerHTML = '<i class="fa-solid fa-spin fa-circle-notch"></i> Scanning...';

    try {
        const response = await fetch(`${API_BASE}/scan/url`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: urlInput })
        });

        if (!response.ok) throw new Error("Scan failed");

        const data = await response.json();
        renderResults(data);

        // Auto-save to history if logged in
        saveToHistory('url', urlInput, data);

    } catch (error) {
        alert(error.message);
    } finally {
        loadingArea.classList.add('hidden');
        scanBtn.disabled = false;
        scanBtn.textContent = 'Scan Target';
    }
}

/**
 * Silently saves a scan result to the user's history or team history.
 * Requires the user to be logged in (tv_token in localStorage).
 */
async function saveToHistory(scanType, target, data) {
    const token = localStorage.getItem('tv_token');
    if (!token) return; // Not logged in, skip silently

    const orgId = document.getElementById('orgSelect')?.value;

    try {
        // We pass the organization_id in query if it's set
        const url = orgId ? `${API_BASE}/history?organization_id=${orgId}` : `${API_BASE}/history`;
        await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({
                scan_type: scanType,
                target: target,
                risk_score: data.risk_score || 0,
                risk_level: data.risk_level || 'LOW',
                result_json: JSON.stringify(data)
            })
        });
    } catch (e) {
        console.warn('Failed to save scan to history:', e);
    }
}

function renderResults(data) {
    const resultArea = document.getElementById('resultArea');
    resultArea.classList.remove('hidden');

    // Risk Score
    const scoreEl = document.getElementById('riskScore');
    scoreEl.textContent = data.risk_score;
    scoreEl.className = `text-6xl font-bold ${getRiskColor(data.risk_score)}`;

    document.getElementById('riskLevel').textContent = data.risk_level;

    // Show Explain Button
    const explainBtn = document.getElementById('explainBtn');
    if (explainBtn) {
        explainBtn.classList.remove('hidden');
        explainBtn.onclick = () => fetchAIExplanation('url', data);
    }

    // Show Download Report Button
    window._lastScanData = data;
    const reportBtn = document.getElementById('downloadReportBtn');
    if (reportBtn) {
        reportBtn.classList.remove('hidden');
        reportBtn.onclick = () => downloadReport('url', window._lastScanData);
    }

    // SSL Info
    const ssl = data.ssl_info;
    document.getElementById('sslStatus').innerHTML = ssl.valid
        ? '<span class="text-accent-green"><i class="fa-solid fa-lock"></i> Valid</span>'
        : '<span class="text-accent-red"><i class="fa-solid fa-lock-open"></i> Invalid</span>';
    document.getElementById('sslIssuer').textContent = ssl.issuer || 'N/A';

    if (document.getElementById('sslSubject')) {
        document.getElementById('sslSubject').textContent = ssl.subject || 'N/A';
        document.getElementById('sslSubject').title = ssl.subject || '';
    }
    if (document.getElementById('sslSerialNumber')) {
        document.getElementById('sslSerialNumber').textContent = ssl.serial_number || 'N/A';
        document.getElementById('sslSerialNumber').title = ssl.serial_number || '';
    }

    document.getElementById('sslExpiry').textContent = ssl.days_remaining + " days left";

    // Headers
    const headersList = document.getElementById('missingHeaders');
    headersList.innerHTML = '';
    data.security_headers.missing.forEach(h => {
        const li = document.createElement('li');
        li.className = "text-accent-red text-sm flex items-center gap-2";
        li.innerHTML = `<i class="fa-solid fa-xmark"></i> ${h}`;
        headersList.appendChild(li);
    });

    // Ports
    const portsList = document.getElementById('openPorts');
    portsList.innerHTML = '';
    if (data.open_ports.length === 0) {
        portsList.innerHTML = '<span class="text-gray-500">No open ports found</span>';
    } else {
        data.open_ports.forEach(p => {
            const badge = document.createElement('span');
            badge.className = "bg-gray-700 text-gray-300 px-2 py-1 rounded text-xs mr-2";
            badge.textContent = `Port ${p}`;
            portsList.appendChild(badge);
        });
    }

    // Blacklist
    const blacklistResult = document.getElementById('blacklistResult');
    if (blacklistResult) {
        if (data.blacklist_info) {
            if (data.blacklist_info.error) {
                blacklistResult.innerHTML = '<span class="text-yellow-500 text-sm">API Error or Missing Key</span>';
            } else if (data.blacklist_info.status === 'clean') {
                blacklistResult.innerHTML = '<span class="text-accent-green text-sm flex items-center gap-2"><i class="fa-solid fa-check-circle"></i> Clean</span>';
            } else {
                const stats = data.blacklist_info;
                const total = stats.malicious + stats.suspicious + stats.harmless + stats.undetected;
                if (stats.malicious > 0) {
                    blacklistResult.innerHTML = `<span class="text-accent-red font-bold text-sm flex items-center gap-2"><i class="fa-solid fa-circle-exclamation"></i> ${stats.malicious} / ${total} Engines Detected</span>`;
                } else if (stats.suspicious > 0) {
                    blacklistResult.innerHTML = `<span class="text-yellow-500 font-bold text-sm flex items-center gap-2"><i class="fa-solid fa-triangle-exclamation"></i> ${stats.suspicious} / ${total} Suspicious</span>`;
                } else {
                    blacklistResult.innerHTML = '<span class="text-accent-green text-sm flex items-center gap-2"><i class="fa-solid fa-check-circle"></i> Safe by ${total} engines</span>';
                }
            }
        } else {
            blacklistResult.innerHTML = '<span class="text-gray-500 text-sm">Not checked</span>';
        }
    }
}

function getRiskColor(score) {
    if (score < 30) return "text-accent-green";
    if (score < 60) return "text-yellow-500";
    if (score < 80) return "text-orange-500";
    return "text-accent-red";
}

async function submitSchedule() {
    const target = document.getElementById('scheduleTarget').value;
    const frequency = document.getElementById('scheduleFrequency').value;
    const msgEl = document.getElementById('scheduleMsg');
    const token = localStorage.getItem('tv_token');

    if (!target) {
        msgEl.textContent = 'Please select a valid URL target first';
        msgEl.className = 'text-center text-xs mt-2 text-accent-red block';
        return;
    }

    if (!token) {
        msgEl.textContent = 'You must be logged in to schedule scans';
        msgEl.className = 'text-center text-xs mt-2 text-yellow-400 block';
        return;
    }

    const orgId = document.getElementById('orgSelect')?.value;

    try {
        const url = orgId ? `${API_BASE}/schedule?organization_id=${orgId}` : `${API_BASE}/schedule`;
        const res = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({
                scan_type: 'url',
                target: target,
                frequency: frequency
            })
        });

        const data = await res.json();

        if (!res.ok) {
            throw new Error(data.detail || 'Failed to schedule scan');
        }

        msgEl.textContent = 'Schedule created successfully!';
        msgEl.className = 'text-center text-xs mt-2 text-accent-green block';

        setTimeout(() => {
            document.getElementById('scheduleModal').classList.add('hidden');
            msgEl.classList.add('hidden');
        }, 2000);

    } catch (e) {
        msgEl.textContent = e.message;
        msgEl.className = 'text-center text-xs mt-2 text-accent-red block';
    }
}

// Load organizations for the context selector when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    const token = localStorage.getItem('tv_token');
    if (!token) return;

    fetch(`${API_BASE}/organizations/`, {
        headers: { 'Authorization': `Bearer ${token}` }
    }).then(r => r.json()).then(orgs => {
        const orgSelect = document.getElementById('orgSelect');
        if (!orgSelect) return;
        orgs.forEach(o => {
            const opt = document.createElement('option');
            opt.value = o.id;
            opt.textContent = `Team: ${o.name}`;
            orgSelect.appendChild(opt);
        });
    }).catch(console.error);
});
