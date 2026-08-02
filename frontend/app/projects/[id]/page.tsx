"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import type { FormEvent } from "react";
import { useEffect, useMemo, useRef, useState } from "react";

import {
  approveVersion,
  archiveProject,
  createReviewInvite,
  createVersion,
  deleteProject,
  formatStorageMode,
  generateVersion,
  getProject,
  publishProject,
  versionEventsUrl
} from "@/lib/api";
import type {
  PipelineEventResponse,
  ProjectResponse,
  VersionResponse
} from "@/lib/api";

const pipelineSteps = [
  "Save source scene",
  "Generate scene breakdown",
  "Generate visual style bible",
  "Generate mood board",
  "Generate character reference",
  "Generate storyboard frames",
  "Generate shot list",
  "Generate captions",
  "Generate temp audio",
  "Assemble animatic placeholder",
  "Create production pack ZIP",
  "Create provenance manifest",
  "Verify hashes",
  "Mark version ready for review"
] as const;

type StepState = "queued" | "running" | "completed" | "failed";

type ProjectState =
  | { kind: "loading" }
  | { kind: "ready"; project: ProjectResponse }
  | { kind: "error"; message: string };

type StreamState = "idle" | "live" | "disconnected" | "complete";

function createQueuedProgress(): Record<string, StepState> {
  return Object.fromEntries(
    pipelineSteps.map((step) => [step, "queued"])
  ) as Record<string, StepState>;
}

function sleep(milliseconds: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, milliseconds);
  });
}

