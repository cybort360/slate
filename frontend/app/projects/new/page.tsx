"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";

import { createProject, getCurrentUser } from "@/lib/api";
import type { ProjectPayload } from "@/lib/api";

const emptyForm: ProjectPayload = {
  title: "",
  source_scene: "",
  genre: "",
  visual_style: "",
  aspect_ratio: "2.39:1",
  storyboard_frame_count: 8,
  director_note: ""
};

const rainAtTerminalNine: ProjectPayload = {
  title: "Rain at Terminal 9",
  source_scene:
    "Rain hammers the glass roof of Terminal 9. Mara grips a silver case, watches the departure board die, and hears footsteps break into a run behind her.",
  genre: "Near-future thriller",
  visual_style: "Rain-soaked noir with practical terminal lighting",
  aspect_ratio: "2.39:1",
  storyboard_frame_count: 8,
  director_note:
    "Keep the tension grounded. Build the first board around reflections, flickering signage, and Mara tracking exits before the chase starts."
};

const aspectRatios = ["16:9", "2.39:1", "1.85:1", "4:3"];

export default function NewProjectPage() {
  const router = useRouter();
  const [form, setForm] = useState<ProjectPayload>(emptyForm);
  const [error, setError] = useState("");
  const [authState, setAuthState] = useState<"loading" | "signed-in" | "signed-out">(
    "loading"
  );
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    let isMounted = true;

    async function loadSession() {
      try {
        const user = await getCurrentUser();
        if (isMounted) {
          setAuthState(user ? "signed-in" : "signed-out");
        }
      } catch {
        if (isMounted) {
          setAuthState("signed-out");
        }
      }
    }

    loadSession();

    return () => {
      isMounted = false;
    };
  }, []);

  function updateField(
    field: keyof ProjectPayload,
    value: string | number
  ) {
    setForm((current) => ({
      ...current,
      [field]: value
    }));
  }

  async function submitProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await createAndOpenProject(form);
  }

  async function seedDemoProject() {
    setForm(rainAtTerminalNine);
    await createAndOpenProject(rainAtTerminalNine);
  }

  async function createAndOpenProject(payload: ProjectPayload) {
    setError("");
    setIsSubmitting(true);

    try {
      const project = await createProject(payload);
      router.push(`/projects/${project.id}`);
    } catch (caughtError) {
      const message =
        caughtError instanceof Error
          ? caughtError.message
          : "Project creation failed";
      setError(message);
      setIsSubmitting(false);
    }
  }

  return (
    <main className="sheetShell">
      <section className="projectStage createStage">
        <header className="projectHeader">
          <div>
            <p className="eyebrow">New project</p>
            <h1>Production brief</h1>
          </div>
          <div className="projectActions">
            <button
              className="secondaryButton"
              type="button"
              onClick={() => setForm(rainAtTerminalNine)}
            >
              Fill Terminal 9
            </button>
            <button
              className="primaryButton"
              disabled={isSubmitting}
              type="button"
              onClick={() => void seedDemoProject()}
            >
              {isSubmitting ? "Creating" : "Seed demo project"}
            </button>
          </div>
        </header>

        {authState === "loading" ? (
          <section className="emptyPanel">
            <h2>Checking session</h2>
            <p>Preparing your private project workspace.</p>
          </section>
        ) : null}

        {authState === "signed-out" ? (
          <section className="emptyPanel">
            <h2>Sign in to create projects</h2>
            <p>
              Slate keeps generated packs, manifests, local assets, and B2 keys
              tied to your account until you publish an approved pack.
            </p>
            <div className="projectActions">
              <Link className="primaryButton linkButton" href="/signup">
                Create account
              </Link>
              <Link className="secondaryButton linkButton" href="/signin">
                Sign in
              </Link>
            </div>
          </section>
        ) : null}

        {authState === "signed-in" ? (
        <div className="briefLayout">
          <aside className="briefAside">
            <img src="/images/dashboard.jpg" alt="" />
            <div className="briefAsideContent">
              <p className="panelLabel">Demo scene</p>
              <h2>Rain at Terminal 9</h2>
              <p>
                A grounded thriller setup built for storyboard, mood board,
                animatic, provenance, and approval review.
              </p>
              <dl>
                <div>
                  <dt>Mode</dt>
                  <dd>Mock</dd>
                </div>
                <div>
                  <dt>Pack</dt>
                  <dd>20 files</dd>
                </div>
                <div>
                  <dt>Storage</dt>
                  <dd>Local or B2</dd>
                </div>
              </dl>
            </div>
          </aside>

          <div className="briefFormPanel">
            <section className="demoBrief">
              <div>
                <p className="panelLabel">One-click demo</p>
                <h2>Rain at Terminal 9</h2>
                <p>
                  Fill the form or seed the complete demo project directly.
                </p>
              </div>
              <button
                className="secondaryButton"
                disabled={isSubmitting}
                type="button"
                onClick={() => void seedDemoProject()}
              >
                Seed and open
              </button>
            </section>

            <form className="projectForm" onSubmit={submitProject}>
              <section className="formSection wideField">
                <div className="formSectionHeader">
                  <p className="panelLabel">01 Source</p>
                  <h2>Scene foundation</h2>
                </div>
                <label className="field">
                  <span>Project title</span>
                  <input
                    required
                    value={form.title}
                    onChange={(event) => updateField("title", event.target.value)}
                    placeholder="Rain at Terminal 9"
                  />
                </label>

                <label className="field">
                  <span>Scene text</span>
                  <textarea
                    required
                    rows={9}
                    value={form.source_scene}
                    onChange={(event) =>
                      updateField("source_scene", event.target.value)
                    }
                    placeholder="Paste the scene for the first production pass."
                  />
                </label>
              </section>

              <section className="formSection wideField">
                <div className="formSectionHeader">
                  <p className="panelLabel">02 Format</p>
                  <h2>Production metadata</h2>
                </div>
                <div className="fieldGrid">
                  <label className="field">
                    <span>Genre</span>
                    <input
                      value={form.genre}
                      onChange={(event) => updateField("genre", event.target.value)}
                      placeholder="Near-future thriller"
                    />
                  </label>

                  <label className="field">
                    <span>Visual style</span>
                    <input
                      value={form.visual_style}
                      onChange={(event) =>
                        updateField("visual_style", event.target.value)
                      }
                      placeholder="Rain-soaked noir"
                    />
                  </label>

                  <label className="field">
                    <span>Aspect ratio</span>
                    <div
                      className="segmentedControl"
                      role="radiogroup"
                      aria-label="Aspect ratio"
                    >
                      {aspectRatios.map((ratio) => (
                        <button
                          aria-pressed={form.aspect_ratio === ratio}
                          key={ratio}
                          onClick={() => updateField("aspect_ratio", ratio)}
                          type="button"
                        >
                          {ratio}
                        </button>
                      ))}
                    </div>
                  </label>

                  <label className="field">
                    <span>Storyboard frame count</span>
                    <input
                      min={1}
                      max={24}
                      type="number"
                      value={form.storyboard_frame_count}
                      onChange={(event) =>
                        updateField("storyboard_frame_count", Number(event.target.value))
                      }
                    />
                  </label>
                </div>
              </section>

              <section className="formSection wideField">
                <div className="formSectionHeader">
                  <p className="panelLabel">03 Direction</p>
                  <h2>Creative note</h2>
                </div>
                <label className="field">
                  <span>Director note</span>
                  <textarea
                    rows={5}
                    value={form.director_note}
                    onChange={(event) =>
                      updateField("director_note", event.target.value)
                    }
                    placeholder="Add tone, pacing, camera, or review notes."
                  />
                </label>
              </section>

              <div className="formActions wideField">
                <p className="formError" role="status">
                  {error}
                </p>
                <button className="primaryButton" type="submit" disabled={isSubmitting}>
                  {isSubmitting ? "Creating" : "Create project"}
                </button>
              </div>
            </form>
          </div>
        </div>
        ) : null}
      </section>
    </main>
  );
}
