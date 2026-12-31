# GRIOT Database Schema

## 1. Database Overview

**Database Engine**: PostgreSQL  
**ORM**: SQLAlchemy  
**Migration Tool**: Alembic

## 2. Entity Relationship Diagram

```
users ── user_roles ── roles
 │
 │
searches ── search_jobs ── search_sources
 │                │
 │                │
 │                └── discovered_urls ── source_documents
 │                                    │
 │                                    └── lead_sources ── leads
 │                                                       │
 │                                                       ├── lead_contacts
 │                                                       └── lead_scores
 │
exports
 │
audit_logs
```

## 3. Table Definitions

### 3.1 users

Stores user account information.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique user identifier |
| email | VARCHAR(255) | UNIQUE, NOT NULL | User email address |
| username | VARCHAR(100) | UNIQUE, NOT NULL | Username for login |
| hashed_password | VARCHAR(255) | NOT NULL | Bcrypt hashed password |
| full_name | VARCHAR(255) | | User's full name |
| is_active | BOOLEAN | DEFAULT TRUE | Account active status |
| created_at | TIMESTAMP | DEFAULT NOW() | Account creation timestamp |
| updated_at | TIMESTAMP | DEFAULT NOW() | Last update timestamp |
| last_login_at | TIMESTAMP | | Last successful login |

**Indexes**:
- `idx_users_email` on (email)
- `idx_users_username` on (username)

### 3.2 roles

Defines system roles.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique role identifier |
| name | VARCHAR(50) | UNIQUE, NOT NULL | Role name (ADMINISTRATOR, RESEARCHER, ANALYST, VIEWER) |
| description | TEXT | | Role description |
| created_at | TIMESTAMP | DEFAULT NOW() | Creation timestamp |

**Indexes**:
- `idx_roles_name` on (name)

### 3.3 user_roles

Many-to-many relationship between users and roles.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| user_id | UUID | FK(users.id), NOT NULL | User reference |
| role_id | UUID | FK(roles.id), NOT NULL | Role reference |
| assigned_at | TIMESTAMP | DEFAULT NOW() | Assignment timestamp |
| assigned_by | UUID | FK(users.id) | Who assigned this role |

**Primary Key**: (user_id, role_id)

**Indexes**:
- `idx_user_roles_user_id` on (user_id)
- `idx_user_roles_role_id` on (role_id)

### 3.4 searches

Stores search requests initiated by users.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique search identifier |
| user_id | UUID | FK(users.id), NOT NULL | User who initiated search |
| original_query | TEXT | NOT NULL | Original natural-language query |
| structured_query | JSONB | NOT NULL | Parsed structured query |
| status | VARCHAR(50) | NOT NULL | Status (pending, running, completed, failed, cancelled) |
| target_count | INTEGER | DEFAULT 100 | Desired result count |
| actual_count | INTEGER | DEFAULT 0 | Actual leads discovered |
| created_at | TIMESTAMP | DEFAULT NOW() | Search creation timestamp |
| the_started_at | TIMESTAMP | | Search start timestamp |
| completed_at | TIMESTAMP | | Search completion timestamp |
| error_message | TEXT | | Error details if failed |

**Indexes**:
- `idx_searches_user_id` on (user_id)
- `idx_searches_status` on (status)
- `idx_searches_created_at` on (created_at DESC)

### 3.5 search_jobs

Background job tracking for searches.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique job identifier |
| search_id | UUID | FK(searches.id), NOT NULL | Associated search |
| job_type | VARCHAR(50) | NOT NULL | Job type (search, crawl, extraction, deduplication) |
| status | VARCHAR(50) | NOT NULL | Status (pending, running, completed, failed, retrying) |
| priority | INTEGER | DEFAULT 0 | Job priority |
| retry_count | INTEGER | DEFAULT 0 | Number of retries attempted |
| max_retries | INTEGER | DEFAULT 3 | Maximum retry limit |
| error_message | TEXT | | Error details if failed |
| result_data | JSONB | | Job result data |
| created_at | TIMESTAMP | DEFAULT NOW() | Job creation timestamp |
| started_at | TIMESTAMP | | Job start timestamp |
| completed_at | TIMESTAMP | | Job completion timestamp |

