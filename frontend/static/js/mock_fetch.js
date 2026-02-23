const mockData = {
    "filename": "eicar_test.zip -> eicar.com.txt",
    "file_type": "Extracted from ZIP (eicar.com.txt)",
    "hashes": {
        "md5": "44d88612fea8a8f36de82e1278abb02f",
        "sha1": "3395856ce81f2b7382dee72602f798b642f14140",
        "sha256": "275a021bbfb6489e54d471899f7db9d1663fc695ec2fe2a2c4538aabf651fd0f"
    },
    "yara_matches": [
        { "rule": "SUSP_EICAR_Standard_Antivirus_Test_File" }
    ],
    "virustotal": {
        "malicious": 71,
        "suspicious": 0,
        "harmless": 0,
        "undetected": 5,
        "names": ["EICAR Test File", "EICAR-Test-File (not a virus)"],
        "tags": ["eicar", "test-file"]
    },
    "risk_score": 100
};

// Override fetch in this specific window to return mock data for testing
const originalFetch = window.fetch;
window.fetch = async function (url, options) {
    if (url.includes('/scan/file') && options.method === 'POST') {
        return new Response(JSON.stringify(mockData), {
            status: 200,
            headers: { 'Content-Type': 'application/json' }
        });
    }
    return originalFetch.apply(this, arguments);
};
