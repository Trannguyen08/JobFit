// API types matching Django + FastAPI schemas

export type Level = "intern" | "fresher" | "junior" | "middle" | "senior" | "tech_lead";

export type SessionStatus = "pending" | "processing" | "completed" | "failed";

export interface User {
  id: string;
  email: string;
  full_name: string;
  created_at: string;
}

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface AuthResponse {
  user: User;
  tokens: AuthTokens;
}

export interface CvProfile {
  id: string;
  raw_text: string;
  parsed_json: {
    full_name?: string;
    email?: string;
    skills?: string[];
    experience_years?: number;
    work_experience?: Array<{
      company: string;
      position: string;
      duration: string;
      description: string;
    }>;
    education?: Array<{
      school: string;
      degree: string;
      major: string;
      year: string;
    }>;
    level_estimate?: Level;
    [key: string]: unknown;
  };
  created_at: string;
}

export interface CrawlLog {
  id: string;
  source_name: string;
  status: "running" | "success" | "failed" | "skipped";
  jobs_found: number;
  error_message: string;
  run_at: string;
}

export interface JobMatch {
  id: string;
  match_score: number;
  embedding_score: number;
  llm_score: number;
  cv_feedback: string;
  ranked_position: number | null;
  created_at: string;
}

export interface ParsedJD {
  source_platform: string;
  source_url: string;
  company_name: string;
  company_industry?: string;
  job_title: string;
  level: Level;
  candidate_requirements: string[];
  job_requirements: string[];
  salary_range?: string | null;
  applicants_count?: number | null;
  posted_at?: string | null;
  location?: string | null;
  benefits?: string[];
  tech_stack?: string[];
}

export interface JobPosting {
  id: string;
  source_name: string;
  source_adapter: string;
  source_url: string;
  parsed_json: ParsedJD;
  posted_at: string | null;
  match: JobMatch | null;
  created_at: string;
}

export interface Session {
  id: string;
  title: string;
  job_query: string;
  level: Level;
  status: SessionStatus;
  total_jobs_found: number;
  cv_file_path: string;
  created_at: string;
  updated_at: string;
  cv_profile?: CvProfile;
  crawl_logs?: CrawlLog[];
  job_count?: number;
}

export interface JobSource {
  id: number;
  name: string;
  base_url: string;
  enabled: boolean;
  adapter_type: string;
  created_at: string;
}

export interface FilterState {
  sources: string[];
  levels: Level[];
  minScore: number;
}
