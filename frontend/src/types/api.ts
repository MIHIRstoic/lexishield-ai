export type RiskLevel = 'low' | 'medium' | 'high'

export interface RiskItem {
  id?: number
  risk_type: string
  risk_level: RiskLevel
  evidence?: string | null
  reason?: string | null
  recommendation?: string | null
  rule_id?: string | null
}

export interface RiskCategory {
  key: string
  label: string
  level: string
  keywords: string[]
  explanation: string
}

export interface Clause {
  id?: number
  clause_id?: string
  clause_number?: string | null
  clause_type?: string | null
  heading?: string | null
  text: string
  page_number?: number | null
  confidence?: number | null
  risk_score?: number | null
  risk_level?: RiskLevel | null
  category?: {
    key: string
    label: string
    level: string
  }
  explanation?: string
  signals?: string[]
  alternatives?: Array<{ label: string; score: number }>
  risks: RiskItem[]
}

export interface Contract {
  id: number
  filename: string
  contract_type?: string | null
  domain?: string | null
  domain_confidence?: number | null
  page_count?: number | null
  upload_date?: string
  status: string
  overall_score?: number | null
  classifier_used?: string | null
  rejection_reason?: string
  clauses: Clause[]
  missing_protections?: string[]
}

export interface AnalysisResult {
  status: 'Accepted' | 'Rejected'
  document?: {
    filename: string
    page_count: number
    char_count: number
    total_clauses: number
  }
  domain?: { domain: string; domain_confidence: number } | string
  domain_confidence?: number
  contract_type?: { contract_type: string; contract_type_confidence: number }
  summary?: {
    overall_score: number
    risk_level: RiskLevel
    tier_counts: Record<RiskLevel, number>
    top_risks: RiskItem[]
  }
  clauses?: Clause[]
  reason?: string
  meta?: {
    classifier_used: string
    confidence_threshold: number
    domain_threshold: number
    duration_ms: number
  }
}
