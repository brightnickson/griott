# GRIOT Architecture Document

## 1. System Architecture Overview

GRIOT uses a **modular monolithic architecture** for the MVP. This approach provides:
- Clear separation of concerns
- Simplified deployment and operations
- Easier development and testing
- Future migration path to microservices if needed

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend                             │
│                      (Next.js + React)                       │
└─────────────────────────────┬───────────────────────────────┘
                              │ HTTP/REST API
┌─────────────────────────────▼───────────────────────────────┐
│                      API Layer (FastAPI)                      │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐   │
│  │ Auth     │ │ Search   │ │ Leads    │ │ Exports      │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────┘   │
└─────────────────────────────┬───────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────┐
│                    Business Logic Layer                       │
│  ┌──────────────┐ ┌──────────────┐ ┌────────────────────┐   │
│  │ Query        │ │ Search       │ │ Lead               │   │
│  │ Intelligence │ │ Orchestration│ │ Intelligence       │   │
│  └──────────────┘ └──────────────┘ └────────────────────┘   │
│  ┌──────────────┐ ┌──────────────┐ ┌────────────────────┐   │
│  │ Source       │ │ Crawler      │ │ Information        │   │
│  │ Adapters     │ │ Engine       │ │ Extraction         │   │
│  └──────────────┘ └──────────────┘ └────────────────────┘   │
└─────────────────────────────┬───────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────┐
│                    Data Access Layer                         │
│  ┌──────────────┐ ┌──────────────┐ ┌────────────────────┐   │
│  │ SQLAlchemy    │ │ Redis        │ │ File Storage       │   │
│  │ ORM           │ │ Cache/Queue  │ │ (Source Evidence)  │   │
│  └──────────────┘ └──────────────┘ └────────────────────┘   │
└─────────────────────────────┬───────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────┐
│                    External Services                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐   │
│  │ Search   │ │ Business │ │ Public   │ │ AI Services  │   │
│  │ APIs     │ │ Directories│ Registries│ (Optional)    │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## 2. Component Architecture

### 2.1 Frontend Application

**Technology**: Next.js, React, TypeScript, Tailwind CX

**Responsibilities**:
- User interface rendering
- User interaction handling
- API communication
- State management
- Search progress polling
- Results display and filtering
- Export functionality

**Key Modules**:
- Dashboard
- Discover (search interface)
- Research History
- Leads management
- Sources configuration
- Exports
- Administration

### 2.2 API Layer

**Technology**: FastAPI, Pydantic

**Responsibilities**:
- HTTP request handling
- Input validation
- Authentication and authorisation
- Response formatting
- Error handling
- API documentation (OpenAPI)

**Endpoints**:
- `/api/v1/auth` - Authentication
- `/api/v1/searches` - Search management
- `/api/v1/leads` - Lead management
- `/api/v1/exports` - Export management
- `/api/v1/users` - User management (admin)
- `/api/v1/sources` - Source configuration (admin)

### 2.3 Query Intelligence Module

**Location**: `backend/app/discovery/`

**Responsibilities**:
- Natural-language query parsing
- Intent extraction
- Entity recognition
- Query structuring
- Query validation

**Components**:
- `query_parser.py` - Parse natural language queries
- `query_validator.py` - Validate structured queries
- `intent_classifier.py` - Classify search intent
- `entity_extractor.py` - Extract entities (industry, location, etc.)

### 2.4 Source Discovery Engine

**Location**: `backend/app/sources/`

**Responsibilities**:
- Source adapter management
- Search execution across sources
- Result normalisation
- Source health monitoring
- Rate limiting

**Components**:
- `base_source.py` - Abstract base class for all sources
- `search_engine_source.py` - Search engine API adapter
- `directory_source.py` - Business directory adapter
- `registry_source.py` - Public registry adapter
- `source_manager.py` - Source orchestration
- `rate_limiter.py` - Per-source rate limiting

**Source Interface**:
```python
class SearchSource:
    async def search(self, query: SearchQuery, filters: Dict) -> SearchResult:
        """Execute search and return normalised results"""
        pass
    
    async def health_check(self) -> bool:
        """Check if source is accessible"""
        pass
    
    def get_source_info(self) -> SourceInfo:
        """Return source metadata"""
        pass
```

### 2.5 Web Crawling Engine

**Location**: `backend/app/crawler/`

**Responsibilities**:
- URL validation and sanitisation
- Web page retrieval
- HTML parsing
- JavaScript rendering (Playwright)
- PDF extraction
- Link discovery
- Robots.txt compliance
- SSRF protection