export default function ProjectPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const projectId = params.id;
  const eventSourceRef = useRef<EventSource | null>(null);
  const [projectState, setProjectState] = useState<ProjectState>({
    kind: "loading"
  });
  const [revisionNote, setRevisionNote] = useState("");
  const [activeVersionId, setActiveVersionId] = useState("");
  const [progressByStep, setProgressByStep] = useState(createQueuedProgress);
  const [streamState, setStreamState] = useState<StreamState>("idle");
  const [isGenerating, setIsGenerating] = useState(false);
  const [isApproving, setIsApproving] = useState(false);
  const [isPublishing, setIsPublishing] = useState(false);
  const [reviewLink, setReviewLink] = useState("");
  const [actionError, setActionError] = useState("");

  async function refreshProject(): Promise<ProjectResponse> {
    const project = await getProject(projectId);
    setProjectState({ kind: "ready", project });
    return project;
  }

  useEffect(() => {
    let isMounted = true;

    async function loadProject() {
      try {
        const project = await getProject(projectId);

        if (isMounted) {
          setProjectState({ kind: "ready", project });
        }
      } catch (error) {
        const message =
          error instanceof Error ? error.message : "Project lookup failed";

        if (isMounted) {
          setProjectState({ kind: "error", message });
        }
      }
    }

    loadProject();

    return () => {
      isMounted = false;
      eventSourceRef.current?.close();
    };
  }, [projectId]);

  const project = projectState.kind === "ready" ? projectState.project : null;
  const versions = useMemo(() => {
    return [...(project?.versions ?? [])].sort(
      (first, second) => second.version_number - first.version_number
    );
  }, [project]);
  const latestVersion = versions[0];
  const visibleVersionId = activeVersionId || latestVersion?.id || "";

  useEffect(() => {
    if (activeVersionId || !project) {
      return;
    }

    const latestEvents = project.pipeline_events.filter(
      (event) => event.version_id === visibleVersionId
    );

    if (latestEvents.length > 0) {
      applyEvents(latestEvents);
    }
  }, [activeVersionId, project, visibleVersionId]);

  function applyEvent(event: PipelineEventResponse) {
    if (!pipelineSteps.includes(event.step as (typeof pipelineSteps)[number])) {
      return;
    }

    const nextStatus = normalizeStepStatus(event.status);
    setProgressByStep((current) => ({
      ...current,
      [event.step]: nextStatus
    }));
  }

  function applyEvents(events: PipelineEventResponse[]) {
    const nextProgress = createQueuedProgress();

    for (const event of events) {
      if (!pipelineSteps.includes(event.step as (typeof pipelineSteps)[number])) {
        continue;
      }

      nextProgress[event.step] = normalizeStepStatus(event.status);
    }

    setProgressByStep(nextProgress);
  }

  function subscribeToEvents(versionId: string) {
    eventSourceRef.current?.close();

    if (typeof EventSource === "undefined") {
      setStreamState("disconnected");
      void pollProjectUntilTerminal(versionId);
      return;
    }

    const eventSource = new EventSource(versionEventsUrl(projectId, versionId), {
      withCredentials: true
    });
    eventSourceRef.current = eventSource;
    setStreamState("live");

    eventSource.addEventListener("pipeline_event", (message) => {
      const event = JSON.parse(message.data) as PipelineEventResponse;
      applyEvent(event);
    });

    eventSource.addEventListener("version_status", (message) => {
      const payload = JSON.parse(message.data) as { status: string };

      if (payload.status === "ready_for_review" || payload.status === "failed") {
        setStreamState("complete");
        eventSource.close();
        void refreshProject();
      }
    });

    eventSource.onerror = () => {
      eventSource.close();
      setStreamState("disconnected");
      void pollProjectUntilTerminal(versionId);
    };
  }

  async function pollProjectUntilTerminal(versionId: string) {
    for (let attempt = 0; attempt < 20; attempt += 1) {
      const currentProject = await refreshProject();
      const currentVersion = currentProject.versions.find(
        (version) => version.id === versionId
      );
      const events = currentProject.pipeline_events.filter(
        (event) => event.version_id === versionId
      );
      applyEvents(events);

      if (
        currentVersion?.status === "ready_for_review" ||
        currentVersion?.status === "failed"
      ) {
        setStreamState("complete");
        return;
      }

      await sleep(1500);
    }
  }

  async function handleGenerateVersion(noteOverride?: string) {
    setActionError("");
    setIsGenerating(true);
    setProgressByStep(createQueuedProgress());

    try {
      const directorNote = noteOverride?.trim() || latestVersion?.director_note || "";
      const version = await createVersion(projectId, directorNote);
      setActiveVersionId(version.id);
      setRevisionNote("");
      await refreshProject();
      subscribeToEvents(version.id);
      await generateVersion(projectId, version.id);
      await refreshProject();
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Version generation failed";
      setActionError(message);
      setStreamState("disconnected");
    } finally {
      setIsGenerating(false);
    }
  }

  async function handleRetryVersion() {
    if (!visibleVersionId) {
      return;
    }

    setActionError("");
    setIsGenerating(true);
    setProgressByStep(createQueuedProgress());

    try {
      setActiveVersionId(visibleVersionId);
      subscribeToEvents(visibleVersionId);
      await generateVersion(projectId, visibleVersionId);
      await refreshProject();
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Version retry failed";
      setActionError(message);
      setStreamState("disconnected");
    } finally {
      setIsGenerating(false);
    }
  }

  async function handleApproveVersion() {
    const targetVersionId = visibleVersionId;

    if (!targetVersionId) {
      return;
    }

    setActionError("");
    setIsApproving(true);

    try {
      await approveVersion(projectId, targetVersionId);
      await refreshProject();
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Version approval failed";
      setActionError(message);
    } finally {
      setIsApproving(false);
    }
  }

  async function handlePublishProject() {
    setActionError("");
    setIsPublishing(true);

    try {
      await publishProject(projectId);
      await refreshProject();
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Project publish failed";
      setActionError(message);
    } finally {
      setIsPublishing(false);
    }
  }

  async function handleCreateReviewLink() {
    if (!visibleVersionId) {
      return;
    }

    setActionError("");

    try {
      const invite = await createReviewInvite(projectId, visibleVersionId);
      setReviewLink(`${window.location.origin}${invite.review_url}`);
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Review link creation failed";
      setActionError(message);
    }
  }

  async function handleArchiveProject() {
    setActionError("");

    try {
      await archiveProject(projectId);
      await refreshProject();
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Project archive failed";
      setActionError(message);
    }
  }

  async function handleDeleteProject() {
    setActionError("");

    try {
      await deleteProject(projectId);
      router.push("/projects");
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Project delete failed";
      setActionError(message);
    }
  }

  function handleRevisionSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void handleGenerateVersion(revisionNote);
  }

  if (projectState.kind === "loading") {
    return (
      <main className="sheetShell">
        <section className="projectStage detailStage">
          <p className="message">Loading project</p>
        </section>
      </main>
    );
  }

  if (projectState.kind === "error") {
    return (
      <main className="sheetShell">
        <section className="projectStage detailStage">
          <p className="formError">{projectState.message}</p>
        </section>
      </main>
    );
  }

  const currentProject = projectState.project;
  const selectedVersion = versions.find(
    (version) => version.id === visibleVersionId
  );
  const hasFailedVersion = selectedVersion?.status === "failed";

  return (
    <main className="sheetShell">
      <section className="projectStage detailStage projectCockpitStage">
        <header className="projectHeader">
          <div>
            <p className="eyebrow">Project</p>
            <h1>{currentProject.title}</h1>
          </div>
          <div className="projectActions">
            <span className="projectBadge">
              Storage mode: {formatStorageMode(currentProject.storage_mode)}
            </span>
            <Link className="secondaryButton linkButton" href={`/projects/${projectId}/compare`}>
              Compare
            </Link>
            {currentProject.published_at ? (
              <Link
                className="secondaryButton linkButton"
                href={`/public/packs/${currentProject.slug}`}
              >
                Public pack
              </Link>
            ) : null}
            <button
              className="secondaryButton"
              disabled={!visibleVersionId}
              onClick={handleCreateReviewLink}
              type="button"
            >
              Review link
            </button>
            <button
              className="secondaryButton"
              onClick={handleArchiveProject}
              type="button"
            >
              Archive
            </button>
            <button
              className="secondaryButton"
              onClick={handleDeleteProject}
              type="button"
            >
              Delete
            </button>
            <button
              className="secondaryButton"
              disabled={isApproving || !visibleVersionId}
              onClick={handleApproveVersion}
              type="button"
            >
              {isApproving ? "Approving" : "Approve Version"}
            </button>
            <button
              className="secondaryButton"
              disabled={isPublishing || !currentProject.approved_version_id}
              onClick={handlePublishProject}
              type="button"
            >
              {isPublishing ? "Publishing" : "Publish Pack"}
            </button>
            <button
              className="primaryButton"
              type="button"
              disabled={isGenerating}
              onClick={() => void handleGenerateVersion()}
            >
              {isGenerating ? "Generating" : "Generate version"}
            </button>
          </div>
        </header>

        <section className="projectCockpitHero">
          <div>
            <p className="panelLabel">Active scene</p>
            <h2>{currentProject.title}</h2>
            <p>{currentProject.source_scene || "No scene text saved."}</p>
          </div>
          <dl>
            <div>
              <dt>Latest version</dt>
              <dd>
                {latestVersion
                  ? `Version ${latestVersion.version_number}`
                  : "None"}
              </dd>
            </div>
            <div>
              <dt>Status</dt>
              <dd>
                <StatusChip status={latestVersion?.status ?? "empty"} />
              </dd>
            </div>
            <div>
              <dt>Published</dt>
              <dd>{currentProject.published_at ? "Yes" : "No"}</dd>
            </div>
          </dl>
        </section>

        <dl className="detailGrid">
          <div>
            <dt>Genre</dt>
            <dd>{currentProject.genre || "Unspecified"}</dd>
          </div>
          <div>
            <dt>Visual style</dt>
            <dd>{currentProject.visual_style || "Unspecified"}</dd>
          </div>
          <div>
            <dt>Aspect ratio</dt>
            <dd>{currentProject.aspect_ratio}</dd>
          </div>
          <div>
            <dt>Storyboard frames</dt>
            <dd>{currentProject.storyboard_frame_count}</dd>
          </div>
          <div>
            <dt>Latest status</dt>
            <dd>
              <StatusChip status={latestVersion?.status ?? "empty"} />
            </dd>
          </div>
        </dl>

        <div className="cockpitGrid">
          <section className="progressBlock provenancePanel">
            <div className="sectionHeader">
              <h2>Pipeline progress</h2>
              <p>{streamStatusText(streamState)}</p>
            </div>
            {hasFailedVersion ? (
              <div className="failedState">
                <p>
                  Generation failed. Review the last failed step, update the
                  director note, or retry this version.
                </p>
                <button
                  className="secondaryButton"
                  disabled={isGenerating}
                  onClick={handleRetryVersion}
                  type="button"
                >
                  Retry generation
                </button>
              </div>
            ) : null}
            <div className="progressList">
              {pipelineSteps.map((step) => (
                <div className="progressRow" data-state={progressByStep[step]} key={step}>
                  <span className="progressDot" />
                  <span>{step}</span>
                  <strong>{progressByStep[step]}</strong>
                </div>
              ))}
            </div>
          </section>

          <section className="revisionBlock">
            <div className="sectionHeader">
              <h2>Revision note</h2>
              <p>Creates and generates the next version</p>
            </div>
            <form className="revisionForm" onSubmit={handleRevisionSubmit}>
              <textarea
                value={revisionNote}
                onChange={(event) => setRevisionNote(event.target.value)}
                placeholder="Make Version 2 colder, more noir, less colorful, and increase tension before Mara runs."
                rows={4}
              />
              <button className="primaryButton" disabled={isGenerating} type="submit">
                {isGenerating ? "Generating" : "Create revision"}
              </button>
            </form>
          </section>
        </div>

        <section className="versionsBlock">
          <div className="sectionHeader">
            <h2>Versions</h2>
            <p>{reviewLink || actionError}</p>
          </div>
          <div className="versionsList">
            {versions.length > 0 ? (
              versions.map((version) => (
                <VersionRow
                  isActive={version.id === visibleVersionId}
                  key={version.id}
                  projectId={projectId}
                  version={version}
                />
              ))
            ) : (
              <p className="emptyState">
                No versions yet. Generate a version to create the first
                production pack.
              </p>
            )}
          </div>
        </section>
      </section>
    </main>
  );
}

