"""Initial migration - Create all database tables

Revision ID: 001
Revises: 
Create Date: 2024-12-20 00:00:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create roles table
    op.create_table(
        'roles',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(50), nullable=False, unique=True),
        sa.Column('description', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('idx_roles_name', 'roles', ['name'])

    # Create users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('username', sa.String(100), nullable=False, unique=True),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255)),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('last_login_at', sa.DateTime(timezone=True)),
    )
    op.create_index('idx_users_email', 'users', ['email'])
    op.create_index('idx_users_username', 'users', ['username'])

    # Create user_roles table
    op.create_table(
        'user_roles',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), primary_key=True),
        sa.Column('role_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('roles.id', ondelete='RESTRICT'), primary_key=True),
        sa.Column('assigned_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('assigned_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id')),
    )
    op.create_index('idx_user_roles_user_id', 'user_roles', ['user_id'])
    op.create_index('idx_user_roles_role_id', 'user_roles', ['role_id'])

    # Create searches table
    op.create_table(
        'searches',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('original_query', sa.Text(), nullable=False),
        sa.Column('structured_query', sa.JSON(), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('target_count', sa.Integer(), default=100),
        sa.Column('actual_count', sa.Integer(), default=0),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('started_at', sa.DateTime(timezone=True)),
        sa.Column('completed_at', sa.DateTime(timezone=True)),
        sa.Column('error_message', sa.Text()),
    )
    op.create_index('idx_searches_user_id', 'searches', ['user_id'])
    op.create_index('idx_searches_status', 'searches', ['status'])
    op.create_index('idx_searches_created_at', 'searches', ['created_at'])

    # Create search_jobs table
    op.create_table(
        'search_jobs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('search_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('searches.id'), nullable=False),
        sa.Column('job_type', sa.String(50), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('priority', sa.Integer(), default=0),
        sa.Column('retry_count', sa.Integer(), default=0),
        sa.Column('max_retries', sa.Integer(), default=3),
        sa.Column('error_message', sa.Text()),
        sa.Column('result_data', sa.JSON()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('started_at', sa.DateTime(timezone=True)),
        sa.Column('completed_at', sa.DateTime(timezone=True)),
    )
    op.create_index('idx_search_jobs_search_id', 'search_jobs', ['search_id'])
    op.create_index('idx_search_jobs_status', 'search_jobs', ['status'])
    op.create_index('idx_search_jobs_job_type', 'search_jobs', ['job_type'])
    op.create_index('idx_search_jobs_priority', 'search_jobs', ['priority', 'created_at'])

    # Create search_sources table
    op.create_table(
        'search_sources',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('search_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('searches.id'), nullable=False),
        sa.Column('source_name', sa.String(100), nullable=False),
        sa.Column('source_type', sa.String(50), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('urls_discovered', sa.Integer(), default=0),
        sa.Column('error_message', sa.Text()),
        sa.Column('execution_time_ms', sa.Integer()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('completed_at', sa.DateTime(timezone=True)),
    )
    op.create_index('idx_search_sources_search_id', 'search_sources', ['search_id'])
    op.create_index('idx_search_sources_source_name', 'search_sources', ['source_name'])

    # Create discovered_urls table
    op.create_table(
        'discovered_urls',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('search_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('searches.id'), nullable=False),
        sa.Column('search_source_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('search_sources.id')),
        sa.Column('url', sa.Text(), nullable=False),
        sa.Column('domain', sa.String(255)),
        sa.Column('title', sa.String(500)),
        sa.Column('snippet', sa.Text()),
        sa.Column('relevance_score', sa.DECIMAL(5, 4)),
        sa.Column('crawl_status', sa.String(50), default='pending'),
        sa.Column('crawled_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('idx_discovered_urls_search_id', 'discovered_urls', ['search_id'])
    op.create_index('idx_discovered_urls_url', 'discovered_urls', ['url'])
    op.create_index('idx_discovered_urls_domain', 'discovered_urls', ['domain'])
    op.create_index('idx_discovered_urls_crawl_status', 'discovered_urls', ['crawl_status'])

    # Create source_documents table
    op.create_table(
        'source_documents',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('discovered_url_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('discovered_urls.id'), nullable=False),
        sa.Column('content_type', sa.String(100), nullable=False),
        sa.Column('raw_content', sa.Text()),
        sa.Column('extracted_text', sa.Text()),
        sa.Column('metadata', sa.JSON()),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('content_hash', sa.String(64)),
        sa.Column('file_size_bytes', sa.Integer()),
        sa.Column('retrieved_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('processed_at', sa.DateTime(timezone=True)),
    )
    op.create_index('idx_source_documents_discovered_url_id', 'source_documents', ['discovered_url_id'])
    op.create_index('idx_source_documents_content_hash', 'source_documents', ['content_hash'])

    # Create leads table
    op.create_table(
        'leads',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('business_name', sa.String(500), nullable=False),
        sa.Column('normalised_name', sa.String(500), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('industry', sa.String(100)),
        sa.Column('sub_industry', sa.String(100)),
        sa.Column('country', sa.String(100)),
        sa.Column('city', sa.String(100)),
        sa.Column('region', sa.String(100)),
        sa.Column('address', sa.Text()),
        sa.Column('website', sa.String(500)),
        sa.Column('website_domain', sa.String(255)),
        sa.Column('has_website', sa.Boolean(), default=False),
        sa.Column('linkedin_url', sa.String(500)),
        sa.Column('other_social_urls', sa.JSON()),
        sa.Column('services', sa.JSON()),
        sa.Column('products', sa.JSON()),
        sa.Column('business_type', sa.String(50)),
        sa.Column('employee_count_range', sa.String(50)),
        sa.Column('revenue_range', sa.String(50)),
        sa.Column('year_established', sa.Integer()),
        sa.Column('public_identifiers', sa.JSON()),
        sa.Column('verification_status', sa.String(50), default='unverified'),
        sa.Column('first_discovered_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('last_updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('data_quality_score', sa.DECIMAL(5, 4)),
    )
    op.create_index('idx_leads_business_name', 'leads', ['business_name'])
    op.create_index('idx_leads_normalised_name', 'leads', ['normalised_name'])
    op.create_index('idx_leads_website_domain', 'leads', ['website_domain'])
    op.create_index('idx_leads_industry', 'leads', ['industry'])
    op.create_index('idx_leads_country', 'leads', ['country'])
    op.create_index('idx_leads_city', 'leads', ['city'])

    # Create lead_sources table
    op.create_table(
        'lead_sources',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('lead_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('leads.id', ondelete='RESTRICT'), primary_key=True),
        sa.Column('source_document_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('source_documents.id'), primary_key=True),
        sa.Column('search_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('searches.id')),
        sa.Column('source_type', sa.String(50), nullable=False),
        sa.Column('source_name', sa.String(100), nullable=False),
        sa.Column('confidence', sa.DECIMAL(5, 4)),
        sa.Column('contribution_details', sa.JSON()),
        sa.Column('discovered_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('idx_lead_sources_lead_id', 'lead_sources', ['lead_id'])
    op.create_index('idx_lead_sources_source_document_id', 'lead_sources', ['source_document_id'])

    # Create lead_contacts table
    op.create_table(
        'lead_contacts',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('lead_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('leads.id'), nullable=False),
        sa.Column('contact_type', sa.String(50), nullable=False),
        sa.Column('contact_value', sa.String(255), nullable=False),
        sa.Column('is_primary', sa.Boolean(), default=False),
        sa.Column('contact_label', sa.String(100)),
        sa.Column('source_document_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('source_documents.id')),
        sa.Column('verification_status', sa.String(50), default='unverified'),
        sa.Column('last_verified_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('idx_lead_contacts_lead_id', 'lead_contacts', ['lead_id'])
    op.create_index('idx_lead_contacts_contact_value', 'lead_contacts', ['contact_value'])

    # Create lead_scores table
    op.create_table(
        'lead_scores',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('lead_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('leads.id'), nullable=False, unique=True),
        sa.Column('search_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('searches.id')),
        sa.Column('overall_score', sa.DECIMAL(5, 4), nullable=False),
        sa.Column('industry_match_score', sa.DECIMAL(5, 4)),
        sa.Column('geographic_match_score', sa.DECIMAL(5, 4)),
        sa.Column('business_activity_score', sa.DECIMAL(5, 4)),
        sa.Column('website_opportunity_score', sa.DECIMAL(5, 4)),
        sa.Column('contact_availability_score', sa.DECIMAL(5, 4)),
        sa.Column('information_completeness_score', sa.DECIMAL(5, 4)),
        sa.Column('scoring_factors', sa.JSON()),
        sa.Column('score_explanation', sa.Text()),
        sa.Column('calculated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.CheckConstraint('overall_score >= 0 AND overall_score <= 1', name='check_overall_score_range'),
    )
    op.create_index('idx_lead_scores_lead_id', 'lead_scores', ['lead_id'], unique=True)
    op.create_index('idx_lead_scores_overall_score', 'lead_scores', ['overall_score'])

    # Create exports table
    op.create_table(
        'exports',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('search_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('searches.id')),
        sa.Column('export_type', sa.String(50), nullable=False),
        sa.Column('filters', sa.JSON()),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('file_path', sa.String(500)),
        sa.Column('file_size_bytes', sa.Integer()),
        sa.Column('record_count', sa.Integer()),
        sa.Column('error_message', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('completed_at', sa.DateTime(timezone=True)),
        sa.Column('expires_at', sa.DateTime(timezone=True)),
    )
    op.create_index('idx_exports_user_id', 'exports', ['user_id'])
    op.create_index('idx_exports_search_id', 'exports', ['search_id'])
    op.create_index('idx_exports_status', 'exports', ['status'])

    # Create audit_logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id')),
        sa.Column('action', sa.String(100), nullable=False),
        sa.Column('entity_type', sa.String(50), nullable=False),
        sa.Column('entity_id', postgresql.UUID(as_uuid=True)),
        sa.Column('old_values', sa.JSON()),
        sa.Column('new_values', sa.JSON()),
        sa.Column('ip_address', sa.String(45)),
        sa.Column('user_agent', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('idx_audit_logs_user_id', 'audit_logs', ['user_id'])
    op.create_index('idx_audit_logs_entity', 'audit_logs', ['entity_type', 'entity_id'])
    op.create_index('idx_audit_logs_action', 'audit_logs', ['action'])
    op.create_index('idx_audit_logs_created_at', 'audit_logs', ['created_at'])


def downgrade() -> None:
    # Drop tables in reverse order of creation
    op.drop_index('idx_audit_logs_created_at', 'audit_logs')
    op.drop_index('idx_audit_logs_action', 'audit_logs')
    op.drop_index('idx_audit_logs_entity', 'audit_logs')
    op.drop_index('idx_audit_logs_user_id', 'audit_logs')
    op.drop_table('audit_logs')

    op.drop_index('idx_exports_status', 'exports')
    op.drop_index('idx_exports_search_id', 'exports')
    op.drop_index('idx_exports_user_id', 'exports')
    op.drop_table('exports')

    op.drop_index('idx_lead_scores_overall_score', 'lead_scores')
    op.drop_index('idx_lead_scores_lead_id', 'lead_scores')
    op.drop_table('lead_scores')

    op.drop_index('idx_lead_contacts_contact_value', 'lead_contacts')
    op.drop_index('idx_lead_contacts_lead_id', 'lead_contacts')
    op.drop_table('lead_contacts')

    op.drop_index('idx_lead_sources_source_document_id', 'lead_sources')
    op.drop_index('idx_lead_sources_lead_id', 'lead_sources')
    op.drop_table('lead_sources')

    op.drop_index('idx_leads_city', 'leads')
    op.drop_index('idx_leads_country', 'leads')
    op.drop_index('idx_leads_industry', 'leads')
    op.drop_index('idx_leads_website_domain', 'leads')
    op.drop_index('idx_leads_normalised_name', 'leads')
    op.drop_index('idx_leads_business_name', 'leads')
    op.drop_table('leads')

    op.drop_index('idx_source_documents_content_hash', 'source_documents')
    op.drop_index('idx_source_documents_discovered_url_id', 'source_documents')
    op.drop_table('source_documents')

    op.drop_index('idx_discovered_urls_crawl_status', 'discovered_urls')
    op.drop_index('idx_discovered_urls_domain', 'discovered_urls')
    op.drop_index('idx_discovered_urls_url', 'discovered_urls')
    op.drop_index('idx_discovered_urls_search_id', 'discovered_urls')
    op.drop_table('discovered_urls')

    op.drop_index('idx_search_sources_source_name', 'search_sources')
    op.drop_index('idx_search_sources_search_id', 'search_sources')
    op.drop_table('search_sources')

    op.drop_index('idx_search_jobs_priority', 'search_jobs')
    op.drop_index('idx_search_jobs_job_type', 'search_jobs')
    op.drop_index('idx_search_jobs_status', 'search_jobs')
    op.drop_index('idx_search_jobs_search_id', 'search_jobs')
    op.drop_table('search_jobs')

    op.drop_index('idx_searches_created_at', 'searches')
    op.drop_index('idx_searches_status', 'searches')
    op.drop_index('idx_searches_user_id', 'searches')
    op.drop_table('searches')

    op.drop_index('idx_user_roles_role_id', 'user_roles')
    op.drop_index('idx_user_roles_user_id', 'user_roles')
    op.drop_table('user_roles')

    op.drop_index('idx_users_username', 'users')
    op.drop_index('idx_users_email', 'users')
    op.drop_table('users')

    op.drop_index('idx_roles_name', 'roles')
    op.drop_table('roles')
