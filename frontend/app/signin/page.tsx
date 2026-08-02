"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import type { FormEvent } from "react";
import { useState } from "react";

import { signIn } from "@/lib/api";

export default function SignInPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setIsSubmitting(true);

    try {
      await signIn({ email, password });
      router.push("/projects");
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Sign in failed");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="sheetShell authShell">
      <section className="authPanel">
        <div>
          <p className="eyebrow">Slate account</p>
          <h1>Sign in</h1>
          <p className="message">
            Access private projects, production packs, and local generated
            assets tied to your account.
          </p>
        </div>

        <form className="authForm" onSubmit={handleSubmit}>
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
              autoComplete="current-password"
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
            {isSubmitting ? "Signing in" : "Sign in"}
          </button>
        </form>

        <p className="authSwitch">
          New to Slate? <Link href="/signup">Create an account</Link>
        </p>
      </section>
    </main>
  );
}