**Components**:
- `url_validator.py` - URL validation and SSRF protection
- `http_client.py` - HTTP client with retry logic
- `html_parser.py` - HTML parsing with BeautifulSoup
- `js_renderer.py` - JavaScript rendering with Playwright
- `pdf_extractor.py` - PDF text extraction with PyMuPDF
- `link_discovery.py` - Internal link discovery
- `robots_checker.py` - Robots.txt compliance
- `crawler.py` - Main crawler orchestration
- `rate_limiter.py` - Per-domain rate limiting

**SSRF Protection**:
- Block localhost (127.0.0.0/8)
- Block private IP ranges (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16)
- Block cloud metadata endpoints (169.254.169.254)
- Block internal organisation networks (configurable)
- DNS rebinding protection

### 2.6 Information Extraction Module

**Location**: `backend/app/extraction/`

**Responsibilities**:
- Business information extraction
- Contact information extraction
- Structured data extraction
- AI-assisted extraction for complex content
- Source provenance tracking

**Components**:
- `business_extractor.py` - Extract business information
- `contact_extractor.py` - Extract contact details
- `structured_extractor.py` - Extract structured data (JSON-LD, etc.)
- `ai_extractor.py` - LLM-based extraction
- `provenance_tracker.py` - Track source of each extracted field
- `extraction_validator.py` - Validate extracted data

**Extraction Strategy**:
1. Deterministic extraction first (regex, structured data)
2. LLM-based extraction for complex/unstructured content
3. Validation and confidence scoring
4. Source attribution for all fields

### 2.7 Lead Intelligence Engine

**Location**: `backend/app/intelligence/`

**Responsibilities**:
- Business identification
- Deduplication
- Lead enrichment
- Classification
- Lead scoring
- Source attribution

**Components**:
- `business_identifier.py` - Identify unique businesses
- `deduplicator.py` - Detect duplicate records
- `enricher.py` - Enrich leads from multiple sources
- `classifier.py` - Classify by industry, location, etc.
- `scorer.py` - Calculate lead scores
- `source_attribution.py` - Attribute sources to leads

**Deduplication Strategy**:
- Normalise business names
- Match by website domain
- Match by contact details
- Match by location + industry
- Similarity scoring with configurable thresholds
- Manual review for ambiguous cases

**Lead Scoring**:
```python
# Configurable weights
scoring_criteria = {
    "industry_match": 0.25,
    "geographic_match": 0.20,
    "business_activity": 0.15,
    "website_opportunity": 0.20,
    "contact_availability": 0.10,
    "information_completeness": 0.10
}
```

### 2.8 Database Layer

**Location**: `backend/app/database/`

**Technology**: PostgreSQL, SQLAlchemy, Alembic

**Responsibilities**:
- Data persistence
- Query optimisation
- Transaction management
- Migration management

**Components**:
- `models.py` - SQLAlchemy models
- `session.py` - Database session management
- `repositories/` - Repository pattern for data access
- `migrations/` - Alembic migrations

### 2.9 Background Workers

**Location**: `backend/app/workers/`

**Technology**: Celery, Redis

**Responsibilities**:
- Asynchronous search execution
- Crawling job processing
- Extraction job processing
- Export job processing

**Components**:
- `search_worker.py` - Execute search jobs
- `crawl_worker.py` - Execute crawl jobs
- `extraction_worker.py` - Execute extraction jobs
- `export_worker.py` - Execute export jobs

### 2.10 Export Engine

**Location**: `backend/app/exports/`

**Responsibilities**:
- CSV export generation
- Excel export generation
- PDF report generation
- Source information inclusion

**Components**:
- `csv_exporter.py` - CSV export
- `excel_exporter.py` - Excel export
- `pdf_exporter.py` - PDF reports
- `export_manager.py` - Export orchestration

### 2.11 Authentication and Authorisation

**Location**: `backend/app/core/`

**Responsibilities**:
- User authentication
- Password hashing
- Session management
- JWT token generation
- Role-based access control
- Permission checking

**Components**:
- `security.py` - Password hashing and JWT
- `auth.py` - Authentication logic
- `dependencies.py` - FastAPI auth dependencies
- `permissions.py` - Permission checking

**Roles**:
- ADMINISTRATOR - Full system access
- RESEARCHER - Create and execute searches
- ANALYST - Review and analyse leads
- VIEWER - Read-only access

