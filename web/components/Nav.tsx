"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Menu, X, Sparkles, ArrowUpRight } from "lucide-react";
import { Avatar } from "./Avatar";
import type { User } from "@/lib/types";
export default function Nav({ user }: { user: User | null }) {
  const [expanded, set] = useState(false);
  const path = usePathname();
  const links = [
    ["/courses", "Catalog"],
    ["/my-courses", "My courses"],
    ...(user?.role === "student" ? [["/favorites", "Favorites"]] : []),
    ["/assistant", "AI Assistant"],
    ["/chat", "AI Tutor"],
    ...(user?.role === "admin" ? [["/admin/courses", "Admin"]] : [["/about", "About"]]),
  ];
  return (
    <header>
      <div className="frame top">
        <Link href="/" className="brand" onClick={() => set(false)}>
          <svg width="33" height="33" viewBox="0 0 34 34" aria-hidden="true">
            <path fill="#6040ee" d="M0 30V4h7l13 15V4h7v26h-7L7 15v15z" />
            <path fill="#a391ff" d="m27 4 7-4v26l-7 4zM0 4l7-4h7l-7 4z" />
          </svg>
          NEXUS<span>Academy</span>
        </Link>
        <nav id="main-menu" className={expanded ? "open" : ""}>
          {links.map(([url, title]) => (
            <Link
              key={url}
              href={url}
              aria-current={path.startsWith(url) ? "page" : undefined}
              onClick={() => set(false)}
            >
              {url === "/chat" && <Sparkles size={16} />}
              {title}
            </Link>
          ))}
        </nav>
        <div className="row auth">
          {user ? (
            <Link className="avatar" href="/account" aria-label="My account" onClick={() => set(false)}>
              <Avatar avatar={user.avatar} version={user.avatarVersion} name={user.email}/>
            </Link>
          ) : (
            <>
              <Link className="signin" href="/login" onClick={() => set(false)}>
                Sign in
              </Link>
              <Link className="btn dark" href="/register" onClick={() => set(false)}>
                Join free <ArrowUpRight size={16} />
              </Link>
            </>
          )}
          <button
            className="menu"
            aria-label="Toggle navigation"
            aria-expanded={expanded}
            aria-controls="main-menu"
            onClick={() => set(!expanded)}
          >
            {expanded ? <X /> : <Menu />}
          </button>
        </div>
      </div>
    </header>
  );
}
