import type {
  Chapter,
  Flashcard,
  Highlight,
  QuizQuestion,
  StudyDocument,
  StudyMaterial,
  UserSettings,
} from "../types";

export const mockDocuments: StudyDocument[] = [
  { id: "d1", title: "Cell Biology Lecture Notes", format: "pdf", sizeBytes: 2_400_000, pageCount: 48, status: "ready", highlightCount: 14, chapterCount: 4, uploadedAt: "2026-12-10T09:00:00Z" },
  { id: "d2", title: "Introduction to Economics", format: "pptx", sizeBytes: 5_100_000, pageCount: 62, status: "ready", highlightCount: 9, chapterCount: 3, uploadedAt: "2026-12-12T14:30:00Z" },
  { id: "d3", title: "Software Engineering Report", format: "docx", sizeBytes: 820_000, pageCount: 20, status: "processing", highlightCount: 0, chapterCount: 0, uploadedAt: "2026-12-19T18:10:00Z" },
];

export const mockChapters: Chapter[] = [
  { id: "c1", documentId: "d1", documentTitle: "Cell Biology Lecture Notes", title: "Chapter 1: The Cell", order: 1, highlightCount: 5 },
  { id: "c2", documentId: "d1", documentTitle: "Cell Biology Lecture Notes", title: "Chapter 2: Membranes", order: 2, highlightCount: 4 },
  { id: "c3", documentId: "d1", documentTitle: "Cell Biology Lecture Notes", title: "Chapter 3: Energy", order: 3, highlightCount: 5 },
  { id: "c4", documentId: "d2", documentTitle: "Introduction to Economics", title: "Chapter 1: Scarcity", order: 1, highlightCount: 4 },
  { id: "c5", documentId: "d2", documentTitle: "Introduction to Economics", title: "Chapter 2: Supply and Demand", order: 2, highlightCount: 5 },
];

export const mockHighlights: Highlight[] = [
  { id: "h1", documentId: "d1", documentTitle: "Cell Biology Lecture Notes", chapterId: "c1", chapterTitle: "Chapter 1: The Cell", text: "The cell is the basic structural and functional unit of all living organisms.", originalText: "basic structural and functional unit", pageOrSlide: 3, color: "#FDE68A", source: "in-app", createdAt: "2026-12-11T10:00:00Z" },
  { id: "h2", documentId: "d1", documentTitle: "Cell Biology Lecture Notes", chapterId: "c2", chapterTitle: "Chapter 2: Membranes", text: "The plasma membrane controls what enters and leaves the cell.", originalText: "The plasma membrane controls what enters and leaves the cell.", pageOrSlide: 14, color: "#BBF7D0", source: "imported", note: "Likely exam question", createdAt: "2026-12-11T10:20:00Z" },
  { id: "h3", documentId: "d1", documentTitle: "Cell Biology Lecture Notes", chapterId: "c3", chapterTitle: "Chapter 3: Energy", text: "Mitochondria generate most of the cell's supply of ATP.", originalText: "Mitochondria generate most", pageOrSlide: 27, color: "#FBCFE8", source: "in-app", createdAt: "2026-12-11T11:00:00Z" },
  { id: "h4", documentId: "d2", documentTitle: "Introduction to Economics", chapterId: "c4", chapterTitle: "Chapter 1: Scarcity", text: "Scarcity forces individuals and societies to make choices about how to use limited resources.", originalText: "Scarcity forces individuals", pageOrSlide: 5, color: "#BFDBFE", source: "in-app", createdAt: "2026-12-12T15:00:00Z" },
  { id: "h5", documentId: "d2", documentTitle: "Introduction to Economics", chapterId: "c5", chapterTitle: "Chapter 2: Supply and Demand", text: "When demand rises and supply stays constant, the equilibrium price increases.", originalText: "equilibrium price increases", pageOrSlide: 21, color: "#FDE68A", source: "imported", createdAt: "2026-12-12T15:30:00Z" },
];

export const mockMaterials: StudyMaterial[] = [
  { id: "m1", type: "flashcards", title: "Cell Basics Flashcards", sourceLabel: "Chapter 1 — Cell Biology Lecture Notes", itemCount: 12, createdAt: "2026-12-13T08:00:00Z" },
  { id: "m2", type: "quiz", title: "Economics Quiz", sourceLabel: "Chapter 2 — Introduction to Economics", itemCount: 8, createdAt: "2026-12-14T08:00:00Z" },
  { id: "m3", type: "summary", title: "Membranes Summary", sourceLabel: "Chapter 2 — Cell Biology Lecture Notes", itemCount: 1, createdAt: "2026-12-15T08:00:00Z" },
];

export const mockFlashcards: Flashcard[] = [
  { id: "f1", question: "What is the basic unit of life?", answer: "The cell." },
  { id: "f2", question: "Which organelle produces most ATP?", answer: "The mitochondrion." },
  { id: "f3", question: "What does the plasma membrane do?", answer: "It controls what enters and leaves the cell." },
];

export const mockQuiz: QuizQuestion[] = [
  { id: "q1", question: "What happens to equilibrium price when demand rises and supply is constant?", options: ["It falls", "It rises", "It stays the same", "It becomes zero"], correctIndex: 1, explanation: "Higher demand against fixed supply pushes the price up." },
  { id: "q2", question: "Scarcity forces societies to...", options: ["Stop producing", "Make choices", "Eliminate demand", "Raise taxes"], correctIndex: 1, explanation: "Limited resources require trade-offs." },
];

export const mockSettings: UserSettings = {
  sentenceCompletion: true,
  defaultHighlightColor: "#FDE68A",
  emailNotifications: false,
};
