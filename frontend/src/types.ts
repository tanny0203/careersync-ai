export interface User {
  id: number;
  email: string;
  full_name: string;
  created_at: string;
}

export interface UserProfile {
  id: number;
  user_id: number;
  phone: string;
  location: string;
  headline: string;
  summary: string;
  linkedin_url: string;
  github_url: string;
  portfolio_url: string;
  experience_level: string;
  preferred_roles: string[];
  preferred_locations: string[];
  career_interests: string[];
  source_origin: string;
}

export interface CareerProfile {
  id: number;
  name: string;
  target_role: string;
  priority_skills: string[];
  preferred_locations: string[];
  summary_focus: string;
  is_default: boolean;
}

export interface EducationItem {
  id?: number;
  institution: string;
  degree: string;
  field_of_study?: string;
  start_year?: string;
  end_year?: string;
  year?: string;
  grade?: string;
  highlights?: string;
}

export interface SkillItem {
  id: number;
  name: string;
  category: string;
  proficiency: string;
  source_origin: string;
}

export interface ExperienceItem {
  id?: number;
  company: string;
  role: string;
  employment_type?: string;
  location?: string;
  start_date?: string;
  end_date?: string;
  date_range?: string;
  is_current?: boolean;
  bullets: string[];
  skills_used?: string[];
}

export interface ProjectItem {
  id?: number;
  title: string;
  tech_stack: string[];
  description?: string;
  bullets: string[];
  repo_url?: string;
  live_url?: string;
  role?: string;
  date_range?: string;
}

export interface CertificationItem {
  id?: number;
  name: string;
  issuer?: string;
  issue_date?: string;
  credential_url?: string;
}

export interface ParsedResume {
  contact?: Record<string, string>;
  summary?: string;
  skills?: string[];
  all_detected_skills?: string[];
  education?: EducationItem[];
  experience?: ExperienceItem[];
  projects?: ProjectItem[];
  certifications?: (CertificationItem | string)[];
  achievements?: string[];
  section_order?: string[];
  quality_diagnostics?: {
    missing_sections: string[];
    spelling_grammar_issues: { found: string; suggestion: string; message: string }[];
    weak_descriptions: { phrase: string; text: string; suggestion: string }[];
    repeated_content: { text: string; count: number; type: string }[];
    formatting_issues: string[];
    word_count: number;
  };
}

export interface ResumeRecord {
  id: number;
  title: string;
  original_filename: string;
  file_type: string;
  raw_text: string;
  parsed_data: ParsedResume;
  parsing_warnings: string[];
  extraction_status: string;
  is_master: boolean;
  latest_score?: number | null;
  version_count?: number;
  created_at: string;
  updated_at: string;
}

export interface ResumeVersion {
  id: number;
  resume_id: number;
  job_description_id: number | null;
  version_number: number;
  label: string;
  version_type: string;
  target_company: string;
  target_role: string;
  structured_content: ParsedResume;
  rendered_text: string;
  estimated_score: number | null;
  source_origin: string;
  parent_version_id: number | null;
  is_master_snapshot: boolean;
  created_at: string;
}

export interface CategoryScore {
  key: string;
  label: string;
  score: number;
  max_score: number;
  rule: string;
  evidence: string;
  fix: string;
  why_it_matters: string;
}

export interface ResumeAnalysisReport {
  id: number;
  resume_id: number;
  target_field: string;
  overall_score: number;
  category_scores: CategoryScore[];
  strengths: string[];
  weaknesses: string[];
  missing_sections: string[];
  weak_descriptions: { phrase: string; text: string; suggestion: string }[];
  spelling_grammar_issues: { found: string; suggestion: string; message: string }[];
  formatting_issues: string[];
  repeated_content: { text: string; count: number; type: string }[];
  recommendations: { category: string; priority: string; action: string; why_it_matters: string; potential_gain: number }[];
  scoring_method: string;
  disclaimer: string;
  created_at: string;
}

export interface JobDescription {
  id: number;
  title: string;
  company: string;
  location: string;
  source_url: string;
  raw_text: string;
  extracted_data: {
    title: string;
    company: string;
    location: string;
    required_technical_skills: string[];
    preferred_skills: string[];
    tools: string[];
    education_requirements: string[];
    experience_requirement: string;
    fresher_friendly: boolean;
    responsibilities: string[];
    certifications: string[];
    keywords: string[];
    requirements_breakdown: {
      essential: { name: string; category: string; tier: string }[];
      preferred: { name: string; category: string; tier: string }[];
      additional: { name: string; category: string; tier: string }[];
    };
  };
  is_saved: boolean;
  latest_match?: JobMatchResult | null;
  created_at: string;
}

