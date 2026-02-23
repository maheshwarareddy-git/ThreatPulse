<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge&logo=python" />
  <img src="https://img.shields.io/badge/FastAPI-0.109-009688?style=for-the-badge&logo=fastapi" />
  <img src="https://img.shields.io/badge/TailwindCSS-3.x-38BDF8?style=for-the-badge&logo=tailwindcss" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" />
</p>

# 🛡️ ThreatPulse — AI-Powered Cyber Threat Intelligence Platform

**ThreatPulse** is a full-stack, production-grade cybersecurity platform that combines real-time threat analysis, malware detection, and AI-powered explanations into a single unified dashboard. Built as a portfolio-quality project demonstrating modern web development, async programming, and security engineering.

---

## ✨ Features

| Module | Description |
|--------|-------------|
| **🌐 URL Scanner** | SSL certificate validation, HTTP security header analysis, async port scanning, WHOIS/IP geolocation, and aggregated risk scoring |
| **📁 File Threat Analyzer** | Streaming file hashing (MD5/SHA1/SHA256), magic byte detection, VirusTotal API integration, and YARA rule matching |
| **🗺️ Live Attack Map** | Real-time WebSocket-powered global attack visualization using Leaflet.js with animated threat markers and Chart.js analytics |
| **🤖 AI Explainer** | Google Gemini API integration providing natural-language security explanations for scan results |
| **📄 PDF Reports** | Professional PDF report generation via ReportLab with risk scores, detailed findings, and AI summaries |
| **🔐 Authentication** | JWT-based stateless authentication with bcrypt password hashing and protected API routes |
| **📜 Scan History** | Persistent scan history with pagination, filtering, detail view, and per-entry PDF export |

---

## 🏗️ Architecture

```mermaid
graph TB
    subgraph Frontend
        A[Landing Page] --> B[URL Scanner]
        A --> C[File Analyzer]
        A --> D[Live Dashboard]
        A --> E[Scan History]
        A --> F[Login/Register]
    end

    subgraph Backend ["FastAPI Backend"]
        G[API Router v1]
        G --> H[Scanner Endpoint]
        G --> I[Analysis Endpoint]
        G --> J[Dashboard WebSocket]
        G --> K[Auth Endpoints]
        G --> L[Reports Endpoint]
        G --> M[History Endpoint]
        G --> N[AI Explain Endpoint]
    end

    subgraph Services
        H --> O[SSL Checker]
        H --> P[Header Checker]
        H --> Q[Port Scanner - Async]
        I --> R[File Analyzer]
        I --> S[VirusTotal API]
        I --> T[YARA Engine]
        N --> U[Gemini AI]
        L --> V[PDF Generator]
    end

    subgraph Data
        W[(SQLite / PostgreSQL)]
        X[User Model]
        Y[ScanHistory Model]
    end

    K --> W
    M --> W

    style Frontend fill:#0a0e1a,stroke:#00d4ff,color:#fff
    style Backend fill:#111827,stroke:#00d4ff,color:#fff
    style Services fill:#1f2937,stroke:#00ff88,color:#fff
    style Data fill:#1f2937,stroke:#ff4444,color:#fff
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.11, FastAPI, Uvicorn, SQLModel, SQLAlchemy (Async) |
| **Frontend** | HTML5, TailwindCSS, Vanilla JS (ES6+), Leaflet.js, Chart.js |
| **Database** | SQLite (dev) / PostgreSQL (production-ready) |
| **Auth** | JWT (python-jose), bcrypt (passlib), OAuth2 |
| **AI** | Google Gemini API (generative AI) |
| **Security APIs** | VirusTotal, AbuseIPDB, Google Safe Browsing |
| **PDF** | ReportLab |
| **Deployment** | Docker, Render, Gunicorn/Uvicorn |

---

## 📂 Project Structure

```
threatpulse/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py              # Auth dependency (get_current_user)
│   │   │   └── v1/
│   │   │       ├── api.py            # Central API router
│   │   │       └── endpoints/
│   │   │           ├── auth.py       # Login / Register
│   │   │           ├── scanner.py    # URL scan endpoint
│   │   │           ├── analysis.py   # File scan endpoint
│   │   │           ├── dashboard.py  # WebSocket attack feed
│   │   │           ├── explain.py    # AI explanation
│   │   │           ├── reports.py    # PDF generation
│   │   │           ├── history.py    # Scan history CRUD
│   │   │           └── health.py     # Health check
│   │   ├── core/
│   │   │   ├── config.py            # Pydantic Settings
│   │   │   ├── database.py          # Async SQLite engine
│   │   │   ├── security.py          # JWT + bcrypt
│   │   │   ├── exceptions.py        # Global error handlers
│   │   │   └── logging.py           # Structured logging
│   │   ├── models/
│   │   │   ├── user.py              # User SQLModel
│   │   │   └── scan_history.py      # ScanHistory SQLModel
│   │   ├── schemas/
│   │   │   └── scan.py              # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── ssl_checker.py       # SSL certificate analysis
│   │   │   ├── header_checker.py    # HTTP security headers
│   │   │   ├── port_scanner.py      # Async port scanner
│   │   │   ├── url_scanner.py       # Orchestrates URL scan
│   │   │   ├── file_analyzer.py     # Hashing, YARA, VirusTotal
│   │   │   ├── ai_service.py        # Gemini AI client
│   │   │   ├── pdf_generator.py     # ReportLab PDF service
│   │   │   └── attack_simulator.py  # Simulated attack data
│   │   └── main.py                  # FastAPI app factory
│   ├── yara_rules/
│   │   └── suspicious.yar           # YARA detection rules
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── index.html                   # Landing page
│   ├── scan_url.html                # URL scanner UI
│   ├── scan_file.html               # File analyzer UI
│   ├── dashboard.html               # Live attack map
│   ├── history.html                 # Scan history UI
│   ├── login.html                   # Auth UI
│   └── static/
│       ├── css/
│       ├── js/
│       │   ├── scanner.js           # URL scan logic + history save
│       │   ├── analysis.js          # File scan logic + history save
│       │   ├── dashboard.js         # WebSocket + Leaflet + Chart.js
│       │   ├── auth.js              # JWT auth helpers
│       │   └── ai_helper.js         # AI explain integration
│       └── img/
├── Dockerfile
├── .dockerignore
├── Procfile                         # Render/Heroku start command
├── render.yaml                      # Render deployment config
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.11+**
- **pip** (Python package manager)
- API keys (optional — features degrade gracefully without them)

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/threatpulse.git
cd threatpulse
```

### 2. Set Up Environment

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with your values:

```env
SECRET_KEY=your-secure-random-key
DEBUG=True
GEMINI_API_KEY=your-gemini-api-key
VIRUSTOTAL_API_KEY=your-virustotal-api-key
ABUSEIPDB_API_KEY=your-abuseipdb-key
```

### 4. Run the Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** in your browser.

---

## 🐳 Docker Deployment

```bash
# Build the image
docker build -t threatpulse .

