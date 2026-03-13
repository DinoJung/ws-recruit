export interface User {
  id: string;
  email: string;
  name: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface ThreeC {
  customer?: string;
  company?: string;
  competitor?: string;
}

export interface FourP {
  product?: string;
  price?: string;
  place?: string;
  promotion?: string;
}

export interface Experience {
  id: string;
  user_id: string;
  title: string;
  description?: string;
  three_c?: ThreeC;
  four_p?: FourP;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface JobPosting {
  id: string;
  user_id: string;
  company_name: string;
  position_title: string;
  raw_text: string;
  analyzed_requirements?: Record<string, unknown>;
  source_url?: string;
  created_at: string;
}

export interface Generation {
  id: string;
  user_id: string;
  job_posting_id: string;
  question_type: string;
  template_variant: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  tone: string;
  char_limit: number;
  result_text?: string;
  pipeline_metadata?: {
    stages?: Record<string, { model: string; timing_ms: number }>;
    total_timing_ms?: number;
    experiences_used?: string[];
    template_id?: string;
    error?: string;
  };
  created_at: string;
  completed_at?: string;
}

export interface GenerationRequest {
  job_posting_id: string;
  question_type: string;
  template_variant: string;
  tone?: string;
  char_limit?: number;
  selected_experience_ids?: string[];
}
