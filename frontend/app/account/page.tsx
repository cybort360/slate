"use client";

import type { FormEvent } from "react";
import { useEffect, useState } from "react";

import { getCurrentUser, getUsage, updateProfile } from "@/lib/api";
import type { UsageResponse, UserResponse } from "@/lib/api";

type AccountState =
  | { kind: "loading" }
  | { kind: "ready"; user: UserResponse; usage: UsageResponse }
  | { kind: "error"; message: string };

export default function AccountPage() {
  const [accountState, setAccountState] = useState<AccountState>({
    kind: "loading"
  });
  const [displayName, setDisplayName] = useState("");
  const [message, setMessage] = useState("");

  async function loadAccount() {
    const user = await getCurrentUser();

    if (!user) {
      setAccountState({ kind: "error", message: "Sign in required" });
      return;
    }

    const usage = await getUsage();
    setDisplayName(user.display_name);
    setAccountState({ kind: "ready", user, usage });
  }

  useEffect(() => {
    loadAccount().catch((error) => {
      setAccountState({
        kind: "error",
        message: error instanceof Error ? error.message : "Account lookup failed"
      });
    });
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");

    try {
      const user = await updateProfile({ display_name: displayName });
      const usage = await getUsage();
      setAccountState({ kind: "ready", user, usage });
      setMessage("Profile saved");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Profile update failed");
    }
  }

  return (
    <main className="sheetShell">
      <section className="projectStage detailStage">
        <header className="projectHeader">
          <div>
            <p className="eyebrow">Account</p>
            <h1>Settings</h1>
          </div>
        </header>

        {accountState.kind === "loading" ? (
          <p className="message">Loading account</p>
        ) : null}

        {accountState.kind === "error" ? (
          <section className="emptyPanel">
            <h2>Account unavailable</h2>
            <p>{accountState.message}</p>
          </section>
        ) : null}

        {accountState.kind === "ready" ? (
          <div className="cockpitGrid">
            <section className="revisionBlock">
              <div className="sectionHeader">
                <h2>Profile</h2>
                <p>{message}</p>
              </div>
              <form className="revisionForm" onSubmit={handleSubmit}>
                <label className="field">
                  <span>Display name</span>
                  <input
                    value={displayName}
                    onChange={(event) => setDisplayName(event.target.value)}
                  />
                </label>
                <button className="primaryButton" type="submit">
                  Save profile
                </button>
              </form>
            </section>

            <section className="progressBlock">
              <div className="sectionHeader">
                <h2>Usage</h2>
                <p>{accountState.user.email}</p>
              </div>
              <dl className="usageGrid">
                <div>
                  <dt>Plan</dt>
                  <dd>{accountState.usage.plan}</dd>
                </div>
                <div>
                  <dt>Used</dt>
                  <dd>{accountState.usage.generation_count}</dd>
                </div>
                <div>
                  <dt>Limit</dt>
                  <dd>{accountState.usage.generation_limit}</dd>
                </div>
                <div>
                  <dt>Remaining</dt>
                  <dd>{accountState.usage.generation_remaining}</dd>
                </div>
              </dl>
            </section>
          </div>
        ) : null}
      </section>
    </main>
  );
}
