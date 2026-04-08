import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
export default function proxy(request: NextRequest) {
  const at = request.cookies.get("accessToken")?.value;
  const ur = request.cookies.get("userRole")?.value;
  const { pathname } = request.nextUrl;
  if (!at) {
    const allowed = ["/login", "/register", "/plan", "/features"];
    if (pathname === "/" || allowed.some(p => pathname.startsWith(p))) return NextResponse.next();
    return NextResponse.redirect(new URL("/login", request.url));
  }
  if (ur === "admin") {
    if (pathname.startsWith("/admin")) return NextResponse.next();
    return NextResponse.redirect(new URL("/admin", request.url));
  }
  const allowed = ["/plan", "/result", "/upload", "/dashboard", "/patients"];
  if (allowed.some(p => pathname.startsWith(p)) && pathname !== "/") return NextResponse.next();
  return NextResponse.redirect(new URL("/dashboard", request.url));
}
export const config = {
  matcher: ["/", "/login", "/register", "/plan/:path*", "/features/:path*", "/result/:path*", "/upload/:path*", "/admin/:path*", "/dashboard/:path*", "/patients/:path*"],
}