export interface JobMatchResult {
  id: number;
  resume_id: number;
  job_description_id: number;
  compatibility_score: number;
  proven_score: number;
  claimed_ratio: number;
  proven_skills: { skill: string; category: string; importance: string; evidence: { source: string; excerpt: string }[] }[];
  claimed_skills: { skill: string; category: string; importance: string; reason: string }[];
  missing_skills: { skill: string; category: string; importance: string }[];
  partially_matched: { skill: string; related_skills: string[]; importance: string; reason: string }[];
  relevant_projects: { title: string; matched_skills: string[]; relevance_score: number }[];
  relevant_experience: { role: string; company: string; matched_skills: string[]; relevance_score: number }[];
  missing_keywords: string[];
  qualification_gaps: string[];
  requirements_breakdown: {
    essential: { name: string; category: string; tier: string }[];
    preferred: { name: string; category: string; tier: string }[];
    additional: { name: string; category: string; tier: string }[];
  };
  recommendations: string[];
  explanation: string;
  matching_method: string;
  created_at: string;
  job_title?: string;
  company?: string;
}

export interface FlaggedItem {
  type: 'number' | 'skill' | 'claim' | 'placeholder';
  value: string;
  message: string;
}

export interface ResumeSuggestion {
  id: number;
  resume_id: number;
  job_description_id: number | null;
  batch_id: string;
  section: string;
  target_key: string;
  level: 'minor' | 'recommended' | 'advanced';
  title: string;
  original_content: string;
  suggested_content: string;
  edited_content: string | null;
  reason: string;
  expected_benefit: string;
  evidence_status: 'clean' | 'needs_confirmation' | 'confirmed' | 'blocked';
  flagged_items: FlaggedItem[];
  confirmation_note: string;
  generation_source: string;
  status: 'pending' | 'accepted' | 'rejected';
  source_origin: string;
}

export interface SkillGapReport {
  id: number;
  job_description_id: number;
  job_title?: string;
  company?: string;
  possessed_skills: { skill: string; category: string; evidence_status: string }[];
  needs_improvement: { skill: string; category: string; importance: string; reason: string }[];
  missing_skills: { skill: string; category: string; importance: string }[];
  roadmap: {
    skill: string;
    priority: 'high' | 'medium' | 'low';
    gap_type: string;
    topics: string[];
    mini_project: string;
    certifications: string[];
    resources: { title: string; url: string; type: string }[];
    completed: boolean;
  }[];
  suggested_projects: { skill: string; priority: string; project_idea: string }[];
  certifications: { skill: string; recommendation: string }[];
  progress_percent: number;
}

export interface InterviewQuestion {
  id: number;
  resume_id: number;
  resume_version_id: number | null;
  job_description_id: number | null;
  category: 'resume_based' | 'technical' | 'hr' | 'project_cross' | 'job_specific';
  difficulty: 'beginner' | 'intermediate' | 'advanced';
  question: string;
  source_claim: string;
  suggested_answer: string;
  explanation: string;
  expected_keywords: string[];
}

export interface InterviewSession {
  id: number;
  title: string;
  mode: string;
  difficulty: string;
  status: string;
  question_ids: number[];
  average_score: number | null;
  readiness_score: number | null;
  answered_count?: number;
  total_questions?: number;
  created_at: string;
}

export interface InterviewResponse {
  id: number;
  session_id: number;
  question_id: number;
  answer_text: string;
  overall_score: number;
  communication_score: number;
  structure_score: number;
  technical_score: number;
  feedback: {
    summary: string;
    strengths: string[];
    improvements: string[];
    communication_feedback: string;
    technical_feedback: string;
    model_tip: string;
    evaluation_source: string;
  };
}

export interface ApplicationRecord {
  id: number;
  company_name: string;
  job_role: string;
  job_description_id: number | null;
  resume_version_id: number | null;
  resume_version_label?: string | null;
  job_description_text: string;
  application_date: string;
  job_source_url: string;
  status: string;
  interview_date: string;
  follow_up_date: string;
  notes: string;
  created_at: string;
  updated_at: string;
}

