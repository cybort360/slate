"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { getCurrentUser, signOut } from "@/lib/api";
import type { UserResponse } from "@/lib/api";

export default function AppNav() {
  const pathname = usePathname();
  const [user, setUser] = useState<UserResponse | null>(null);

  useEffect(() => {
    let isMounted = true;

    async function loadUser() {
      try {
        const currentUser = await getCurrentUser();
        if (isMounted) {
          setUser(currentUser);
        }
      } catch {
        if (isMounted) {
          setUser(null);
        }
      }
    }

    loadUser();

    return () => {
      isMounted = false;
    };
  }, [pathname]);

  async function handleSignOut() {
    await signOut();
    setUser(null);
    window.location.href = "/";
  }

  return (
    <nav className="appNav" aria-label="Primary navigation">
      <Link className="brandMark" href="/">
        SLATE
      </Link>
      <div className="navLinks">
        <Link href="/projects">Projects</Link>
        <Link href="/architecture">Architecture</Link>
        {user ? <Link href="/account">Account</Link> : null}
      </div>
      <span className="navSheetMeta" suppressHydrationWarning>
        Sheet U·01 — {sheetDate()}
      </span>
      {user ? (
        <button className="navAvatar" onClick={handleSignOut} type="button">
          {initials(user.display_name || user.email)}
        </button>
      ) : (
        <Link className="navAuthLink" href="/signin">
          Sign in
        </Link>
      )}
    </nav>
  );
}

function sheetDate(): string {
  return new Date().toISOString().slice(0, 10);
}

function initials(value: string): string {
  return value
    .split(/[\s@.]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
}