**Indexes**:
- `idx_search_jobs_search_id` on (search_id)
- `idx_search_jobs_status` on (status)
- `idx_search_jobs_job_type` on (job_type)
- `idx_search_jobs_priority` on (priority, created_at)

### 3.6 search_sources

Tracks which sources were used for a search.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique identifier |
| search_id | UUID | FK(searches.id), NOT NULL | Associated search |
| source_name | VARCHAR(100) | NOT NULL | Source adapter name |
| source_type | VARCHAR(50) | NOT NULL | Source type (search_engine, directory, registry) |
| status | VARCHAR(50) | NOT NULL | Status (pending, running, completed, failed, skipped) |
| urls_discovered | INTEGER | DEFAULT 0 | Number of URLs discovered |
| error_message | TEXT | | Error details if failed |
| execution_time_ms | INTEGER | | Execution time in milliseconds |
| created_at | TIMESTAMP | DEFAULT NOW() | Record creation timestamp |
| completed_at | TIMESTAMP | | Completion timestamp |

**Indexes**:
- `idx_search_sources_search_id` on (search_id)
- `idx_search_sources_source_name` on (source_name)

### 3.7 discovered_urls

Stores URLs discovered during searches.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique URL identifier |
| search_id | UUID | FK(searches.id), NOT NULL | Associated search |
| search_source_id | UUID | FK(search_sources.id) | Source that discovered this URL |
| url | TEXT | NOT NULL | The discovered URL |
| domain | VARCHAR(255) | | Extracted domain |
| title | VARCHAR(500) | | Page title if available |
| snippet | TEXT | | URL snippet/description |
| relevance_score | DECIMAL(5,4) | | Relevance score (0-1) |
| crawl_status | VARCHAR(50) | DEFAULT pending | Crawl status (pending, queued, crawling, completed, failed, skipped) |
| crawled_at | TIMESTAMP | | When URL was crawled |
| created_at | TIMESTAMP | DEFAULT NOW() | Discovery timestamp |

**Indexes**:
- `idx_discovered_urls_search_id` on (search_id)
- `idx_discovered_urls_url` on (url)
- `idx_discovered_urls_domain` on (domain)
- `idx_discovered_urls_crawl_status` on (crawl_status)

### 3.8 source_documents

Stores retrieved content from crawled URLs.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique document identifier |
| discovered_url_id | UUID | FK(discovered_urls.id), NOT NULL | Associated discovered URL |
| content_type | VARCHAR(100) | NOT NULL | Content type (html, pdf, text) |
| raw_content | TEXT | | Raw content (may be compressed) |
| extracted_text | TEXT | | Extracted plain text |
| metadata | JSONB | | Document metadata |
| status | VARCHAR(50) | NOT NULL | Processing status (pending, processed, failed) |
| content_hash | VARCHAR(64) | | SHA-256 hash for deduplication |
| file_size_bytes | INTEGER | | Size of raw content |
| retrieved_at | TIMESTAMP | DEFAULT NOW() | Retrieval timestamp |
| processed_at | TIMESTAMP | | Processing timestamp |

**Indexes**:
- `idx_source_documents_discovered_url_id` on (discovered_url_id)
- `idx_source_documents_content_hash` on (content_hash)

### 3.9 leads

