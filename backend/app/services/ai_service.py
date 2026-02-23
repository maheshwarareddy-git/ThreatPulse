import google.generativeai as genai
from app.core.config import settings
import structlog
import asyncio
from typing import Dict, Any

logger = structlog.get_logger()

class AIService:
    def __init__(self):
        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY, transport="rest")
            self.model = genai.GenerativeModel('gemini-1.5-flash-latest')
        else:
            logger.warning("google_api_key_missing", message="AI features will be disabled")
            self.model = None

    async def explain_scan_results(self, scan_type: str, data: Dict[str, Any]) -> str:
        """
        Generates a human-readable explanation for scan results using Gemini via REST.
        """
        if not settings.GEMINI_API_KEY:
            return "AI Explanation unavailable: API Key not configured."

        try:
            prompt = self._build_prompt(scan_type, data)
            
            # Use direct REST API call to bypass gRPC/asyncio issues on Windows
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={settings.GEMINI_API_KEY}"
            payload = {
                "contents": [{"parts": [{"text": prompt}]}]
            }
            
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers={"Content-Type": "application/json"}) as response:
                    if response.status == 200:
                        result = await response.json()
                        return result['candidates'][0]['content']['parts'][0]['text']
                    else:
                        error_text = await response.text()
                        logger.error("ai_api_error", status=response.status, error=error_text)
                        
                        try:
                            # Try to extract a clean error message from Google's JSON response
                            error_json = await response.json()
                            if "error" in error_json and "message" in error_json["error"]:
                                clean_message = error_json["error"]["message"]
                                return f"AI Error: {clean_message}"
                        except:
                            pass
                            
                        # Generic fallback
                        if response.status == 400:
                            return "AI API Error: Bad Request. The API key might be invalid or restricted."
                        elif response.status == 403:
                            return "AI API Error: Permission Denied. Check API key."
                        elif response.status == 429:
                            return "AI API Error: Quota exceeded. Too many requests."
                            
                        return "Failed to generate AI explanation. Please try again later."
                        
        except Exception as e:
            logger.error("ai_generation_failed", error=str(e))
            return "Failed to generate AI explanation. Please try again later."

    def _build_prompt(self, scan_type: str, data: Dict[str, Any]) -> str:
        if scan_type == "url":
            return f"""
            You are a senior cybersecurity consultant conducting a vulnerability assessment for a client.
            Analyze these website security scan results and provide a comprehensive security report with actionable remediation steps.
            
            === SCAN RESULTS ===
            Target: {data.get('target_url')}
            Risk Score: {data.get('risk_score')}/100 ({data.get('risk_level')})
            
            SSL Certificate:
            - Valid: {data.get('ssl_info', {}).get('valid')}
            - Issuer: {data.get('ssl_info', {}).get('issuer', 'Unknown')}
            - Days Until Expiry: {data.get('ssl_info', {}).get('days_remaining')} days
            
            Missing Security Headers: {', '.join(data.get('security_headers', {}).get('missing', []))}
            
            Open Ports Detected: {data.get('open_ports', [])}
            === END SCAN RESULTS ===
            
            Please provide the following structured report:
            
            ## 🔍 Executive Summary
            Give a 2-3 sentence high-level overview of the security posture. Be direct about the risk level.
            
            ## ⚠️ Vulnerabilities Found
            For EACH vulnerability detected (missing headers, open ports, SSL issues), provide:
            - **What it is**: Simple explanation anyone can understand
            - **Why it's dangerous**: What an attacker could do by exploiting this
            - **Severity**: CRITICAL / HIGH / MEDIUM / LOW
            
            ## 🛠️ Step-by-Step Remediation Guide
            For EACH vulnerability, provide the EXACT manual steps to fix it:
            
            ### For Missing Security Headers:
            - Show the exact header configuration to add
            - Provide config snippets for both **Apache (.htaccess)** and **Nginx (nginx.conf)**
            - Example: `Header always set X-Frame-Options "DENY"`
            
            ### For Open Ports:
            - Explain whether each open port is necessary or should be closed
            - Provide exact **firewall commands** (both `ufw` for Ubuntu and `iptables`)
            - Example: `sudo ufw deny 21/tcp`
            
            ### For SSL Issues:
            - If expiring soon: Provide exact **certbot renewal** commands
            - If invalid: Provide steps to obtain a free Let's Encrypt certificate
            - Example: `sudo certbot renew --dry-run`
            
            ## 📋 Security Checklist
            Provide a final checklist of all fixes in order of priority (most critical first).
            Use checkboxes like:
            - [ ] Fix item 1
            - [ ] Fix item 2
            
            Use markdown formatting throughout. Use code blocks (```) for all commands and config snippets so users can copy-paste them directly.
            Keep the language professional but accessible to someone with basic server administration knowledge.
            """
        elif scan_type == "file":
             return f"""
            Act as a malware analyst. Explain these file analysis results to a system administrator.
            
            File: {data.get('filename')}
            Type: {data.get('file_type')}
            VirusTotal Detections: {data.get('virustotal', {}).get('malicious', 0)} engines
            YARA Matches: {[m['rule'] for m in data.get('yara_matches', [])]}
            
            Please provide:
            1. **Verdict**: Is this file malicious, suspicious, or clean?
            2. **Analysis**: What specific threats (ransomware, trojan, etc.) does it resemble based on the indicators?
            3. **Action Plan**: Should they delete it, quarantine it, or ignore it?
            
            Use markdown formatting.
            """
        return "Explain these security results."

ai_service = AIService()
