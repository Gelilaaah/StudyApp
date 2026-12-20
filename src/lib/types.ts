// Shared domain types. These mirror what the backend should return,
// so the frontend and backend can agree on one contract.

export type DocumentFormat = "pdf" | "pptx" | "ppt" | "docx" | "doc";
export type ProcessingStatus = "uploaded" | "processing" | "ready" | "failed";

export interface StudyDocument {
  id: string;
  title: string;
  format: DocumentFormat;
  sizeBytes: number;
  pageCount: number;
  status: ProcessingStatus;
  highlightCount: number;
  chapterCount: number;
  uploadedAt: string; // ISO date
}

export interface Chapter {
  id: string;
  documentId: string;
  documentTitle: string;
  title: string;
  order: number;
  highlightCount: number;
}

export type HighlightSource = "in-app" | "imported";

export interface Highlight {
  id: string;
  documentId: string;
  documentTitle: string;
  chapterId: string | null;
  chapterTitle: string | null;
  text: string;
  originalText: string; // exactly what the user selected, before sentence completion
  pageOrSlide: number;
  color: string;
  source: HighlightSource;
  note?: string;
  createdAt: string;
}

export interface HighlightFilters {
  documentId?: string;
  chapterId?: string;
  search?: string;
}

export type StudyMaterialType = "summary" | "flashcards" | "quiz";

export interface Flashcard {
  id: string;
  question: string;
  answer: string;
}

export interface QuizQuestion {
  id: string;
  question: string;
  options: string[];
  correctIndex: number;
  explanation: string;
}

export interface StudyMaterial {
  id: string;
  type: StudyMaterialType;
  title: string;
  sourceLabel: string; // e.g. "Chapter 2 — Biology Notes"
  itemCount: number;
  createdAt: string;
}

export interface AiRequest {
  action: "summary" | "flashcards" | "quiz" | "explain" | "revision";
  documentId?: string;
  chapterId?: string;
  highlightIds?: string[];
  prompt?: string;
}

export interface AiResponse {
  id: string;
  action: AiRequest["action"];
  content: string;
  createdAt: string;
}

export interface UserSettings {
  sentenceCompletion: boolean;
  defaultHighlightColor: string;
  emailNotifications: boolean;
}

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  avatarUrl?: string;
}

export interface LoginInput {
  email: string;
  password: string;
}

export interface RegisterInput {
  name: string;
  email: string;
  password: string;
}

export interface AuthResponse {
  token: string;
  user: UserProfile;
}

export interface DashboardStats {
  documents: number;
  highlights: number;
  chapters: number;
  studyMaterials: number;
}

export interface UploadResult {
  document: StudyDocument;
}
