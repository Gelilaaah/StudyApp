// One service per sidebar section. Each function has:
//   - a mock branch (used while USE_MOCKS is true)
//   - the real backend call, with the endpoint documented in a comment
// When the backend is ready, flip NEXT_PUBLIC_USE_MOCKS=false. Nothing else changes.

import { api, delay, USE_MOCKS } from "./client";
import { getStoredUser } from "../auth";
import {
  mockChapters,
  mockDocuments,
  mockFlashcards,
  mockHighlights,
  mockMaterials,
  mockQuiz,
  mockSettings,
} from "./mockData";
import type {
  AiRequest,
  AiResponse,
  AuthResponse,
  Chapter,
  DashboardStats,
  Flashcard,
  Highlight,
  HighlightFilters,
  LoginInput,
  QuizQuestion,
  RegisterInput,
  StudyDocument,
  StudyMaterial,
  UploadResult,
  UserProfile,
  UserSettings,
} from "../types";

// In-memory copies so mock create/edit/delete feel real during a session.
let docs = [...mockDocuments];
let highlights = [...mockHighlights];
let settings = { ...mockSettings };

/* ---------------- Authentication ---------------- */
// Mock accounts live in this browser's localStorage so you can test the full
// register -> login -> dashboard flow without a backend.
// Demo account that always exists in mock mode:
//   demo@studyflow.com / password123
type StoredUser = UserProfile & { password: string };

const DEMO_USER: StoredUser = {
  id: "demo",
  name: "Demo Student",
  email: "demo@studyflow.com",
  password: "password123",
};
const USERS_KEY = "mock_users";

function readMockUsers(): StoredUser[] {
  try {
    const raw = window.localStorage.getItem(USERS_KEY);
    const list: StoredUser[] = raw ? JSON.parse(raw) : [];
    return [DEMO_USER, ...list.filter((u) => u.email !== DEMO_USER.email)];
  } catch {
    return [DEMO_USER];
  }
}

function toProfile({ password: _password, ...profile }: StoredUser): UserProfile {
  return profile;
}

export const authService = {
  // POST /auth/login   body: { email, password }   ->   { token, user }
  async login(input: LoginInput): Promise<AuthResponse> {
    if (USE_MOCKS) {
      await delay(600);
      const email = input.email.trim().toLowerCase();
      const user = readMockUsers().find((u) => u.email === email && u.password === input.password);
      if (!user) throw new Error("Incorrect email or password.");
      return { token: `mock-token-${user.id}`, user: toProfile(user) };
    }
    return api.post<AuthResponse>("/auth/login", input);
  },

  // POST /auth/register   body: { name, email, password }   ->   { token, user }
  async register(input: RegisterInput): Promise<AuthResponse> {
    if (USE_MOCKS) {
      await delay(700);
      const email = input.email.trim().toLowerCase();
      const users = readMockUsers();
      if (users.some((u) => u.email === email)) {
        throw new Error("An account with this email already exists.");
      }
      const user: StoredUser = { id: `u${Date.now()}`, name: input.name.trim(), email, password: input.password };
      window.localStorage.setItem(USERS_KEY, JSON.stringify([...users.filter((u) => u.id !== "demo"), user]));
      return { token: `mock-token-${user.id}`, user: toProfile(user) };
    }
    return api.post<AuthResponse>("/auth/register", input);
  },

  // POST /auth/logout
  async logout(): Promise<void> {
    if (USE_MOCKS) return;
    await api.post("/auth/logout");
  },
};

/* ---------------- Current user (header profile) ---------------- */
export const userService = {
  // GET /auth/me
  async me(): Promise<UserProfile> {
    if (USE_MOCKS) {
      await delay(200);
      return getStoredUser() ?? { id: "demo", name: DEMO_USER.name, email: DEMO_USER.email };
    }
    return api.get<UserProfile>("/auth/me");
  },
};

/* ---------------- Dashboard overview ---------------- */
export const dashboardService = {
  // GET /dashboard/stats
  async getStats(): Promise<DashboardStats> {
    if (USE_MOCKS) {
      await delay();
      return {
        documents: docs.length,
        highlights: highlights.length,
        chapters: mockChapters.length,
        studyMaterials: mockMaterials.length,
      };
    }
    return api.get<DashboardStats>("/dashboard/stats");
  },
};

