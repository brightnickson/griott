export interface User {
  id: string
  email: string
  username: string
  full_name?: string
  is_active: boolean
  roles: string[]
  created_at: string
  last_login_at?: string
}

export interface Search {
  id: string
  user_id: string
  original_query: string
  structured_query: Record<string, any>
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  target_count: number
  actual_count: number
  search_intent?: string
  target_type?: string
  error_message?: string
  created_at: string
  started_at?: string
  completed_at?: string
}

export interface Lead {
  id: string
  business_name: string
  normalised_name: string
  description?: string
  industry?: string
  sub_industry?: string
  country?: string
  city?: string
  region?: string
  address?: string
  website?: string
  website_domain?: string
  has_website: boolean
  linkedin_url?: string
  other_social_urls?: Record<string, string>
  services?: string[]
  products?: string[]
  business_type?: string
  employee_count_range?: string
  revenue_range?: string
  year_established?: number
  verification_status: 'unverified' | 'verified' | 'disputed'
  first_discovered_at: string
  last_updated_at: string
  data_quality_score?: number
  overall_score?: number
}

export interface LeadContact {
  id: string
  lead_id: string
  contact_type: string
  contact_value: string
  is_primary: boolean
  contact_label?: string
  verification_status: string
  last_verified_at?: string
  created_at: string
}

export interface Export {
  id: string
  user_id: string
  search_id?: string
  export_type: 'csv' | 'excel' | 'pdf'
  filters?: Record<string, any>
  status: 'pending' | 'generating' | 'completed' | 'failed'
  file_path?: string
  file_size_bytes?: number
  record_count?: number
  error_message?: string
  created_at: string
  completed_at?: string
  expires_at?: string
}

export interface DashboardStats {
  total_searches: number
  total_leads: number
  unique_businesses: number
  recent_searches: Search[]
  source_performance: Array<{
    source_name: string
    success_rate: number
    total_searches: number
  }>
  recent_exports: Export[]
}