## 3. Data Flow

### Search Request Flow

```
1. User submits search query (Frontend)
   ↓
2. POST /api/v1/searches (API Layer)
   ↓
3. Validate and parse query (Query Intelligence)
   ↓
4. Create search job record (Database)
   ↓
5. Queue background job (Celery)
   ↓
6. Return job ID to frontend (API Layer)
   ↓
7. Frontend polls for status
   ↓
8. Background worker executes:
   a. Identify relevant sources (Source Discovery)
   b. Execute searches across sources (Source Adapters)
   c. Collect candidate URLs
   d. Queue crawl jobs for URLs
   ↓
9. Crawl workers:
   a. Validate URLs (URL Validator)
   b. Retrieve pages (HTTP Client)
   c. Parse content (HTML Parser / JS Renderer)
   d. Extract text and metadata
   e. Store source documents
   ↓
10. Extraction workers:
    a. Extract business information (Extraction)
    b. Extract contact details
    c. Validate and normalise
    ↓
11. Lead Intelligence:
    a. Identify unique businesses
    b. Deduplicate records
    c. Enrich from multiple sources
    d. Classify and score
    e. Store final leads
    ↓
12. Update search job status
    ↓
13. Frontend displays results
```

## 4. Security Architecture

### 4.1 Authentication
- Password hashing with bcrypt
- JWT tokens for API authentication
- Token expiration and refresh
- Secure session storage

### 4.2 Authorisation
- Role-based access control (RBAC)
- Permission checks on all endpoints
- Resource-level ownership checks

### 4.3 Network Security
- SSRF protection in crawler
- Private IP range blocking
- DNS rebinding protection
- Rate limiting per source
- Request timeouts

### 4.4 Data Security
- SQL injection prevention (parameterised queries)
- Input validation on all endpoints
- Environment-based secrets
- Audit logging for sensitive operations

### 4.5 Compliance
- Robots.txt compliance
- Website terms respect
- Access restriction respect
- Data retention policies

## 5. Scalability Considerations

### Current MVP Design
- Single application instance
- PostgreSQL database
- Redis for caching and queue
- Configurable worker concurrency

### Future Scaling Paths
1. **Horizontal scaling**: Deploy multiple API instances behind load balancer
2. **Worker scaling**: Increase Celery worker count
3. **Database scaling**: Read replicas, connection pooling
4. **Cache scaling**: Redis cluster
5. **Service decomposition**: Extract modules to microservices if needed

## 6. Deployment Architecture

### Development Environment
- Docker Compose
- Local PostgreSQL
- Local Redis
- Hot-reload for development

### Production Environment
- Docker containers
- Managed PostgreSQL (e.g., RDS)
- Managed Redis (e.g., ElastiCache)
- Environment-based configuration
- Health checks
- Logging aggregation
- Monitoring

## 7. Error Handling Strategy

### API Errors
- Standardised error response format
- Appropriate HTTP status codes
- User-friendly error messages
- Detailed error logging

### Background Job Errors
- Retry with exponential backoff
- Dead letter queue for failed jobs
- Error notifications
- Job status tracking

### Source Errors
- Graceful degradation
- Source health monitoring
- Automatic source disabling on repeated failures
- Manual source re-enablement

## 8. Monitoring and Observability

### Metrics to Track
- Search execution time
- Source success rates
- Crawl success rates
- Extraction accuracy
- Lead discovery rates
- API response times
- Error rates

### Logging Strategy
- Structured logging
- Log levels (DEBUG, INFO, WARNING, ERROR)
- Request/response logging
- Background job logging
- Source activity logging

## 9. Technology Rationale

### Why FastAPI?
- Modern Python web framework
- Automatic OpenAPI documentation
- Built-in validation with Pydantic
- Async support for I/O operations
- Excellent performance

### Why PostgreSQL?
- ACID compliance
- Complex query support
- JSON field support for flexible schemas
- Excellent reliability
- Mature ecosystem

### Why Celery + Redis?
- Proven background job processing
- Reliable task queue
- Good monitoring tools
- Easy to scale workers

### Why Scrapy?
- Specialised crawling framework
- Built-in rate limiting
- Request scheduling
- Middleware support
- Extensible architecture

### Why Playwright?
- Modern JavaScript rendering
- Better performance than Selenium
- Headless browser support
- Cross-browser support

### Why Next.js?
- React framework with excellent DX
- Server-side rendering
- API routes for backend integration
- Excellent performance
- Strong community