Stores discovered and processed business leads.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique lead identifier |
| business_name | VARCHAR(500) | NOT NULL | Business name |
| normalised_name | VARCHAR(500) | NOT NULL | Normalised name for deduplication |
| description | TEXT | | Business description |
| industry | VARCHAR(100) | | Industry classification |
| sub_industry | VARCHAR(100) | | Sub-industry classification |
| country | VARCHAR(100) | | Country |
| city | VARCHAR(100) | | City |
| region | VARCHAR(100) | | Region/state |
| address | TEXT | | Full address |
| website | VARCHAR(500) | | Website URL |
| website_domain | VARCHAR(255) | | Extracted domain for deduplication |
| has_website | BOOLEAN | DEFAULT FALSE | Whether website exists |
| linkedin_url | VARCHAR(500) | | LinkedIn profile URL |
| other_social_urls | JSONB | | Other social media URLs |
| services | JSONB | | Array of services offered |
| products | JSONB | | Array of products offered |
| business_type | VARCHAR(50) | | Business type (company, sole_proprietor, etc.) |
| employee_count_range | VARCHAR(50) | | Employee count range |
| revenue_range | VARCHAR(50) | | Revenue range |
| year_established | INTEGER | | Year established |
| public_identifiers | JSONB | | Public business identifiers |
| verification_status | VARCHAR(50) | DEFAULT unverified | Verification status (unverified, verified, disputed) |
| first_discovered_at | TIMESTAMP | DEFAULT NOW() | First discovery timestamp |
| last_updated_at | TIMESTAMP | DEFAULT NOW() | Last update timestamp |
| data_quality_score | DECIMAL(5,4) | | Data quality score (0-1) |

**Indexes**:
- `idx_leads_business_name` on (business_name)
- `idx_leads_normalised_name` on (normalised_name)
- `idx_leads_website_domain` on (website_domain)
- `idx_leads_industry` on (industry)
- `idx_leads_country` on (country)
- `idx_leads_city` on (city)

### 3.10 lead_sources

Tracks which sources contributed to a lead.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique identifier |
| lead_id | UUID | FK(leads.id), NOT NULL | Associated lead |
| source_document_id | UUID | FK(source_documents.id) | Source document |
| search_id | UUID | FK(searches.id) | Search that discovered this |
| source_type | VARCHAR(50) | NOT NULL | Source type |
| source_name | VARCHAR(100) | NOT NULL | Source name |
| confidence | DECIMAL(5,4) | | Confidence in this source |
| contribution_details | JSONB | | What information this source provided |
| discovered_at | TIMESTAMP | DEFAULT NOW() | Discovery timestamp |

**Primary Key**: (lead_id, source_document_id)

**Indexes**:
- `idx_lead_sources_lead_id` on (lead_id)
- `idx_lead_sources_source_document_id` on (source_document_id)

### 3.11 lead_contacts

Stores contact information for leads.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique contact identifier |
| lead_id | UUID | FK(leads.id), NOT NULL | Associated lead |
| contact_type | VARCHAR(50) | NOT NULL | Contact type (email, phone, etc.) |
| contact_value | VARCHAR(255) | NOT NULL | Contact value |
| is_primary | BOOLEAN | DEFAULT FALSE | Whether this is primary contact |
| contact_label | VARCHAR(100) | | Label (e.g., "Sales", "General") |
| source_document_id | UUID | FK(source_documents.id) | Source of this contact |
| verification_status | VARCHAR(50) | DEFAULT unverified | Verification status |
| last_verified_at | TIMESTAMP | | Last verification timestamp |
| created_at | TIMESTAMP | DEFAULT NOW() | Creation timestamp |

**Indexes**:
- `idx_lead_contacts_lead_id` on (lead_id)
- `idx_lead_contacts_contact_value` on (contact_value)

### 3.12 lead_scores

Stores lead scoring information.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique score identifier |
| lead_id | UUID | FK(leads.id), NOT NULL, UNIQUE | Associated lead |
| search_id | UUID | FK(searches.id) | Associated search |
| overall_score | DECIMAL(5,4) | NOT NULL | Overall score (0-1) |
| industry_match_score | DECIMAL(5,4) | | Industry match score |
| geographic_match_score | DECIMAL(5,4) | | Geographic match score |
| business_activity_score | DECIMAL(5,4) | | Business activity score |
| website_opportunity_score | DECIMAL(5,4) | | Website opportunity score |
| contact_availability_score | DECIMAL(5,4) | | Contact availability score |
| information_completeness_score | DECIMAL(5,4) | | Information completeness score |
| scoring_factors | JSONB | | Detailed scoring factors |
| score_explanation | TEXT | | Human-readable explanation |
| calculated_at | TIMESTAMP | DEFAULT NOW() | Calculation timestamp |

