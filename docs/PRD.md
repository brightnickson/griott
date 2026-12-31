# GRIOT Product Requirements Document

## 1. Product Overview

### Product Name
GRIOT

### Product Category
Internal Lead Generation and Web Intelligence Platform

### Product Vision
Build an intelligent platform that enables an organisation to discover potential business leads and valuable information from a wide range of internet sources through a unified search interface.

### Core Philosophy
**Search beyond the obvious. Discover opportunities. Return actionable intelligence.**

## 2. Problem Statement

Organisations spend significant time and effort manually researching potential customers, business opportunities, and relevant information across multiple disconnected sources. This process is:
- Time-consuming and repetitive
- Prone to missing relevant opportunities
- Difficult to scale
- Lacks systematic source attribution
- Hard to track and audit

## 3. Solution

GRIOT automates the discovery process by:
1. Understanding natural-language search requests
2. Searching across multiple internet sources
3. Crawling accessible websites
4. Extracting structured business information
5. Identifying unique leads
6. Providing supporting source evidence
7. Enabling export and analysis

## 4. Target Users

### Primary Users
- **Researchers**: Initiate searches and discover leads
- **Analysts**: Review and analyse discovered information
- **Administrators**: Manage users, permissions, and system configuration

### Secondary Users
- **Viewers**: Access authorised searches and results

## 5. Core Use Cases

### Primary Use Case
A user submits: "Find 100 construction companies in Ghana that have publicly available business contact information and may need professional website development."

GRIOT:
- Interprets the request
- Identifies target industry and geography
- Generates multiple search strategies
- Searches relevant web sources and directories
- Discovers candidate businesses
- Visits relevant publicly accessible websites
- Extracts company information
- Identifies available contact details
- Determines whether the business has a website
- Consolidates duplicate records
- Evaluates lead relevance
- Returns structured results with source references
- Allows export to Excel or CSV

## 6. Functional Requirements

### Module 1: Search and Query Intelligence
- Natural-language search interface
- Structured query representation
- Query interpretation and parsing
- Entity type extraction
- Industry identification
- Geographic scope detection
- Required attribute specification
- Keyword extraction
- Configurable result count

### Module 2: Source Discovery Engine
- Conventional search source integration
- Business directory integration
- Public company registry access
- Public procurement portal integration
- Industry-specific website support
- Public document repository access
- Authorised restricted source integration
- Source adapter architecture
- Common interface for all sources
- Source health monitoring
- Rate limiting per source
- Failure handling

### Module 3: Web Crawling and Scraping
- URL validation
- Static website retrieval
- Dynamic website support (JavaScript rendering)
- HTML parsing
- PDF text extraction
- Metadata extraction
- Internal link discovery
- Configurable crawling depth
- Per-domain request limits
- Request timeouts
- Retry policies
- Concurrent worker limits
- Caching
- User-agent identification
- Robots.txt compliance
- SSRF protection

### Module 4: Information Extraction
- Business name extraction
- Company description extraction
- Industry classification
- Location extraction
- Contact information extraction (email, phone)
- Website extraction
- Social media profile extraction
- Service and product extraction
- Public business identifier extraction
- Structured output validation
- Source provenance tracking
- Information type classification (observed, classified, inferred, unverified)

### Module 5: Lead Intelligence Engine
- Business identification
- Deduplication using multiple attributes
- Lead enrichment from multiple sources
- Industry classification
- Geographic classification
- Service classification
- Configurable lead scoring
- Score explanation
- Supporting evidence tracking

### Module 6: Results and Export
- Structured business table display
- Search within results
- Sorting capabilities
- Industry filtering
- Location filtering
- Lead score filtering
- Individual lead profile view
- Source reference viewing
- Missing information display
- Lead review marking
- Search result saving
- CSV export
- Excel XLSX export
- Source information inclusion in exports

### Module 7: Internal User Management
- Secure authentication
- Role-based access control
- User management
- Permission management
- Source integration management
- System configuration
- Activity auditing

## 7. Non-Functional Requirements

### Performance
- Search requests should not block the API
- Background job processing for long-running operations
- Progress tracking for long-running searches
- Configurable concurrent worker limits

### Security
- Secure password hashing
- Secure session handling
- Role-based access control
- Environment-based secrets
- API rate limiting
- Input validation
- SQL injection protection
- SSRF prevention
- Crawling limits
- Secure file handling
- Audit logging

### Reliability
- Graceful handling of source failures
- Retry policies for transient failures
- Database transaction integrity
- Migration version control

### Scalability
- Modular architecture for easy source addition
- Configurable resource limits
- Background job queue

### Compliance
- Website terms respect
- Robots.txt compliance
- Access restriction respect
- Privacy regulation compliance
- Copyright requirement compliance
- Ghanaian data-protection requirement compliance

## 8. Technical Stack

### Frontend
- Next.js
- React
- TypeScript
- Tailwind CSS

### Backend
- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic

### Crawling and Scraping
- Scrapy
- HTTPX
- BeautifulSoup
- Playwright
- PyMuPDF

### Database
- PostgreSQL

### Background Processing
- Redis
- Celery

### Deployment
- Docker
- Docker Compose

## 9. Success Metrics

### MVP Success Criteria
1. A user can authenticate
2. A user can initiate a business search
3. The query is interpreted correctly
4. Multiple sources are searched
5. Real websites are retrieved
6. Business information is extracted
7. Duplicate businesses are consolidated
8. Each result retains source references
9. Lead scores are explainable
10. Search progress is displayed
11. Results can be filtered
12. Results can be exported
13. Invalid URLs are rejected
14. Inaccessible sources are handled gracefully
15. Failed jobs do not corrupt existing data

## 10. Constraints and Limitations

### Technical Constraints
- No bypassing authentication, paywalls, CAPTCHA, or access controls
- No unauthorised access to private databases
- No fabrication of information to satisfy result counts
- SSRF protection mandatory
- Respect robots.txt

### Operational Constraints
- User-initiated operation (not autonomous background monitoring)
- Internal organisational tool only
- Requires legitimate access to restricted sources

### Development Constraints
- Incremental development approach
- No Kubernetes or complex distributed infrastructure in MVP
- Modular monolithic architecture for initial release

## 11. Future Enhancements (Post-MVP)

- Server-Sent Events for real-time progress
- Additional source integrations
- Advanced lead scoring algorithms
- Machine learning classification
- Scheduled searches
- Alert notifications
- Advanced analytics and reporting
- Integration with CRM systems
- API for external integrations
