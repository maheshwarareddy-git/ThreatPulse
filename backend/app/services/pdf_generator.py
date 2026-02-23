from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from io import BytesIO
from datetime import datetime
from typing import Dict, Any

class PDFGeneratorService:
    def generate_scan_report(self, scan_type: str, data: Dict[str, Any]) -> BytesIO:
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []

        # Title
        title_style = ParagraphStyle(
            'Title',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.darkblue,
            spaceAfter=20
        )
        story.append(Paragraph("ThreatPulse Security Report", title_style))
        story.append(Spacer(1, 12))

        # Metadata
        meta_style = styles["Normal"]
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        story.append(Paragraph(f"<b>Scan Type:</b> {scan_type.upper()}", meta_style))
        story.append(Paragraph(f"<b>Date:</b> {timestamp}", meta_style))
        
        target = data.get('target_url') or data.get('filename', 'Unknown Target')
        story.append(Paragraph(f"<b>Target:</b> {target}", meta_style))
        story.append(Spacer(1, 20))

        # Risk Score
        score = data.get('risk_score', 0)
        risk_color = colors.green
        if score > 70: risk_color = colors.red
        elif score > 30: risk_color = colors.orange
        
        story.append(Paragraph(f"<b>Risk Score:</b> <font color={risk_color}>{score}/100</font>", styles["Heading2"]))
        story.append(Spacer(1, 20))

        # Content based on scan type
        if scan_type == 'url':
            self._add_url_details(story, data, styles)
        elif scan_type == 'file':
            self._add_file_details(story, data, styles)

        # AI Explanation Section
        # (Assuming the AI explanation is passed in 'ai_summary' key if available, 
        # or we can leave a placeholder)
        if 'ai_summary' in data:
            story.append(Spacer(1, 20))
            story.append(Paragraph("AI Executive Summary", styles["Heading2"]))
            story.append(Paragraph(data['ai_summary'], styles["Normal"]))

        doc.build(story)
        buffer.seek(0)
        return buffer

    def _add_url_details(self, story, data, styles):
        # SSL
        story.append(Paragraph("SSL Certificate", styles["Heading3"]))
        ssl = data.get('ssl_info', {})
        ssl_data = [
            ["Valid", str(ssl.get('valid', False))],
            ["Issuer", ssl.get('issuer', 'N/A')],
            ["Days Remaining", str(ssl.get('days_remaining', 0))]
        ]
        t = Table(ssl_data, colWidths=[150, 300])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        story.append(t)
        story.append(Spacer(1, 12))

        # Ports
        story.append(Paragraph("Open Ports", styles["Heading3"]))
        ports = data.get('open_ports', [])
        if ports:
            story.append(Paragraph(", ".join(map(str, ports)), styles["Normal"]))
        else:
            story.append(Paragraph("No open ports detected.", styles["Normal"]))
        story.append(Spacer(1, 12))

        # Headers
        story.append(Paragraph("Missing Security Headers", styles["Heading3"]))
        headers = data.get('security_headers', {}).get('missing', [])
        for h in headers:
            story.append(Paragraph(f"- {h}", styles["Normal"]))

    def _add_file_details(self, story, data, styles):
        # Hashes
        story.append(Paragraph("File Fingerprints", styles["Heading3"]))
        hashes = data.get('hashes', {})
        for algo, val in hashes.items():
            story.append(Paragraph(f"<b>{algo.upper()}:</b> {val}", styles["Code"]))
        story.append(Spacer(1, 12))

        # VirusTotal
        story.append(Paragraph("VirusTotal Analysis", styles["Heading3"]))
        vt = data.get('virustotal', {})
        if 'malicious' in vt:
            story.append(Paragraph(f"Detections: {vt['malicious']} / {vt['malicious'] + vt.get('harmless',0)}", styles["Normal"]))
        else:
            story.append(Paragraph(f"Status: {vt.get('status', 'Unknown')}", styles["Normal"]))
        story.append(Spacer(1, 12))

        # YARA
        story.append(Paragraph("YARA Matches", styles["Heading3"]))
        yara = data.get('yara_matches', [])
        if yara:
            for m in yara:
                story.append(Paragraph(f"- Rule: {m.get('rule')}", styles["Normal"]))
        else:
            story.append(Paragraph("No YARA rules matched.", styles["Normal"]))

pdf_service = PDFGeneratorService()
