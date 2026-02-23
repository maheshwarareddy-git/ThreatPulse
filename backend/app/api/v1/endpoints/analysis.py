from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.file_analyzer import analyzer_service
import structlog

router = APIRouter()
logger = structlog.get_logger()

@router.post("/scan/file")
async def scan_file_endpoint(file: UploadFile = File(...)):
    """
    Analyzes an uploaded file for malware and suspicious content.
    Calculates hashes, checks VirusTotal, and runs YARA rules.
    """
    try:
        # Check Magic Bytes first to see if it's a ZIP
        await file.seek(0)
        header = await file.read(4)
        file_type = analyzer_service.get_magic_bytes_info(header)
        await file.seek(0)
        
        # We will scan this content (default to raw file bytes)
        content_to_scan = await file.read()
        filename_to_report = file.filename
        
        # If it's a zip file, try extracting it with 'infected' password
        if header.hex().upper().startswith("504B0304"):
            try:
                import io
                import pyzipper
                zip_data = io.BytesIO(content_to_scan)
                with pyzipper.AESZipFile(zip_data) as zf:
                    zf.setpassword(b"infected")
                    # Get the first file in the ZIP
                    first_file = zf.infolist()[0]
                    content_to_scan = zf.read(first_file.filename)
                    filename_to_report = f"{file.filename} -> {first_file.filename}"
                    file_type = f"Extracted from ZIP ({first_file.filename})"
            except Exception as e:
                logger.warning("zip_extraction_failed", error=str(e))
                # Fallback to scanning the ZIP itself if extraction fails
                pass 
                
        # 1. Calculate Hashes on the final target content
        import hashlib
        md5 = hashlib.md5(content_to_scan).hexdigest()
        sha1 = hashlib.sha1(content_to_scan).hexdigest()
        sha256 = hashlib.sha256(content_to_scan).hexdigest()
        hashes = {"md5": md5, "sha1": sha1, "sha256": sha256}
        
        # 4. Run YARA
        yara_matches = await analyzer_service.scan_yara(content_to_scan)
        
        # 5. Check VirusTotal (Async)
        vt_report = await analyzer_service.check_virustotal(hashes["sha256"])
        
        return {
            "filename": filename_to_report,
            "file_type": file_type,
            "hashes": hashes,
            "yara_matches": yara_matches,
            "virustotal": vt_report,
            "risk_score": calculate_file_risk(vt_report, yara_matches)
        }

    except Exception as e:
        logger.error("file_scan_error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

def calculate_file_risk(vt_report, yara_matches):
    score = 0
    
    # VT Logic
    if "malicious" in vt_report:
        malicious_count = vt_report["malicious"]
        if malicious_count > 0:
            score += 50 + (malicious_count * 5) # Base 50 + 5 per engine
    elif "status" in vt_report and vt_report["status"] == "clean":
        pass # No score added
        
    # YARA Logic
    score += len(yara_matches) * 20
    
    return min(score, 100)
