/**
 * ThreatPulse Auth Helper
 * Handles JWT token management, user session, and protected page guards.
 */

const AUTH_API = "http://localhost:8000/api/v1";

function getToken() {
    return localStorage.getItem('tv_token');
}

function getUserEmail() {
    return localStorage.getItem('tv_user_email');
}

function isLoggedIn() {
    return !!getToken();
}

function logout() {
    localStorage.removeItem('tv_token');
    localStorage.removeItem('tv_user_email');
    window.location.href = '/login.html';
}

/**
 * Injects user info / login button into the navbar.
 * Call this on DOMContentLoaded for every page.
 */
function injectAuthUI() {
    const nav = document.querySelector('nav .flex.items-center.justify-between');
    if (!nav) return;

    // Remove existing auth UI if any
    const existing = document.getElementById('authNavUI');
    if (existing) existing.remove();

    const container = document.createElement('div');
    container.id = 'authNavUI';
    container.className = 'flex items-center gap-3';

    if (isLoggedIn()) {
        container.innerHTML = `
            <span class="text-gray-400 text-sm hidden sm:inline">
                <i class="fa-solid fa-user-circle mr-1"></i>${getUserEmail()}
            </span>
            <button onclick="logout()"
                class="bg-gray-800 hover:bg-gray-700 text-gray-300 text-sm px-3 py-1.5 rounded-lg transition flex items-center gap-1">
                <i class="fa-solid fa-right-from-bracket"></i> Logout
            </button>
        `;
    } else {
        container.innerHTML = `
            <a href="/login.html"
                class="bg-accent-cyan text-gray-900 font-bold text-sm px-4 py-1.5 rounded-lg hover:bg-cyan-400 transition flex items-center gap-1">
                <i class="fa-solid fa-right-to-bracket"></i> Login
            </a>
        `;
    }

    nav.appendChild(container);
}

/**
 * Downloads a PDF report from the backend.
 * @param {string} scanType - 'url' or 'file'
 * @param {object} scanData - The full scan result data
 * @param {string} [aiSummary] - Optional AI explanation text
 */
async function downloadReport(scanType, scanData, aiSummary) {
    const btn = event ? event.target.closest('button') : null;
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Generating...';
    }

    try {
        const payload = {
            scan_type: scanType,
            data: scanData
        };
        if (aiSummary) payload.ai_summary = aiSummary;

        const response = await fetch(`${API_BASE}/reports/create`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!response.ok) throw new Error('Report generation failed');

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `ThreatPulse_Report_${scanType}_${Date.now()}.pdf`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        a.remove();
    } catch (error) {
        alert('Failed to generate report: ' + error.message);
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-file-pdf"></i> Download PDF Report';
        }
    }
}

// Initialize auth UI on every page load
document.addEventListener('DOMContentLoaded', injectAuthUI);
