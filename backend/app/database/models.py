"""
Database Models
"""
from sqlalchemy import Column, String, Boolean, Integer, Text, DateTime, ForeignKey, DECIMAL, JSON, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_login_at = Column(DateTime(timezone=True))
    
    # Relationships
    roles = relationship("Role", secondary="user_roles", back_populates="users",
                        primaryjoin="User.id == UserRole.user_id",
                        secondaryjoin="Role.id == UserRole.role_id",
                        lazy="selectin")
    searches = relationship("Search", back_populates="user")
    exports = relationship("Export", back_populates="user")


class Role(Base):
    __tablename__ = "roles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    users = relationship("User", secondary="user_roles", back_populates="roles",
                        primaryjoin="Role.id == UserRole.role_id",
                        secondaryjoin="User.id == UserRole.user_id",
                        lazy="selectin")


class UserRole(Base):
    __tablename__ = "user_roles"
    
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True)
    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="RESTRICT"), primary_key=True)
    assigned_at = Column(DateTime(timezone=True), server_default=func.now())
    assigned_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))


class Search(Base):
    __tablename__ = "searches"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    original_query = Column(Text, nullable=False)
    structured_query = Column(JSON, nullable=False)
    status = Column(String(50), nullable=False, index=True)
    target_count = Column(Integer, default=100)
    actual_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    error_message = Column(Text)
    
    # Relationships
    user = relationship("User", back_populates="searches")
    jobs = relationship("SearchJob", back_populates="search")
    sources = relationship("SearchSource", back_populates="search")
    discovered_urls = relationship("DiscoveredURL", back_populates="search")


class SearchJob(Base):
    __tablename__ = "search_jobs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    search_id = Column(UUID(as_uuid=True), ForeignKey("searches.id"), nullable=False, index=True)
    job_type = Column(String(50), nullable=False, index=True)
    status = Column(String(50), nullable=False, index=True)
    priority = Column(Integer, default=0)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    error_message = Column(Text)
    result_data = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    
    # Relationships
    search = relationship("Search", back_populates="jobs")


class SearchSource(Base):
    __tablename__ = "search_sources"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    search_id = Column(UUID(as_uuid=True), ForeignKey("searches.id"), nullable=False, index=True)
    source_name = Column(String(100), nullable=False)
    source_type = Column(String(50), nullable=False)
    status = Column(String(50), nullable=False)
    urls_discovered = Column(Integer, default=0)
    error_message = Column(Text)
    execution_time_ms = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))
    
    # Relationships
    search = relationship("Search", back_populates="sources")
    discovered_urls = relationship("DiscoveredURL", back_populates="search_source")


class DiscoveredURL(Base):
    __tablename__ = "discovered_urls"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    search_id = Column(UUID(as_uuid=True), ForeignKey("searches.id"), nullable=False, index=True)
    search_source_id = Column(UUID(as_uuid=True), ForeignKey("search_sources.id"))
    url = Column(Text, nullable=False, index=True)
    domain = Column(String(255), index=True)
    title = Column(String(500))
    snippet = Column(Text)
    relevance_score = Column(DECIMAL(5, 4))
    crawl_status = Column(String(50), default="pending", index=True)
    crawl_error = Column(Text)
    crawled_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    search = relationship("Search", back_populates="discovered_urls")
    search_source = relationship("SearchSource", back_populates="discovered_urls")
    source_document = relationship("SourceDocument", back_populates="discovered_url", uselist=False)


class SourceDocument(Base):
    __tablename__ = "source_documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    discovered_url_id = Column(UUID(as_uuid=True), ForeignKey("discovered_urls.id"), nullable=False, index=True)
    content_type = Column(String(100), nullable=False)
    raw_content = Column(Text)
    extracted_text = Column(Text)
    doc_metadata = Column("metadata", JSON)
    status = Column(String(50), nullable=False)
    content_hash = Column(String(64), index=True)
    file_size_bytes = Column(Integer)
    retrieved_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True))
    
    # Relationships
    discovered_url = relationship("DiscoveredURL", back_populates="source_document")
    lead_sources = relationship("LeadSource", back_populates="source_document")


class DiscoveryResult(Base):
    __tablename__ = "discovery_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    search_id = Column(UUID(as_uuid=True), ForeignKey("searches.id", ondelete="CASCADE"), nullable=False, index=True)
    source_document_id = Column(UUID(as_uuid=True), ForeignKey("source_documents.id", ondelete="CASCADE"), nullable=False)
    target_type = Column(String(100), nullable=False)
    label = Column(String(500), nullable=False)
    summary = Column(Text)
    source_url = Column(Text, nullable=False)
    match_score = Column(DECIMAL(5, 4))
    evidence = Column(JSON, nullable=False, default=dict)
    public_contacts = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("search_id", "source_document_id", name="uq_discovery_result_search_document"),
    )


