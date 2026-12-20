# StudyFlow Dashboard

Dashboard section only. Drop `src/` into your Next.js (App Router, Tailwind, `lucide-react`) project.

## Structure

```
src/
  app/dashboard/
    layout.tsx            sidebar + content shell
    page.tsx              Dashboard (stats, recent docs/highlights)
    documents/            My Documents (upload, list, delete)
    highlights/           My Highlights (search, filter, edit, delete)
    chapters/             Chapter Review (pick chapter, see its highlights)
    ai-assistant/         AI Study Assistant (summary, flashcards, quiz, explain, revision)
    study-materials/      Flashcards & Quizzes (flashcard flip viewer, quiz viewer)
    settings/             Settings (sentence completion ON/OFF, color, notifications)
  components/dashboard/   DashboardSidebar, shared UI
  hooks/useAsync.ts       loading / error / refresh
  lib/types.ts            shared data shapes (the contract with the backend)
  lib/api/client.ts       fetch wrapper, token header, error handling
  lib/api/services.ts     one service per sidebar section
  lib/api/mockData.ts     sample data used until the backend exists
```

## Connecting the backend later

1. Create `.env.local`:
   ```
   NEXT_PUBLIC_API_URL=https://your-backend.com/api
   NEXT_PUBLIC_USE_MOCKS=false
   ```
2. Implement the endpoints below. Response shapes are the types in `lib/types.ts`.

| Sidebar item | Endpoint |
|---|---|
| Dashboard | `GET /dashboard/stats` |
| My Documents | `GET /documents`, `POST /documents/upload` (multipart, field `file`), `DELETE /documents/:id` |
| My Highlights | `GET /highlights?documentId=&chapterId=&search=`, `PATCH /highlights/:id`, `DELETE /highlights/:id` |
| Chapter Review | `GET /chapters?documentId=`, `GET /chapters/:id/highlights` |
| AI Study Assistant | `POST /ai/generate` |
| Flashcards & Quizzes | `GET /study-materials`, `GET /study-materials/:id/flashcards`, `GET /study-materials/:id/quiz` |
| Settings | `GET /settings`, `PUT /settings` |

| Auth | `POST /auth/login` `{email,password}` -> `{token,user}`, `POST /auth/register` `{name,email,password}` -> `{token,user}`, `POST /auth/logout`, `GET /auth/me` |

## Authentication

- `/login` and `/register` create a session; `src/proxy.ts` blocks every `/dashboard/*` route
  without a `token` cookie (redirects to `/login?next=...`) and sends logged-in users away from the auth pages.
- The token is stored in localStorage (sent as `Authorization: Bearer <token>`) and in a cookie (read by the proxy).
  See `src/lib/auth.ts`. In production, have the backend set the cookie as HttpOnly + Secure.
- The proxy only checks that a token exists. The backend must validate it on every request.
  A 401 from the API automatically clears the session and returns the user to `/login`.
- Mock mode demo account: `demo@studyflow.com` / `password123`. Registered mock accounts are kept in the browser's localStorage.
