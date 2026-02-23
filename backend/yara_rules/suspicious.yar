rule SuspiciousStrings {
    meta:
        description = "Detects common suspicious strings often used in malware"
        author = "ThreatPulse"
        date = "2026-02-18"
        severity = "MEDIUM"
        
    strings:
        $cmd = "cmd.exe" nocase
        $ps = "powershell" nocase
        $eval = "eval("
        $exec = "exec("
        $base64 = "base64_decode"
        $net = "System.Net.WebClient"
        
    condition:
        2 of them
}

rule PE_File {
    meta:
        description = "Detects Windows PE executables"
        severity = "INFO"
    
    strings:
        $mz = "MZ"
        
    condition:
        $mz at 0
}
