export interface SourceRef {
  chunk_id: string;
  citation_path: string;
  page_start: number;
  page_end: number;
  authority_label: string;
  tax_year?: string | null;
}

export interface LegalTerm {
  term: string;
  definition_english: string;
  definition_urdu: string;
  sources: SourceRef[];
}

export interface SectionAnalysis {
  section_number: string;
  title: string;
  summary: string;
  simple_english: string;
  urdu_explanation: string;
  key_conditions: string[];
  exceptions: string[];
  example: string;
  sources: SourceRef[];
}

export interface ComparisonTable {
  title: string;
  headers: string[];
  rows: string[][];
  sources: SourceRef[];
}

export interface ChapterNotes {
  topic_title: string;
  detailed_notes: string;
  simple_english_overview: string;
  urdu_overview: string;
  legal_terminology: LegalTerm[];
  section_analyses: SectionAnalysis[];
  comparison_tables: ComparisonTable[];
  revision_summary: string[];
  sources: SourceRef[];
}

export interface CaseStudy {
  case_id: string;
  title: string;
  difficulty: "beginner" | "intermediate" | "advanced";
  scenario: string;
  questions: string[];
  relevant_provisions: string[];
  hints: string[];
  detailed_solution: string;
  incorrect_approaches: string[];
  sources: SourceRef[];
}

export interface Flashcard {
  card_id: string;
  kind: "concept" | "definition" | "section_recall" | "tax_rate" | "mnemonic" | "exception";
  front: string;
  back: string;
  mnemonic_or_tip?: string | null;
  sources: SourceRef[];
}

export interface MermaidDiagram {
  diagram_id: string;
  title: string;
  diagram_type: string;
  mermaid_code: string;
  caption: string;
  sources: SourceRef[];
}

export interface QuizQuestion {
  question_id: string;
  question_type: "mcq" | "scenario" | "short_answer";
  difficulty: "beginner" | "intermediate" | "advanced";
  prompt: string;
  options: string[];
  correct_answer: string;
  explanation: string;
  sources: SourceRef[];
}

export interface VerificationResult {
  passed: boolean;
  total_references_checked: number;
  valid_references: number;
  invalid_references: string[];
  mermaid_valid: boolean;
  mermaid_errors: string[];
  warnings: string[];
}

export interface StudyPack {
  slug: string;
  topic: string;
  generated_at: string;
  generation_mode: string;
  notes: ChapterNotes;
  case_studies: CaseStudy[];
  flashcards: Flashcard[];
  diagrams: MermaidDiagram[];
  quiz_questions: QuizQuestion[];
  verification: VerificationResult;
}

export interface PackSummary {
  slug: string;
  topic: string;
  generated_at: string;
  generation_mode: string;
  verification_passed: boolean;
  valid_references: number;
  total_references_checked: number;
  mermaid_valid: boolean;
  case_count: number;
  flashcard_count: number;
  diagram_count: number;
  quiz_count: number;
  best_quiz_score?: number | null;
}

export interface SourceSummary {
  source_id: string;
  file_name: string;
  document_type: string;
  tax_year?: string | null;
  total_pages: number;
  pages_with_text: number;
  table_count: number;
  unit_count: number;
}

export interface OverviewResponse {
  sources: SourceSummary[];
  packs: PackSummary[];
  stats: {
    total_packs: number;
    completed_cases: number;
    mastered_flashcards: number;
    review_flashcards: number;
    quiz_attempts: number;
    total_chunks: number;
  };
  neon_configured: boolean;
  gemini_configured: boolean;
}

export interface Citation {
  chunk_id: string;
  source_id: string;
  document_type: string;
  authority_label: string;
  tax_year?: string | null;
  citation_path: string;
  page_start: number;
  page_end: number;
  excerpt: string;
}

export interface GroundedAnswer {
  query: string;
  answered: boolean;
  answer_text: string;
  statutory_citations: Citation[];
  non_statutory_citations: Citation[];
  warnings: string[];
  verification_passed: boolean;
  mode: string;
}

export interface QuizAttempt {
  slug: string;
  score: number;
  total: number;
  percentage: number;
  taken_at: string;
}

export interface LearningProgress {
  completed_cases: string[];
  mastered_flashcards: string[];
  review_flashcards: string[];
  quiz_attempts: QuizAttempt[];
}