function normalizeStepStatus(status: string): StepState {
  if (status === "running" || status === "completed" || status === "failed") {
    return status;
  }

  return "queued";
}

function streamStatusText(streamState: StreamState): string {
  if (streamState === "live") {
    return "Live stream connected";
  }

  if (streamState === "disconnected") {
    return "Stream disconnected. Polling project state.";
  }

  if (streamState === "complete") {
    return "Progress complete";
  }

  return "Waiting";
}

function VersionRow({
  isActive,
  projectId,
  version
}: {
  isActive: boolean;
  projectId: string;
  version: VersionResponse;
}) {
  return (
    <article className="versionRow" data-active={isActive}>
      <div>
        <p className="versionTitle">Version {version.version_number}</p>
        <p className="versionNote">
          {version.director_note || "No director note saved."}
        </p>
      </div>
      <dl>
        <div>
          <dt>Status</dt>
          <dd>
            <StatusChip status={version.status} />
          </dd>
        </div>
        <div>
          <dt>Storage</dt>
          <dd>{formatStorageMode(version.storage_mode)}</dd>
        </div>
        <div>
          <dt>Pack</dt>
          <dd>
            <Link href={`/projects/${projectId}/versions/${version.id}`}>
              Open
            </Link>
          </dd>
        </div>
      </dl>
    </article>
  );
}

function StatusChip({ status }: { status: string }) {
  return (
    <span className="statusChip" data-status={status}>
      {formatStatus(status)}
    </span>
  );
}

function formatStatus(status: string): string {
  if (status === "ready_for_review") {
    return "ready";
  }

  if (status === "empty") {
    return "no versions";
  }

  return status.replaceAll("_", " ");
}
