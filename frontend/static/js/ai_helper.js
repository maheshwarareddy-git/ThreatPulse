// Helper to call AI endpoint
async function fetchAIExplanation(type, data) {
    const resultArea = document.getElementById('resultArea');

    // Create or get modal container
    let modal = document.getElementById('aiModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'aiModal';
        modal.className = "fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center hidden p-4";
        modal.innerHTML = `
            <div class="bg-gray-900 border border-gray-700 rounded-2xl max-w-2xl w-full max-h-[80vh] flex flex-col shadow-2xl">
                <div class="p-6 border-b border-gray-800 flex justify-between items-center bg-gray-900/50 rounded-t-2xl">
                    <div class="flex items-center gap-3">
                        <div class="w-10 h-10 rounded-full bg-yellow-500/10 flex items-center justify-center">
                            <i class="fa-solid fa-robot text-yellow-500 text-xl"></i>
                        </div>
                        <div>
                            <h3 class="text-xl font-bold text-white">ThreatPulse AI</h3>
                            <p class="text-xs text-gray-400">Powered by Google Gemini</p>
                        </div>
                    </div>
                    <button onclick="closeAIModal()" class="text-gray-400 hover:text-white transition">
                        <i class="fa-solid fa-xmark text-xl"></i>
                    </button>
                </div>
                <div class="p-6 overflow-y-auto prose prose-invert max-w-none text-gray-300 leading-relaxed" id="aiContent">
                    <div class="flex flex-col items-center justify-center py-12 space-y-4">
                        <i class="fa-solid fa-circle-notch fa-spin text-4xl text-accent-cyan"></i>
                        <p class="animate-pulse">Analyzing security report...</p>
                    </div>
                </div>
            </div>
        `;
        document.body.appendChild(modal);
    }

    modal.classList.remove('hidden');
    document.getElementById('aiContent').innerHTML = `
        <div class="flex flex-col items-center justify-center py-12 space-y-4">
            <i class="fa-solid fa-circle-notch fa-spin text-4xl text-accent-cyan"></i>
            <p class="animate-pulse">Analyzing security report...</p>
        </div>
    `;

    try {
        const response = await fetch(`${API_BASE}/explain`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ scan_type: type, data: data })
        });

        if (!response.ok) throw new Error("AI Service Unavailable");

        const resData = await response.json();

        // Comprehensive Markdown Rendering
        let html = resData.explanation;

        // 1. Code blocks (``` ... ```) - must be processed FIRST before line-level replacements
        html = html.replace(/```(\w*)\n?([\s\S]*?)```/g, (match, lang, code) => {
            const escapedCode = code.trim()
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;');
            return `<div class="relative group my-3">
                <div class="flex items-center justify-between bg-gray-950 px-4 py-2 rounded-t-lg border border-gray-700 border-b-0">
                    <span class="text-xs text-gray-500 font-mono">${lang || 'config'}</span>
                    <button onclick="navigator.clipboard.writeText(this.closest('.group').querySelector('code').textContent); this.textContent='Copied!'; setTimeout(()=>this.textContent='Copy', 1500)" class="text-xs text-accent-cyan hover:text-white transition px-2 py-1 rounded bg-gray-800 hover:bg-gray-700">Copy</button>
                </div>
                <pre class="bg-gray-950 p-4 rounded-b-lg border border-gray-700 overflow-x-auto"><code class="text-green-400 text-sm font-mono">${escapedCode}</code></pre>
            </div>`;
        });

        // 2. Inline code (`...`)
        html = html.replace(/`([^`]+)`/g, '<code class="bg-gray-800 text-accent-cyan px-1.5 py-0.5 rounded text-sm font-mono">$1</code>');

        // 3. Headers
        html = html.replace(/^#### (.*$)/gim, '<h4 class="text-md font-bold text-gray-200 mt-3 mb-1">$1</h4>');
        html = html.replace(/^### (.*$)/gim, '<h3 class="text-lg font-bold text-white mt-4 mb-2">$1</h3>');
        html = html.replace(/^## (.*$)/gim, '<h2 class="text-xl font-bold text-white mt-6 mb-3 pb-2 border-b border-gray-700">$1</h2>');

        // 4. Bold and Italic
        html = html.replace(/\*\*(.*?)\*\*/g, '<strong class="text-white">$1</strong>');
        html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');

        // 5. Checkboxes
        html = html.replace(/^- \[ \] (.*$)/gim, '<div class="flex items-center gap-2 ml-4 my-1"><input type="checkbox" class="accent-accent-cyan w-4 h-4 rounded"> <span>$1</span></div>');
        html = html.replace(/^- \[x\] (.*$)/gim, '<div class="flex items-center gap-2 ml-4 my-1"><input type="checkbox" checked class="accent-green-500 w-4 h-4 rounded"> <span class="line-through text-gray-500">$1</span></div>');

        // 6. Bullet points
        html = html.replace(/^- (.*$)/gim, '<li class="ml-4 list-disc my-0.5">$1</li>');

        // 7. Numbered lists
        html = html.replace(/^\d+\. (.*$)/gim, '<li class="ml-4 list-decimal my-0.5">$1</li>');

        // 8. Line breaks
        html = html.replace(/\n/g, '<br>');

        document.getElementById('aiContent').innerHTML = html;

    } catch (error) {
        document.getElementById('aiContent').innerHTML = `
            <div class="text-center py-8">
                <i class="fa-solid fa-triangle-exclamation text-red-500 text-4xl mb-4"></i>
                <p class="text-red-400">Failed to generate explanation.</p>
                <p class="text-gray-500 text-xs mt-2">${error.message}</p>
            </div>
        `;
    }
}

function closeAIModal() {
    const modal = document.getElementById('aiModal');
    if (modal) modal.classList.add('hidden');
}
