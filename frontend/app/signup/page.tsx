"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import type { FormEvent } from "react";
import { useState } from "react";

import { signUp } from "@/lib/api";

export default function SignUpPage() {
  const router = useRouter();
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setIsSubmitting(true);

    try {
      await signUp({
        display_name: displayName,
        email,
        password
      });
      router.push("/projects/new");
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Sign up failed");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="sheetShell authShell">
      <section className="authPanel">
        <div>
          <p className="eyebrow">Create account</p>
          <h1>Start using Slate</h1>
          <p className="message">
            Sign up to keep projects private until you approve and publish a
            pack.
          </p>
        </div>

        <form className="authForm" onSubmit={handleSubmit}>
          <label className="field">
            <span>Name</span>
            <input
              autoComplete="name"
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
            />
          </label>

          <label className="field">
            <span>Email</span>
            <input
              autoComplete="email"
              required
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </label>

          <label className="field">
            <span>Password</span>
            <input
              autoComplete="new-password"
              minLength={8}
              required
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>

          <p className="formError" role="status">
            {error}
          </p>

          <button className="primaryButton" disabled={isSubmitting} type="submit">
            {isSubmitting ? "Creating account" : "Create account"}
          </button>
        </form>

        <p className="authSwitch">
          Already have an account? <Link href="/signin">Sign in</Link>
        </p>
      </section>
    </main>
  );
}