# Run the container
docker run -p 8000:8000 \
  -e SECRET_KEY=your-secret-key \
  -e GEMINI_API_KEY=your-key \
  threatpulse
```

---

## ☁️ Deploy to Render

1. Push your code to GitHub
2. Create a **New Web Service** on [Render](https://render.com)
3. Connect your repository
4. Render will auto-detect the `render.yaml` configuration
5. Add your API keys as environment variables in the Render dashboard

---

## 📡 API Reference

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/v1/scan/url` | ❌ | Scan a URL for security vulnerabilities |
| `POST` | `/api/v1/scan/file` | ❌ | Upload and analyze a file for malware |
| `POST` | `/api/v1/explain` | ❌ | Get AI explanation for scan results |
| `POST` | `/api/v1/reports/create` | ❌ | Generate a PDF report from scan data |
| `POST` | `/api/v1/auth/register` | ❌ | Create a new user account |
| `POST` | `/api/v1/auth/login` | ❌ | Login and receive JWT token |
| `GET`  | `/api/v1/history` | ✅ | Get user's scan history (paginated) |
| `POST` | `/api/v1/history` | ✅ | Save a scan result to history |
| `DELETE` | `/api/v1/history/{id}` | ✅ | Delete a scan history entry |
| `WS`   | `/api/v1/ws/attacks` | ❌ | Real-time attack feed (WebSocket) |
| `GET`  | `/api/v1/health` | ❌ | System health check |

---

## 🔑 Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | ✅ | JWT signing key (use a strong random string) |
| `DEBUG` | ❌ | Enable debug mode (`True`/`False`, default: `False`) |
| `DATABASE_URL` | ❌ | Database connection string (default: SQLite) |
| `GEMINI_API_KEY` | ❌ | Google Gemini API key for AI explanations |
| `VIRUSTOTAL_API_KEY` | ❌ | VirusTotal API key for malware lookups |
| `ABUSEIPDB_API_KEY` | ❌ | AbuseIPDB key for IP reputation |
| `GOOGLE_SAFE_BROWSING_KEY` | ❌ | Safe Browsing API key |
| `BACKEND_CORS_ORIGINS` | ❌ | Comma-separated allowed origins |

---

## 🧪 Professional Architecture Highlights

- **Service Layer Pattern** — Business logic separated from API routes (`app/services/`)
- **Async Concurrency** — `asyncio.gather` for parallel SSL, port, and header checks
- **Type Safety** — Pydantic models enforce strict request/response validation
- **Streaming I/O** — File hashing handles large files without RAM spikes
- **Real-time Data** — WebSocket-based attack feed (not polling)
- **Structured Logging** — `structlog` for JSON-formatted, queryable logs
- **Graceful Degradation** — Missing API keys disable features, not the app

---

## 📝 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

<p align="center">
  Built with ❤️ for cybersecurity by <strong>ThreatPulse Team</strong>
</p>
