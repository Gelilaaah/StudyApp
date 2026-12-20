import { NextResponse, type NextRequest } from "next/server";

// Route guard (Next.js 16 "proxy", the successor to middleware).
//  - No session  -> /dashboard/* redirects to /login?next=<page>
//  - Has session -> /login and /register redirect to /dashboard
// This only checks that a token cookie exists. The backend must still validate
// the token on every API request.
export function proxy(request: NextRequest) {
  const token = request.cookies.get("studyflow_token")?.value;
  const { pathname } = request.nextUrl;

  const isProtected = pathname === "/dashboard" || pathname.startsWith("/dashboard/");
  const isAuthPage = pathname === "/login" || pathname === "/register";

  if (isProtected && !token) {
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    url.search = "";
    url.searchParams.set("next", pathname);
    return NextResponse.redirect(url);
  }

  if (isAuthPage && token) {
    const url = request.nextUrl.clone();
    url.pathname = "/dashboard";
    url.search = "";
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/dashboard/:path*", "/login", "/register"],
};
