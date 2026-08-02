import Link from "next/link";

const productFlow = [
  "Script scene",
  "Project record",
  "Version record",
  "Pipeline events",
  "Generated assets",
  "Local or B2 storage",
  "Provenance manifest",
  "Hash verification",
  "Version comparison",
  "Approved production pack"
];

const runtimeFlow = [
  "Next.js UI",
  "FastAPI backend",
  "SQLite database",
  "Mock or Genblaze pipeline runner",
  "Local storage or Backblaze B2",
  "Manifest and hash verifier"
];

const screens = [
  "/",
  "/projects/new",
  "/projects/[id]",
  "/projects/[id]/versions/[versionId]",
  "/projects/[id]/compare",
  "/public/packs/[slug]",
  "/architecture"
];

const backendResponsibilities = [
  "Create projects and versions",
  "Run the generation pipeline",
  "Emit Server-Sent Events for live progress",
  "Generate or upload assets",
  "Store asset metadata in SQLite",
  "Write provenance manifests",
  "Verify SHA-256 hashes",
  "Approve and publish production packs"
];

const mockAssets = [
  "scene.txt",
  "brief.json",
  "scene-breakdown.json",
  "style-bible.json",
  "shot-list.json",
  "mood-01.png",
  "mood-02.png",
  "mood-03.png",
  "character-mara.png",
  "frame-01.png",
  "frame-02.png",
  "frame-03.png",
  "frame-04.png",
  "frame-05.png",
  "captions.srt",
  "temp-audio.mp3",
  "animatic.mp4",
  "production-pack.zip",
  "provenance-manifest.json",
  "events.ndjson"
];

export default function ArchitecturePage() {
  return (
    <main className="sheetShell">
      <section className="projectStage architectureStage">
        <header className="projectHeader">
          <div>
            <p className="eyebrow">Architecture</p>
            <h1>Slate system map</h1>
          </div>
          <Link className="secondaryButton linkButton" href="/">
            Home
          </Link>
        </header>

        <section className="architectureHero">
          <img src="/images/bento-server.jpg" alt="" />
          <div>
            <p className="panelLabel">System purpose</p>
            <h2>Scene input to verified production pack</h2>
            <p>
              Slate turns a script scene into a versioned production pack with
              storyboards, an animatic, shot lists, temp audio, captions,
              provenance, and optional Backblaze B2 archive storage.
            </p>
          </div>
        </section>

        <div className="architectureBento">
          <ArchitectureCard
            className="hatchArchitectureCard"
            title="Product flow"
            items={productFlow}
          />
          <ArchitectureCard title="Runtime architecture" items={runtimeFlow} />
          <ArchitectureCard title="Frontend screens" items={screens} />
          <ArchitectureCard
            className="bondArchitectureCard"
            title="Backend responsibilities"
            items={backendResponsibilities}
          />
        </div>

        <div className="architectureSplit">
          <section className="architectureBlock">
            <h2>Database</h2>
            <p>
              SQLite stores metadata in `projects`, `versions`, `assets`,
              `pipeline_events`, and `approvals`. Files live in local storage
              during development or Backblaze B2 when credentials exist.
            </p>
          </section>

          <section className="architectureBlock">
            <h2>Storage</h2>
            <p>
              Local mode writes to
              {` .local-storage/slate/projects/{project_id}/versions/{version_id}/.`}
              B2 mode keeps the same local files for verification and stores
              B2 object keys on each asset row.
            </p>
          </section>
        </div>

        <section className="architectureBlock outputMatrix">
          <div>
            <p className="panelLabel">Mock output contract</p>
            <h2>Generated files</h2>
          </div>
          <div className="assetPillGrid">
            {mockAssets.map((asset) => (
              <code key={asset}>{asset}</code>
            ))}
          </div>
        </section>

        <section className="architectureGenblaze">
          <div>
            <p className="panelLabel">Provider handoff</p>
            <h2>Genblaze plan</h2>
            <p>
              `MockPipelineRunner` owns the working contract. Real Genblaze
              calls belong in `GenblazePipelineRunner.run`, while preserving
              event names, asset filenames, manifest fields, and asset table
              writes.
            </p>
          </div>
          <Link className="primaryButton linkButton" href="/projects/new">
            Run mock demo
          </Link>
        </section>
      </section>
    </main>
  );
}

function ArchitectureCard({
  className = "",
  items,
  title
}: {
  className?: string;
  items: string[];
  title: string;
}) {
  return (
    <section className={`architectureBlock ${className}`}>
      <h2>{title}</h2>
      <ol className="architectureList">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ol>
    </section>
  );
}
