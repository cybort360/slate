"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { formatStorageMode, listProjects } from "@/lib/api";
import type { ProjectResponse } from "@/lib/api";

type ProjectsState =
  | { kind: "loading" }
  | { kind: "ready"; projects: ProjectResponse[] }
  | { kind: "error"; message: string };

export default function ProjectsPage() {
  const [projectsState, setProjectsState] = useState<ProjectsState>({
    kind: "loading"
  });

  useEffect(() => {
    let isMounted = true;

    async function loadProjects() {
      try {
        const projects = await listProjects();
        if (isMounted) {
          setProjectsState({ kind: "ready", projects });
        }
      } catch (error) {
        const message =
          error instanceof Error ? error.message : "Project list failed";
        if (isMounted) {
          setProjectsState({ kind: "error", message });
        }
      }
    }

    loadProjects();

    return () => {
      isMounted = false;
    };
  }, []);

  return (
    <main className="sheetShell">
      <section className="projectStage projectsIndexStage">
        <header className="projectHeader">
          <div>
            <p className="eyebrow">Workspace</p>
            <h1>Projects</h1>
          </div>
          <Link className="primaryButton linkButton" href="/projects/new">
            New project
          </Link>
        </header>

        {projectsState.kind === "loading" ? (
          <p className="message">Loading projects</p>
        ) : null}

        {projectsState.kind === "error" ? (
          <section className="emptyPanel">
            <h2>Sign in required</h2>
            <p>{projectsState.message}</p>
            <Link className="primaryButton linkButton" href="/signin">
              Sign in
            </Link>
          </section>
        ) : null}

        {projectsState.kind === "ready" && projectsState.projects.length === 0 ? (
          <section className="emptyPanel">
            <h2>No projects yet</h2>
            <p>
              Create Rain at Terminal 9 or start a new scene brief from scratch.
            </p>
            <Link className="primaryButton linkButton" href="/projects/new">
              Create project
            </Link>
          </section>
        ) : null}

        {projectsState.kind === "ready" && projectsState.projects.length > 0 ? (
          <div className="projectIndexGrid">
            {projectsState.projects.map((project) => (
              <Link
                className="projectIndexCard"
                href={`/projects/${project.id}`}
                key={project.id}
              >
                <p className="panelLabel">{project.genre || "Project"}</p>
                <h2>{project.title}</h2>
                <p>{project.source_scene || "No scene text saved."}</p>
                <dl>
                  <div>
                    <dt>Versions</dt>
                    <dd>{project.versions.length}</dd>
                  </div>
                  <div>
                    <dt>Storage</dt>
                    <dd>{formatStorageMode(project.storage_mode)}</dd>
                  </div>
                  <div>
                    <dt>Published</dt>
                    <dd>{project.published_at ? "Yes" : "No"}</dd>
                  </div>
                </dl>
              </Link>
            ))}
          </div>
        ) : null}
      </section>
    </main>
  );
}
