"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearAuth, getUser } from "@/lib/api";
import SystemStatusPanel from "@/components/SystemStatusPanel";

const links = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/resume", label: "Resume" },
  { href: "/jd", label: "Job Description" },
  { href: "/matching", label: "Skill Matching" },
  { href: "/interview", label: "AI Interview" },
  { href: "/quiz", label: "Technical Quiz" },
  { href: "/aptitude", label: "Aptitude" },
];

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const user = getUser();

  if (pathname === "/login" || pathname === "/register") {
    return <>{children}</>;
  }

  return (
    <>
      <nav className="nav">
        <div>
          <strong style={{ color: "var(--accent2)" }}>AI Interview Intelligence</strong>
          {user && <span style={{ marginLeft: 12, color: "var(--muted)", fontSize: 13 }}>{user.name}</span>}
        </div>
        <div className="nav-links">
          {links.map((l) => (
            <Link key={l.href} href={l.href} className={pathname === l.href ? "active" : ""}>
              {l.label}
            </Link>
          ))}
          {user ? (
            <button
              className="btn btn-secondary"
              style={{ padding: "6px 12px" }}
              onClick={() => { clearAuth(); router.push("/login"); }}
            >
              Logout
            </button>
          ) : (
            <Link href="/login">Login</Link>
          )}
        </div>
      </nav>
      <div className="container">
        <SystemStatusPanel />
        {children}
      </div>
    </>
  );
}
