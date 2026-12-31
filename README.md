# GRIOT

**Internal Lead Generation and Web Intelligence Platform**

GRIOT is an intelligent platform that enables organisations to discover potential business leads and valuable information from a wide range of internet sources through a unified search interface.

## Vision

**Search beyond the obvious. Discover opportunities. Return actionable intelligence.**

## Overview

GRIOT automates the discovery process by:
- Understanding natural-language search requests
- Searching across multiple internet sources
- Crawling accessible websites
- Extracting structured business information
- Identifying unique leads
- Providing supporting source evidence
- Enabling export and analysis

## Technology Stack

### Backend
- **Framework**: FastAPI (Python)
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy with async support
- **Crawling**: Scrapy, HTTPX, BeautifulSoup, Playwright
- **Background Jobs**: Celery + Redis
- **Authentication**: JWT with bcrypt password hashing

### Frontend
- **Framework**: Next.js (React)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **State Management**: Zustand
- **HTTP Client**: Axios

### Infrastructure
- **Containerization**: Docker
- **Orchestration**: Docker Compose (development)

## Project Structure

```
griot/
├── backend/                 # Python FastAPI backend
│   ├── app/
│   │   ├── main.py         # FastAPI application entry point
│   │   ├── api/            # API endpoints
│   │   ├── core/           # Core configuration and security
│   │   ├── discovery/      # Query intelligence
│   │   ├── sources/        # Source adapters
│   │   ├── crawler/        # Web crawling engine
│   │   ├── extraction/     # Information extraction
│   │   ├── intelligence/   # Lead intelligence engine
│   │   ├── database/       # Database models
│   │   ├── workers/        # Background workers
│   │   └── exports/        # Export functionality
│   ├── tests/              # Backend tests
│   ├── requirements.txt    # Python dependencies
│   └── Dockerfile          # Backend container
│
├── frontend/               # Next.js frontend
│   ├── src/
│   │   ├── app/           # Next.js app directory
│   │   ├── components/    # React components
│   │   ├── lib/           # Utilities and API client
│   │   ├── store/         # State management
│   │   └── types/         # TypeScript types
│   ├── package.json       # Node dependencies
│   └── Dockerfile         # Frontend container
│
├── infrastructure/        # Deployment configuration
│   └── docker-compose.yml # Development orchestration
│
├── docs/                  # Documentation
│   ├── PRD.md            # Product Requirements Document
│   ├── ARCHITECTURE.md   # System Architecture
│   ├── DATABASE_SCHEMA.md# Database Schema
│   └── API_SPECIFICATION.md# API Documentation
│
└── README.md             # This file
```

## Public Deployment

The initial Vercel + Render deployment layout and required environment variables are documented in [docs/DEPLOYMENT_VERCEL_RENDER.md](docs/DEPLOYMENT_VERCEL_RENDER.md). Render resources are described in the root `render.yaml` Blueprint.

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)
- Node.js 20+ (for local development)
- PostgreSQL 15+ (if not using Docker)
- Redis 7+ (if not using Docker)

### Quick Start with Docker Compose

1. Clone the repository:
```bash
git clone <repository-url>
cd griot
```

2. Create environment file:
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. Start all services:
```bash
cd infrastructure
docker-compose up -d
```

4. Access the applications:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/api/docs

### Local Development Setup

#### Backend

1. Navigate to backend directory:
```bash
cd backend
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp ../.env.example .env
# Edit .env with your configuration
```

5. Run database migrations (when implemented):
```bash
alembic upgrade head
```

6. Start the development server:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Set up environment variables:
```bash
cp ../.env.example .env.local
# Edit .env.local with your configuration
```

4. Start the development server:
```bash
npm run dev
```

## Documentation

- [Product Requirements Document](docs/PRD.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [API Specification](docs/API_SPECIFICATION.md)

## Development Phases

### Phase 1: Project Foundation (In Progress)
- [x] Project structure
- [x] Backend FastAPI setup
- [x] Frontend Next.js setup
- [x] Database models
- [x] Docker Compose configuration
- [ ] Database migrations
- [ ] Authentication system

### Phase 2: Search and Source Discovery
- [ ] Query parsing and interpretation
- [ ] Source adapter architecture
- [ ] Initial source integrations
- [ ] Search orchestration
- [ ] Background job processing

### Phase 3: Crawling and Extraction
- [ ] URL validation and SSRF protection
- [ ] Web crawler implementation
- [ ] HTML and PDF extraction
- [ ] Business information extraction

### Phase 4: Lead Intelligence
- [ ] Deduplication logic
- [ ] Lead enrichment
- [ ] Classification
- [ ] Lead scoring

### Phase 5: Frontend and Exports
- [ ] Dashboard implementation
- [ ] Search interface
- [ ] Results display
- [ ] Export functionality

### Phase 6: Testing and Hardening
- [ ] Unit tests
- [ ] Integration tests
- [ ] End-to-end tests
- [ ] Security testing

## Security Considerations

- All passwords are hashed using bcrypt
- JWT tokens for API authentication
- Role-based access control (RBAC)
- SSRF protection in crawler
- Input validation on all endpoints
- SQL injection prevention via parameterized queries
- Environment-based secrets

## Compliance

- Respects robots.txt directives
- Website terms compliance
- Access restriction respect
- Ghanaian data-protection requirements

## License

Internal use only.

## Support

For issues, questions, or contributions, please contact the development team.