**Indexes**:
- `idx_lead_scores_lead_id` on (lead_id) UNIQUE
- `idx_lead_scores_overall_score` on (overall_score DESC)

### 3.13 exports

Stores export job information.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique export identifier |
| user_id | UUID | FK(users.id), NOT NULL | User who requested export |
| search_id | UUID | FK(searches.id) | Associated search (optional) |
| export_type | VARCHAR(50) | NOT NULL | Export type (csv, excel, pdf) |
| filters | JSONB | | Filters applied to export |
| status | VARCHAR(50) | NOT NULL | Status (pending, generating, completed, failed) |
| file_path | VARCHAR(500) | | Generated file path |
| file_size_bytes | INTEGER | | File size |
| record_count | INTEGER | | Number of records exported |
| error_message | TEXT | | Error details if failed |
| created_at | TIMESTAMP | DEFAULT NOW() | Export request timestamp |
| completed_at | TIMESTAMP | | Completion timestamp |
| expires_at | TIMESTAMP | | File expiration timestamp |

**Indexes**:
- `idx_exports_user_id` on (user_id)
- `idx_exports_search_id` on (search_id)
- `idx_exports_status` on (status)

### 3.14 audit_logs

Stores audit trail for significant actions.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique log identifier |
| user_id | UUID | FK(users.id) | User who performed action |
| action | VARCHAR(100) | NOT NULL | Action performed |
| entity_type | VARCHAR(50) | NOT NULL | Type of entity affected |
| entity_id | UUID | | ID of entity affected |
| old_values | JSONB | | Previous values (for updates) |
| new_values | JSONB | | New values |
| ip_address | VARCHAR(45) | | IP address of request |
| user_agent | TEXT | | User agent from request |
| created_at | TIMESTAMP | DEFAULT NOW() | Action timestamp |

**Indexes**:
- `idx_audit_logs_user_id` on (user_id)
- `idx_audit_logs_entity` on (entity_type, entity_id)
- `idx_audit_logs_action` on (action)
- `idx_audit_logs_created_at` on (created_at DESC)

## 4. Database Constraints

### Foreign Key Constraints
All foreign key relationships have:
- ON DELETE RESTRICT (prevent accidental deletions)
- ON UPDATE CASCADE (propagate UUID updates if needed)

### Check Constraints
- `check_leads_overall_score`: overall_score BETWEEN 0 AND 1
- `check_lead_scores_individual_scores`: All score fields BETWEEN 0 AND 1
- `check_discovered_urls_relevance`: relevance_score BETWEEN 0 AND 1

## 5. Database Migrations

### Migration Strategy
- Use Alembic for all schema changes
- Version-controlled migration files
- Never modify existing migrations
- Create new migration for each change
- Test migrations on development database first

### Initial Migration
The initial migration will create all tables with the schema defined above.

## 6. Performance Considerations

### Indexes
- All foreign keys have indexes
- Frequently queried columns have indexes
- Composite indexes for common query patterns

### Partitioning (Future)
Consider partitioning for large tables:
- `source_documents` by date
- `audit_logs` by date
- `discovered_urls` by search_id

### Connection Pooling
- Configure connection pool size based on expected load
- Use connection pooling in SQLAlchemy

## 7. Data Retention

### Retention Policies (Configurable)
- Source documents: 90 days (configurable)
- Audit logs: 365 days (configurable)
- Export files: 30 days (configurable)
- Searches: Keep indefinitely (configurable)

### Cleanup Strategy
- Scheduled background job to clean expired records
- Soft delete for important records
- Hard delete for temporary data (source documents, exports)
