# GRIOT API Specification

## 1. API Overview

**Base URL**: `/api/v1`  
**Protocol**: HTTPS  
**Authentication**: JWT Bearer Token  
**Content-Type**: `application/json`

## 2. Authentication

### 2.1 Register User

**Endpoint**: `POST /api/v1/auth/register`  
**Authentication**: None  
**Roles**: Public (initial setup only, then admin-only)

**Request Body**:
```json
{
  "email": "user@example.com",
  "username": "johndoe",
  "password": "SecurePassword123!",
  "full_name": "John Doe"
}
```

**Response**: `201 Created`
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "username": "johndoe",
  "full_name": "John Doe",
  "is_active": true,
  "created_at": "2024-01-01T00:00:00Z"
}
```

**Error Responses**:
- `400 Bad Request`: Invalid input
- `409 Conflict`: Email or username already exists

### 2.2 Login

**Endpoint**: `POST /api/v1/auth/login`  
**Authentication**: None

**Request Body**:
```json
{
  "username": "johndoe",
  "password": "SecurePassword123!"
}
```

**Response**: `200 OK`
```json
{
  "access_token": "jwt_token_string",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": "uuid",
    "username": "johndoe",
    "email": "user@example.com",
    "full_name": "John Doe",
    "roles": ["RESEARCHER"]
  }
}
```

**Error Responses**:
- `401 Unauthorized`: Invalid credentials

### 2.3 Refresh Token

**Endpoint**: `POST /api/v1/auth/refresh`  
**Authentication**: JWT Bearer Token

**Request Body**: None

**Response**: `200 OK`
```json
{
  "access_token": "new_jwt_token_string",
  "token_type": "bearer",
  "expires_in": 3600
}
```

### 2.4 Logout

**Endpoint**: `POST /api/v1/auth/logout`  
**Authentication**: JWT Bearer Token

**Response**: `204 No Content`

## 3. Searches

### 3.1 Create Search

**Endpoint**: `POST /api/v1/searches`  
**Authentication**: Required  
**Roles**: RESEARCHER, ADMINISTRATOR

**Request Body**:
```json
{
  "query": "Find 100 construction companies in Ghana",
  "target_count": 100,
  "sources": ["search_engine", "directory"],
  "filters": {
    "country": "Ghana",
    "industry": "construction",
    "require_contact_info": true
  }
}
```

**Response**: `202 Accepted`
```json
{
  "id": "search_uuid",
  "status": "pending",
  "original_query": "Find 100 construction companies in Ghana",
  "structured_query": {
    "entity_type": "company",
    "industry": "construction",
    "country": "Ghana",
    "target_count": 100
  },
  "target_count": 100,
  "created_at": "2024-01-01T00:00:00Z"
}
```

### 3.2 List Searches

**Endpoint**: `GET /api/v1/searches`  
**Authentication**: Required  
**Roles**: All

**Query Parameters**:
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20, max: 100)
- `status`: Filter by status
- `user_id`: Filter by user (admin only)

**Response**: `200 OK`
```json
{
  "items": [
    {
      "id": "search_uuid",
      "original_query": "Find 100 construction companies in Ghana",
      "status": "completed",
      "target_count": 100,
      "actual_count": 87,
      "created_at": "2024-01-01T00:00:00Z",
      "completed_at": "2024-01-01T01:30:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20
}
```

### 3.3 Get Search Details

**Endpoint**: `GET /api/v1/searches/{id}`  
**Authentication**: Required  
**Roles**: All

**Response**: `200 OK`
```json
{
  "id": "search_uuid",
  "user_id": "user_uuid",
  "original_query": "Find 100 construction companies in Ghana",
  "structured_query": {
    "entity_type": "company",
    "industry": "construction",
    "country": "Ghana",
    "target_count": 100
  },
  "status": "completed",
  "target_count": 100,
  "actual_count": 87,
  "created_at": "2024-01-01T00:00:00Z",
  "started_at": "2024-01-01T00:00:05Z",
  "completed_at": "2024-01-01T01:30:00Z",
  "sources_used": [
    {
      "source_name": "google_search",
      "source_type": "search_engine",
      "status": "completed",
      "urls_discovered": 150,
      "execution_time_ms": 45000
    }
  ]
}
```

**Error Responses**:
- `404 Not Found`: Search not found
- `403 Forbidden`: User does not have access

### 3.4 Get Search Status

**Endpoint**: `GET /api/v1/searches/{id}/status`  
**Authentication**: Required  
**Roles**: All

**Response**: `200 OK`
```json
{
  "search_id": "search_uuid",
  "status": "running",
  "progress": {
    "total_jobs": 10,
    "completed_jobs": 6,
    "failed_jobs": 0,
    "percentage": 60
  },
  "current_stage": "crawling",
  "leads_discovered": 45,
  "urls_processed": 120,
  "estimated_completion": "2024-01-01T01:45:00Z"
}
```

### 3.5 Get Search Results

**Endpoint**: `GET /api/v1/searches/{id}/results`  
**Authentication**: Required  
**Roles**: All

**Query Parameters**:
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20, max: 100)
- `sort_by`: Sort field (name, score, created_at)
- `sort_order`: asc or desc (default: desc)
- `min_score`: Filter by minimum lead score
- `industry`: Filter by industry
- `country`: Filter by country

**Response**: `200 OK`
```json
{
  "search_id": "search_uuid",
  "items": [
    {
      "lead_id": "lead_uuid",
      "business_name": "ABC Construction Ltd",
      "industry": "construction",
      "country": "Ghana",
      "city": "Accra",
      "website": "https://abcconstruction.example.com",
      "has_website": true,
      "overall_score": 0.85,
      "contact_count": 2,
      "source_count": 3
    }
  ],
  "total": 87,
  "page": 1,
  "page_size": 20
}
```

### 3.6 Cancel Search

**Endpoint**: `POST /api/v1/searches/{id}/cancel`  
**Authentication**: Required  
**Roles**: RESEARCHER, ADMINISTRATOR

**Response**: `200 OK`
```json
{
  "id": "search_uuid",
  "status": "cancelled"
}
```

## 4. Leads

### 4.1 List Leads

**Endpoint**: `GET /api/v1/leads`  
**Authentication**: Required  
**Roles**: All

**Query Parameters**:
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20, max: 100)
- `search_id`: Filter by search
- `industry`: Filter by industry
- `country`: Filter by country
- `city`: Filter by city
- `has_website`: Filter by website presence
- `min_score`: Filter by minimum score
- `sort_by`: Sort field
- `sort_order`: asc or desc

**Response**: `200 OK`
```json
{
  "items": [
    {
      "id": "_lead_uuid",
      "business_name": "ABC Construction Ltd",
      "normalised_name": "abc construction ltd",
      "description": "Leading construction company in Ghana",
      "industry": "construction",
      "country": "Ghana",
      "city": "Accra",
      "website": "https://abcconstruction.example.com",
      "has_website": true,
      "overall_score": 0.85,
      "verification_status": "verified",
      "first_discovered_at": "2024-01-01T00:00:00Z",
      "last_updated_at": "2024-01-01T01:30:00Z"
    }
  ],
  "total": 150,
  "page": 1,
  "page_size": 20
}
```

### 4.2 Get Lead Details

**Endpoint**: `GET /api/v1/leads/{id}`  
**Authentication**: Required  
**Roles**: All

**Response**: `200 OK`
```json
{
  "id": "lead_uuid",
  "business_name": "ABC Construction Ltd",
  "normalised_name": "abc construction ltd",
  "description": "Leading construction company in Ghana",
  "industry": "construction",
  "sub_industry": "commercial_construction",
  "country": "Ghana",
  "city": "Accra",
  "region": "Greater Accra",
  "address": "123 Main Street, Accra, Ghana",
  "website": "https://abcconstruction.example.com",
  "website_domain": "abcconstruction.example.com",
  "has_website": true,
  "linkedin_url": "https://linkedin.com/company/abc-construction",
  "other_social_urls": {
    "twitter": "https://twitter.com/abcconstruction",
    "facebook": "https://facebook.com/abcconstruction"
  },
  "services": ["commercial_construction", "residential_construction"],
  "products": [],
  "business_type": "limited_liability_company",
  "employee_count_range": "50-100",
  "year_established": 2010,
  "verification_status": "verified",
  "data_quality_score": 0.92,
  "first_discovered_at": "2024-01-01T00:00:00Z",
  "last_updated_at": "2024-01-01T01:30:00Z",
  "contacts": [
    {
      "id": "contact_uuid",
      "contact_type": "email",
      "contact_value": "info@abcconstruction.example.com",
      "is_primary": true,
      "contact_label": "General",
      "verification_status": "verified"
    }
  ],
  "score": {
    "overall_score": 0.85,
    "industry_match_score": 0.90,
    "geographic_match_score": 1.00,
    "business_activity_score": 0.80,
    "website_opportunity_score": 0.70,
    "contact_availability_score": 0.90,
    "information_completeness_score": 0.75,
    "score_explanation": "High match due to industry and location alignment. Good contact availability."
  },
  "sources": [
    {
      "source_type": "directory",
      "source_name": "ghana_business_directory",
      "confidence": 0.90,
      "discovered_at": "2024-01-01T00:00:00Z"
    }
  ]
}
```

**Error Responses**:
- `404 Not Found`: Lead not found

### 4.3 Update Lead

**Endpoint**: `PATCH /api/v1/leads/{id}`  
**Authentication**: Required  
**Roles**: ANALYST, ADMINISTRATOR

**Request Body**:
```json
{
  "verification_status": "verified",
  "business_name": "ABC Construction Company Ltd",
  "notes": "Verified via phone call"
}
```

**Response**: `200 OK`
```json
{
  "id": "lead_uuid",
  "business_name": "ABC Construction Company Ltd",
  "verification_status": "verified",
  "last_updated_at": "2024-01-01T02:00:00Z"
}
```

**Error Responses**:
- `404 Not Found`: Lead not found
- `403 Forbidden`: Insufficient permissions

### 4.4 Add Lead Contact

**Endpoint**: `POST /api/v1/leads/{id}/contacts`  
**Authentication**: Required  
**Roles**: ANALYST, ADMINISTRATOR

**Request Body**:
```json
{
  "contact_type": "email",
  "contact_value": "sales@abcconstruction.example.com",
  "is_primary": false,
  "contact_label": "Sales"
}
```

**Response**: `201 Created`
```json
{
  "id": "contact_uuid",
  "lead_id": "lead_uuid",
  "contact_type": "email",
  "contact_value": "sales@abcconstruction.example.com",
  "is_primary": false,
  "contact_label": "Sales",
  "verification_status": "unverified",
  "created_at": "2024-01-01T02:00:00Z"
}
```

## 5. Exports

### 5.1 Create Export

**Endpoint**: `POST /api/v1/exports`  
**Authentication**: Required  
**Roles**: All

**Request Body**:
```json
{
  "export_type": "excel",
  "search_id": "search_uuid",
  "filters": {
    "min_score": 0.7,
    "industry": "construction"
  },
  "include_sources": true
}
```

**Response**: `202 Accepted`
```json
{
  "id": "export_uuid",
  "export_type": "excel",
  "status": "pending",
  "created_at": "2024-01-01T02:00:00Z"
}
```

### 5.2 Get Export Status

**Endpoint**: `GET /api/v1/exports/{id}`  
**Authentication**: Required  
**Roles**: All

**Response**: `200 OK`
```json
{
  "id": "export_uuid",
  "user_id": "user_uuid",
  "search_id": "search_uuid",
  "export_type": "excel",
  "status": "completed",
  "file_path": "/exports/export_uuid.xlsx",
  "file_size_bytes": 524288,
  "record_count": 87,
  "created_at": "2024-01-01T02:00:00Z",
  "completed_at": "2024-01-01T02:01:00Z",
  "expires_at": "2024-01-31T02:01:00Z"
}
```

### 5.3 Download Export

**Endpoint**: `GET /api/v1/exports/{id}/download`  
**Authentication**: Required  
**Roles**: All

**Response**: `200 OK` (File download)

**Error Responses**:
- `404 Not Found`: Export not found or expired
- `403 Forbidden`: User does not have access

### 5.4 List Exports

**Endpoint**: `GET /api/v1/exports`  
**Authentication**: Required  
**Roles**: All

**Query Parameters**:
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20, max: 100)
- `status`: Filter by status

**Response**: `200 OK`
```json
{
  "items": [
    {
      "id": "export_uuid",
      "export_type": "excel",
      "status": "completed",
      "record_count": 87,
      "created_at": "2024-01-01T02:00:00Z",
      "expires_at": "2024-01-31T02:01:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20
}
```

## 6. Users (Admin Only)

### 6.1 List Users

**Endpoint**: `GET /api/v1/users`  
**Authentication**: Required  
**Roles**: ADMINISTRATOR

**Query Parameters**:
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20, max: 100)
- `role`: Filter by role

**Response**: `200 OK`
```json
{
  "items": [
    {
      "id": "user_uuid",
      "email": "user@example.com",
      "username": "johndoe",
      "full_name": "John Doe",
      "is_active": true,
      "roles": ["RESEARCHER"],
      "created_at": "2024-01-01T00:00:00Z",
      "last_login_at": "2024-01-01T01:00:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20
}
```

### 6.2 Create User

**Endpoint**: `POST /api/v1/users`  
**Authentication**: Required  
**Roles**: ADMINISTRATOR

**Request Body**:
```json
{
  "email": "newuser@example.com",
  "username": "newuser",
  "password": "SecurePassword123!",
  "full_name": "New User",
  "roles": ["RESEARCHER"]
}
```

**Response**: `201 Created`
```json
{
  "id": "user_uuid",
  "email": "newuser@example.com",
  "username": "newuser",
  "full_name": "New User",
  "is_active": true,
  "roles": ["RESEARCHER"],
  "created_at": "2024-01-01T00:00:00Z"
}
```

### 6.3 Update User

**Endpoint**: `PATCH /api/v1/users/{id}`  
**Authentication**: Required  
**Roles**: ADMINISTRATOR

**Request Body**:
```json
{
  "is_active": false,
  "roles": ["VIEWER"]
}
```

**Response**: `200 OK`
```json
{
  "id": "user_uuid",
  "email": "user@example.com",
  "username": "johndoe",
  "full_name": "John Doe",
  "is_active": false,
  "roles": ["VIEWER"],
  "updated_at": "2024-01-01T02:00:00Z"
}
```

### 6.4 Delete User

**Endpoint**: `DELETE /api/v1/users/{id}`  
**Authentication**: Required  
**Roles**: ADMINISTRATOR

**Response**: `204 No Content`

## 7. Sources (Admin Only)

### 7.1 List Sources

**Endpoint**: `GET /api/v1/sources`  
**Authentication**: Required  
**Roles**: ADMINISTRATOR

**Response**: `200 OK`
```json
{
  "items": [
    {
      "name": "google_search",
      "type": "search_engine",
      "is_enabled": true,
      "is_healthy": true,
      "last_health_check": "2024-01-01T01:00:00Z",
      "configuration": {
        "rate_limit": 10,
        "timeout": 30
      }
    }
  ]
}
```

### 7.2 Update Source Configuration

**Endpoint**: `PATCH /api/v1/sources/{name}`  
**Authentication**: Required  
**Roles**: ADMINISTRATOR

**Request Body**:
```json
{
  "is_enabled": false,
  "configuration": {
    "rate_limit": 5
  }
}
```

**Response**: `200 OK`
```json
{
  "name": "google_search",
  "is_enabled": false,
  "configuration": {
    "rate_limit": 5,
    "timeout": 30
  },
  "updated_at": "2024-01-01T02:00:00Z"
}
```

### 7.3 Test Source

**Endpoint**: `POST /api/v1/sources/{name}/test`  
**Authentication**: Required  
**Roles**: ADMINISTRATOR

**Response**: `200 OK`
```json
{
  "name": "google_search",
  "is_healthy": true,
  "response_time_ms": 250,
  "tested_at": "2024-01-01T02:00:00Z"
}
```

## 8. Dashboard

### 8.1 Get Dashboard Statistics

**Endpoint**: `GET /api/v1/dashboard/stats`  
**Authentication**: Required  
**Roles**: All

**Response**: `200 OK`
```json
{
  "total_searches": 150,
  "total_leads": 12500,
  "unique_businesses": 8900,
  "recent_searches": [
    {
      "id": "search_uuid",
      "original_query": "Find construction companies",
      "status": "completed",
      "actual_count": 87,
      "created_at": "2024-01-01T00:00:00Z"
    }
  ],
  "source_performance": [
    {
      "source_name": "google_search",
      "success_rate": 0.95,
      "total_searches": 100
    }
  ],
  "recent_exports": [
    {
      "id": "export_uuid",
      "export_type": "excel",
      "record_count": 87,
      "created_at": "2024-01-01T02:00:00Z"
    }
  ]
}
```

## 9. Error Response Format

All error responses follow this format:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input data",
    "details": {
      "email": "Invalid email format"
    }
  }
}
```

### Common Error Codes

- `VALIDATION_ERROR`: Invalid input data
- `AUTHENTICATION_ERROR`: Authentication failed
- `AUTHORIZATION_ERROR`: Insufficient permissions
- `NOT_FOUND`: Resource not found
- `CONFLICT`: Resource conflict
- `RATE_LIMIT_EXCEEDED`: Too many requests
- `INTERNAL_ERROR`: Internal server error

## 10. Rate Limiting

- Default: 100 requests per minute per user
- Search creation: 10 per minute per user
- Export creation: 5 per minute per user

Rate limit headers are included in responses:
- `X-RateLimit-Limit`: Request limit
- `X-RateLimit-Remaining`: Remaining requests
- `X-RateLimit-Reset`: Reset timestamp