/* ---------------- My Documents ---------------- */
export const documentService = {
  // GET /documents
  async list(): Promise<StudyDocument[]> {
    if (USE_MOCKS) {
      await delay();
      return docs;
    }
    return api.get<StudyDocument[]>("/documents");
  },

  // POST /documents/upload  (multipart/form-data, field "file")
  async upload(file: File): Promise<UploadResult> {
    if (USE_MOCKS) {
      await delay(900);
      const ext = (file.name.split(".").pop() ?? "pdf").toLowerCase() as StudyDocument["format"];
      const document: StudyDocument = {
        id: `d${Date.now()}`,
        title: file.name.replace(/\.[^.]+$/, ""),
        format: ext,
        sizeBytes: file.size,
        pageCount: 0,
        status: "processing",
        highlightCount: 0,
        chapterCount: 0,
        uploadedAt: new Date().toISOString(),
      };
      docs = [document, ...docs];
      return { document };
    }
    const form = new FormData();
    form.append("file", file);
    return api.upload<UploadResult>("/documents/upload", form);
  },

  // DELETE /documents/:id
  async remove(id: string): Promise<void> {
    if (USE_MOCKS) {
      await delay(200);
      docs = docs.filter((d) => d.id !== id);
      highlights = highlights.filter((h) => h.documentId !== id);
      return;
    }
    return api.delete(`/documents/${id}`);
  },
};

/* ---------------- My Highlights ---------------- */
export const highlightService = {
  // GET /highlights?documentId=&chapterId=&search=
  async list(filters: HighlightFilters = {}): Promise<Highlight[]> {
    if (USE_MOCKS) {
      await delay();
      return highlights.filter(
        (h) =>
          (!filters.documentId || h.documentId === filters.documentId) &&
          (!filters.chapterId || h.chapterId === filters.chapterId) &&
          (!filters.search || h.text.toLowerCase().includes(filters.search.toLowerCase()))
      );
    }
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => v && params.set(k, v));
    return api.get<Highlight[]>(`/highlights?${params.toString()}`);
  },

  // PATCH /highlights/:id   body: { text?, note?, color? }
  async update(id: string, patch: Partial<Pick<Highlight, "text" | "note" | "color">>): Promise<Highlight> {
    if (USE_MOCKS) {
      await delay(200);
      highlights = highlights.map((h) => (h.id === id ? { ...h, ...patch } : h));
      return highlights.find((h) => h.id === id)!;
    }
    return api.patch<Highlight>(`/highlights/${id}`, patch);
  },

  // DELETE /highlights/:id
  async remove(id: string): Promise<void> {
    if (USE_MOCKS) {
      await delay(200);
      highlights = highlights.filter((h) => h.id !== id);
      return;
    }
    return api.delete(`/highlights/${id}`);
  },
};

/* ---------------- Chapter Review ---------------- */
export const chapterService = {
  // GET /chapters?documentId=
  async list(documentId?: string): Promise<Chapter[]> {
    if (USE_MOCKS) {
      await delay();
      return mockChapters.filter((c) => !documentId || c.documentId === documentId);
    }
    return api.get<Chapter[]>(`/chapters${documentId ? `?documentId=${documentId}` : ""}`);
  },

  // GET /chapters/:id/highlights
  async highlights(chapterId: string): Promise<Highlight[]> {
    if (USE_MOCKS) {
      await delay(250);
      return highlights.filter((h) => h.chapterId === chapterId);
    }
    return api.get<Highlight[]>(`/chapters/${chapterId}/highlights`);
  },
};

/* ---------------- AI Study Assistant ---------------- */
export const aiService = {
  // POST /ai/generate   body: AiRequest
  async generate(req: AiRequest): Promise<AiResponse> {
    if (USE_MOCKS) {
      await delay(1200);
      return {
        id: `r${Date.now()}`,
        action: req.action,
        content: `(Mock ${req.action}) This is where the AI-generated result will appear once the backend is connected.`,
        createdAt: new Date().toISOString(),
      };
    }
    return api.post<AiResponse>("/ai/generate", req);
  },
};

/* ---------------- Flashcards & Quizzes ---------------- */
export const studyMaterialService = {
  // GET /study-materials
  async list(): Promise<StudyMaterial[]> {
    if (USE_MOCKS) {
      await delay();
      return mockMaterials;
    }
    return api.get<StudyMaterial[]>("/study-materials");
  },

  // GET /study-materials/:id/flashcards
  async flashcards(id: string): Promise<Flashcard[]> {
    if (USE_MOCKS) {
      await delay(250);
      return mockFlashcards;
    }
    return api.get<Flashcard[]>(`/study-materials/${id}/flashcards`);
  },

  // GET /study-materials/:id/quiz
  async quiz(id: string): Promise<QuizQuestion[]> {
    if (USE_MOCKS) {
      await delay(250);
      return mockQuiz;
    }
    return api.get<QuizQuestion[]>(`/study-materials/${id}/quiz`);
  },
};

/* ---------------- Settings ---------------- */
export const settingsService = {
  // GET /settings
  async get(): Promise<UserSettings> {
    if (USE_MOCKS) {
      await delay(200);
      return settings;
    }
    return api.get<UserSettings>("/settings");
  },

  // PUT /settings   (sentenceCompletion ON/OFF lives here)
  async update(next: UserSettings): Promise<UserSettings> {
    if (USE_MOCKS) {
      await delay(200);
      settings = next;
      return settings;
    }
    return api.put<UserSettings>("/settings", next);
  },
};