class Lead(Base):
    __tablename__ = "leads"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_name = Column(String(500), nullable=False, index=True)
    normalised_name = Column(String(500), nullable=False, index=True)
    description = Column(Text)
    industry = Column(String(100), index=True)
    sub_industry = Column(String(100))
    country = Column(String(100), index=True)
    city = Column(String(100), index=True)
    region = Column(String(100))
    address = Column(Text)
    website = Column(String(500))
    website_domain = Column(String(255), index=True)
    has_website = Column(Boolean, default=False)
    linkedin_url = Column(String(500))
    other_social_urls = Column(JSON)
    services = Column(JSON)
    products = Column(JSON)
    business_type = Column(String(50))
    employee_count_range = Column(String(50))
    revenue_range = Column(String(50))
    year_established = Column(Integer)
    public_identifiers = Column(JSON)
    verification_status = Column(String(50), default="unverified")
    first_discovered_at = Column(DateTime(timezone=True), server_default=func.now())
    last_updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    data_quality_score = Column(DECIMAL(5, 4))
    
    # Relationships
    lead_sources = relationship("LeadSource", back_populates="lead")
    contacts = relationship("LeadContact", back_populates="lead")
    score = relationship("LeadScore", back_populates="lead", uselist=False)


class LeadSource(Base):
    __tablename__ = "lead_sources"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lead_id = Column(UUID(as_uuid=True), ForeignKey("leads.id", ondelete="RESTRICT"), nullable=False, primary_key=True)
    source_document_id = Column(UUID(as_uuid=True), ForeignKey("source_documents.id"), primary_key=True)
    search_id = Column(UUID(as_uuid=True), ForeignKey("searches.id"))
    source_type = Column(String(50), nullable=False)
    source_name = Column(String(100), nullable=False)
    confidence = Column(DECIMAL(5, 4))
    contribution_details = Column(JSON)
    discovered_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    lead = relationship("Lead", back_populates="lead_sources")
    source_document = relationship("SourceDocument", back_populates="lead_sources")


class LeadContact(Base):
    __tablename__ = "lead_contacts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lead_id = Column(UUID(as_uuid=True), ForeignKey("leads.id"), nullable=False, index=True)
    contact_type = Column(String(50), nullable=False)
    contact_value = Column(String(255), nullable=False, index=True)
    is_primary = Column(Boolean, default=False)
    contact_label = Column(String(100))
    source_document_id = Column(UUID(as_uuid=True), ForeignKey("source_documents.id"))
    verification_status = Column(String(50), default="unverified")
    last_verified_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    lead = relationship("Lead", back_populates="contacts")


class LeadScore(Base):
    __tablename__ = "lead_scores"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lead_id = Column(UUID(as_uuid=True), ForeignKey("leads.id"), nullable=False, unique=True, index=True)
    search_id = Column(UUID(as_uuid=True), ForeignKey("searches.id"))
    overall_score = Column(DECIMAL(5, 4), nullable=False, index=True)
    industry_match_score = Column(DECIMAL(5, 4))
    geographic_match_score = Column(DECIMAL(5, 4))
    business_activity_score = Column(DECIMAL(5, 4))
    website_opportunity_score = Column(DECIMAL(5, 4))
    contact_availability_score = Column(DECIMAL(5, 4))
    information_completeness_score = Column(DECIMAL(5, 4))
    scoring_factors = Column(JSON)
    score_explanation = Column(Text)
    calculated_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Constraints
    __table_args__ = (
        CheckConstraint('overall_score >= 0 AND overall_score <= 1', name='check_overall_score_range'),
    )
    
    # Relationships
    lead = relationship("Lead", back_populates="score")


class Export(Base):
    __tablename__ = "exports"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    search_id = Column(UUID(as_uuid=True), ForeignKey("searches.id"), index=True)
    export_type = Column(String(50), nullable=False)
    filters = Column(JSON)
    status = Column(String(50), nullable=False, index=True)
    file_path = Column(String(500))
    file_size_bytes = Column(Integer)
    record_count = Column(Integer)
    error_message = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))
    expires_at = Column(DateTime(timezone=True))
    
    # Relationships
    user = relationship("User", back_populates="exports")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), index=True)
    action = Column(String(100), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False)
    entity_id = Column(UUID(as_uuid=True))
    old_values = Column(JSON)
    new_values = Column(JSON)
    ip_address = Column(String(45))
    user_agent = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
