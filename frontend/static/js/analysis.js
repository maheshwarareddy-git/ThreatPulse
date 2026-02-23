const API_BASE = "http://localhost:8000/api/v1";
const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB

document.addEventListener('DOMContentLoaded', () => {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');

    if (!uploadArea || !fileInput) {
        console.error('File analyzer: required elements not found');
        return;
    }

    // Click to browse
    uploadArea.addEventListener('click', (e) => {
        // Don't trigger if clicking on a button inside
        if (e.target.tagName !== 'BUTTON') {
            fileInput.click();
        }
    });

    // Drag & Drop handlers
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        e.stopPropagation();
        uploadArea.style.borderColor = '#00d4ff';
        uploadArea.style.background = 'rgba(0, 212, 255, 0.05)';
    });

    uploadArea.addEventListener('dragleave', (e) => {
        e.preventDefault();
        e.stopPropagation();
        uploadArea.style.borderColor = '';
        uploadArea.style.background = '';
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        e.stopPropagation();
        uploadArea.style.borderColor = '';
        uploadArea.style.background = '';
        if (e.dataTransfer.files.length) {
            validateAndHandle(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length) {
            validateAndHandle(e.target.files[0]);
        }
    });
});

function validateAndHandle(file) {
    if (file.size > MAX_FILE_SIZE) {
        alert(`File too large (${(file.size / 1024 / 1024).toFixed(1)}MB). Maximum allowed size is 50MB.`);
        return;
    }
    handleFile(file);
}


async function handleFile(file) {
    // UI Updates
    document.getElementById('uploadArea').classList.add('hidden');
    document.getElementById('loadingArea').classList.remove('hidden');
    document.getElementById('resultArea').classList.add('hidden');

    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch(`${API_BASE}/scan/file`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) throw new Error("Upload failed");

        const data = await response.json();
        renderResults(data);

        // Auto-save to history if logged in
        saveToHistory('file', file.name, data);

    } catch (error) {
        alert(error.message);
        document.getElementById('uploadArea').classList.remove('hidden');
    } finally {
        document.getElementById('loadingArea').classList.add('hidden');
    }
}

/**
 * Silently saves a scan result to the user's history or team context.
 */
async function saveToHistory(scanType, target, data) {
    const token = localStorage.getItem('tv_token');
    if (!token) return;

    const orgId = document.getElementById('orgSelect')?.value;

    try {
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

function renderResults(data) {
    document.getElementById('resultArea').classList.remove('hidden');
    document.getElementById('fileName').textContent = data.filename;
    document.getElementById('fileType').textContent = data.file_type;

    // Score
    const scoreEl = document.getElementById('riskScore');
    scoreEl.textContent = data.risk_score;
    if (data.risk_score > 70) scoreEl.className = "text-5xl font-bold text-accent-red";
    else if (data.risk_score > 30) scoreEl.className = "text-5xl font-bold text-yellow-500";
    else scoreEl.className = "text-5xl font-bold text-accent-green";

    // Show Explain Button
    const explainBtn = document.getElementById('explainBtn');
    if (explainBtn) {
        explainBtn.classList.remove('hidden');
        explainBtn.onclick = () => fetchAIExplanation('file', data);
    }

    // Show Download Report Button
    window._lastScanData = data;
    const reportBtn = document.getElementById('downloadReportBtn');
    if (reportBtn) {
        reportBtn.classList.remove('hidden');
        reportBtn.onclick = () => downloadReport('file', window._lastScanData);
    }

    // Hashes
    document.getElementById('md5Hash').textContent = data.hashes.md5;
    document.getElementById('sha256Hash').textContent = data.hashes.sha256;

    // VirusTotal
    if (data.virustotal.error) {
        document.getElementById('vtResult').innerHTML = '<span class="text-yellow-500">VT API Key missing or error</span>';
    } else if (data.virustotal.status === 'clean') {
        document.getElementById('vtResult').innerHTML = '<span class="text-green-500">Not found in database (Likely Safe)</span>';
    } else {
        const stats = data.virustotal;
        document.getElementById('vtResult').innerHTML = `
            <span class="text-red-400 block">${stats.malicious} / ${stats.malicious + stats.harmless + stats.undetected} Engines Detected</span>
            <span class="text-xs text-gray-400">${data.virustotal.names && data.virustotal.names.length > 0 ? data.virustotal.names[0] : ''}</span>
        `;
    }

    // Code Sign
    const codeSignPanel = document.getElementById('codeSignPanel');
    const codeSignInfo = document.getElementById('codeSignInfo');
    if (data.virustotal && data.virustotal.signature_info) {
        const sig = data.virustotal.signature_info;
        if (codeSignPanel) codeSignPanel.classList.remove('hidden');
        if (codeSignInfo) {
            codeSignInfo.innerHTML = `
                <div><strong class="text-white block">Product:</strong> ${sig.product || 'N/A'}</div>
                <div><strong class="text-white block">Description:</strong> ${sig.description || 'N/A'}</div>
                <div><strong class="text-white block">Original Name:</strong> ${sig.original_name || 'N/A'}</div>
                <div><strong class="text-white block">Copyright:</strong> ${sig.copyright || 'N/A'}</div>
            `;
        }
    } else {
        if (codeSignPanel) codeSignPanel.classList.add('hidden');
    }

    // YARA
    const yaraList = document.getElementById('yaraMatches');
    yaraList.innerHTML = '';
    if (data.yara_matches.length === 0) {
        yaraList.innerHTML = '<span class="text-gray-500">No rule matches</span>';
    } else {
        data.yara_matches.forEach(m => {
            const badge = document.createElement('div');
            badge.className = "bg-red-900/50 border border-red-500/50 p-2 rounded text-sm mb-2";
            badge.textContent = `Rule: ${m.rule}`;
            yaraList.appendChild(badge);
        });
    }
}
