import hashlib
try:
    import yara
    YARA_AVAILABLE = True
except ImportError:
    YARA_AVAILABLE = False
import os
import aiohttp
import structlog
from typing import List, Dict, Any, Tuple
from fastapi import UploadFile
from app.core.config import settings

logger = structlog.get_logger()

# Constants
CHUNK_SIZE = 65536  # 64KB
VT_API_URL = "https://www.virustotal.com/api/v3/files"
YARA_RULES_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "yara_rules")

class FileAnalyzerService:
    def __init__(self):
        self.rules = self._compile_yara_rules()

    def _compile_yara_rules(self):
        """Compiles all .yar files in the yara_rules directory."""
        filepaths = {}
        if not os.path.exists(YARA_RULES_PATH):
            logger.warning("yara_rules_dir_missing", path=YARA_RULES_PATH)
            return None
            
        for filename in os.listdir(YARA_RULES_PATH):
            if filename.endswith(".yar"):
                filepaths[filename] = os.path.join(YARA_RULES_PATH, filename)
        
        if not filepaths:
            return None

        if not YARA_AVAILABLE:
            logger.warning("yara_not_installed", message="YARA Python module not found. Skipping rule compilation.")
            return None

        try:
            return yara.compile(filepaths=filepaths)
        except Exception as e:
            logger.error("yara_compilation_failed", error=str(e))
            return None

    async def calculate_hashes(self, file: UploadFile) -> Dict[str, str]:
        """Calculates MD5, SHA1, and SHA256 hashes of the file stream."""
        md5 = hashlib.md5()
        sha1 = hashlib.sha1()
        sha256 = hashlib.sha256()
        
        # Reset file pointer
        await file.seek(0)
        
        while chunk := await file.read(CHUNK_SIZE):
            md5.update(chunk)
            sha1.update(chunk)
            sha256.update(chunk)
            
        # Reset file pointer for subsequent operations
        await file.seek(0)
        
        return {
            "md5": md5.hexdigest(),
            "sha1": sha1.hexdigest(),
            "sha256": sha256.hexdigest()
        }

    async def check_virustotal(self, file_hash: str) -> Dict[str, Any]:
        """Queries VirusTotal API for the file hash."""
        if not settings.VIRUSTOTAL_API_KEY:
            return {"error": "API key not configured", "status": "skipped"}

        headers = {"x-apikey": settings.VIRUSTOTAL_API_KEY}
        url = f"{VT_API_URL}/{file_hash}"

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        attributes = data["data"]["attributes"]
                        stats = attributes["last_analysis_stats"]
                        return {
                            "malicious": stats["malicious"],
                            "suspicious": stats["suspicious"],
                            "harmless": stats["harmless"],
                            "undetected": stats["undetected"],
                            "names": attributes.get("names", []),
                            "tags": attributes.get("tags", []),
                            "signature_info": attributes.get("signature_info")
                        }
                    elif response.status == 404:
                        return {"status": "clean", "message": "File not found in VirusTotal database"}
                    else:
                        logger.warning("vt_api_error", status=response.status)
                        return {"error": f"VirusTotal API Error: {response.status}"}
        except Exception as e:
            logger.error("vt_request_failed", error=str(e))
            return {"error": str(e)}

    async def scan_yara(self, file_content: bytes) -> List[Dict[str, Any]]:
        """Scans the file content against compiled YARA rules."""
        if not self.rules:
            return []
            
        try:
            matches = self.rules.match(data=file_content)
            results = []
            for match in matches:
                results.append({
                    "rule": match.rule,
                    "tags": match.tags,
                    "namespace": match.namespace,
                    "meta": match.meta
                })
            return results
        except Exception as e:
            logger.error("yara_scan_failed", error=str(e))
            return []

    def get_magic_bytes_info(self, header: bytes) -> str:
        """Simple magic bytes check."""
        hex_header = header.hex().upper()
        if hex_header.startswith("4D5A"):
            return "Windows PE Executable (EXE/DLL)"
        elif hex_header.startswith("7F454C46"):
            return "ELF Executable"
        elif hex_header.startswith("25504446"):
            return "PDF Document"
        elif hex_header.startswith("504B0304"):
            return "ZIP Archive / Office Doc"
        return "Unknown Binary"

analyzer_service = FileAnalyzerService()
