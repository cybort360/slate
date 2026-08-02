"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import type { ReactNode } from "react";
import { useEffect, useMemo, useState } from "react";

import { getProject, getVersion, localAssetUrl } from "@/lib/api";
import type {
  AssetResponse,
  ProjectResponse,
  VersionDetailResponse,
  VersionResponse
} from "@/lib/api";

type CompareState =
  | { kind: "loading" }
  | { kind: "ready"; project: ProjectResponse }
  | { kind: "error"; message: string };

const moodKinds = new Set(["mood-board"]);
const storyboardKinds = new Set(["storyboard-frame"]);

export default function ComparePage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;
  const [compareState, setCompareState] = useState<CompareState>({
    kind: "loading"
  });
  const [leftId, setLeftId] = useState("");
  const [rightId, setRightId] = useState("");
  const [leftVersion, setLeftVersion] = useState<VersionDetailResponse | null>(
    null
  );
  const [rightVersion, setRightVersion] =
    useState<VersionDetailResponse | null>(null);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    let isMounted = true;

    async function loadProject() {
      try {
        const project = await getProject(projectId);
        const orderedVersions = orderVersions(project.versions);
        const first = orderedVersions[0]?.id ?? "";
        const second = orderedVersions[1]?.id ?? first;

        if (isMounted) {
          setCompareState({ kind: "ready", project });
          setLeftId(first);
          setRightId(second);
        }
      } catch (error) {
        const message =
          error instanceof Error ? error.message : "Project comparison failed";

        if (isMounted) {
          setCompareState({ kind: "error", message });
        }
      }
    }

    loadProject();

    return () => {
      isMounted = false;
    };
  }, [projectId]);

  useEffect(() => {
    let isMounted = true;

    async function loadVersions() {
      if (!leftId || !rightId) {
        return;
      }

      setLoadError("");

      try {
        const [left, right] = await Promise.all([
          getVersion(projectId, leftId),
          getVersion(projectId, rightId)
        ]);

        if (isMounted) {
          setLeftVersion(left);
          setRightVersion(right);
        }
      } catch (error) {
        const message =
          error instanceof Error ? error.message : "Version comparison failed";

        if (isMounted) {
          setLoadError(message);
        }
      }
    }

    loadVersions();

    return () => {
      isMounted = false;
    };
  }, [leftId, projectId, rightId]);

  const versions =
    compareState.kind === "ready" ? orderVersions(compareState.project.versions) : [];
  const leftMood = useMemo(
    () => filterAssets(leftVersion, moodKinds),
    [leftVersion]
  );
  const rightMood = useMemo(
    () => filterAssets(rightVersion, moodKinds),
    [rightVersion]
  );
  const leftStoryboard = useMemo(
    () => filterAssets(leftVersion, storyboardKinds),
    [leftVersion]
  );
  const rightStoryboard = useMemo(
    () => filterAssets(rightVersion, storyboardKinds),
    [rightVersion]
  );

  if (compareState.kind === "loading") {
    return (
      <main className="sheetShell">
        <section className="projectStage detailStage">
          <p className="message">Loading comparison</p>
        </section>
      </main>
    );
  }

  if (compareState.kind === "error") {
    return (
      <main className="sheetShell">
        <section className="projectStage detailStage">
          <p className="formError">{compareState.message}</p>
        </section>
      </main>
    );
  }

  return (
    <main className="sheetShell">
      <section className="projectStage compareStage">
        <header className="projectHeader">
          <div>
            <p className="eyebrow">Comparison</p>
            <h1>{compareState.project.title}</h1>
          </div>
          <div className="projectActions">
            <Link className="secondaryButton linkButton" href={`/projects/${projectId}`}>
              Project
            </Link>
          </div>
        </header>

        <section className="compareControls">
          <VersionSelect
            label="Left"
            onChange={setLeftId}
            value={leftId}
            versions={versions}
          />
          <VersionSelect
            label="Right"
            onChange={setRightId}
            value={rightId}
            versions={versions}
          />
        </section>

        {loadError ? <p className="formError">{loadError}</p> : null}

        <CompareSection title="Mood board comparison">
          <ImageCompare leftAssets={leftMood} rightAssets={rightMood} />
        </CompareSection>

        <CompareSection title="Storyboard comparison">
          <ImageCompare leftAssets={leftStoryboard} rightAssets={rightStoryboard} />
        </CompareSection>

        <CompareSection title="Shot list comparison">
          <AssetCompareRows
            leftAssets={filterAssetsByKind(leftVersion, "shot-list")}
            rightAssets={filterAssetsByKind(rightVersion, "shot-list")}
          />
        </CompareSection>

        <CompareSection title="Animatic links">
          <AssetCompareRows
            leftAssets={filterAssetsByKind(leftVersion, "animatic")}
            rightAssets={filterAssetsByKind(rightVersion, "animatic")}
          />
        </CompareSection>

        <CompareSection title="Manifest diff summary">
          <ManifestDiff leftVersion={leftVersion} rightVersion={rightVersion} />
        </CompareSection>

        <CompareSection title="Storage folder difference">
          <StorageDiff leftVersion={leftVersion} rightVersion={rightVersion} />
        </CompareSection>
      </section>
    </main>
  );
}

function VersionSelect({
  label,
  onChange,
  value,
  versions
}: {
  label: string;
  onChange: (value: string) => void;
  value: string;
  versions: VersionResponse[];
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        {versions.map((version) => (
          <option key={version.id} value={version.id}>
            Version {version.version_number} - {version.status}
          </option>
        ))}
      </select>
    </label>
  );
}

function CompareSection({
  children,
  title
}: {
  children: ReactNode;
  title: string;
}) {
  return (
    <section className="compareSection">
      <h2>{title}</h2>
      {children}
    </section>
  );
}

function ImageCompare({
  leftAssets,
  rightAssets
}: {
  leftAssets: AssetResponse[];
  rightAssets: AssetResponse[];
}) {
  const maxLength = Math.max(leftAssets.length, rightAssets.length);

  if (maxLength === 0) {
    return <p className="emptyState">Generate both versions to compare assets.</p>;
  }

  return (
    <div className="imageCompareGrid">
      {Array.from({ length: maxLength }).map((_, index) => (
        <div className="comparePair" key={index}>
          <AssetPreview asset={leftAssets[index]} label="Left" />
          <AssetPreview asset={rightAssets[index]} label="Right" />
        </div>
      ))}
    </div>
  );
}

function AssetPreview({
  asset,
  label
}: {
  asset?: AssetResponse;
  label: string;
}) {
  return (
    <figure>
      <figcaption>{label}</figcaption>
      {asset ? (
        <>
          <img alt={asset.filename} src={localAssetUrl(asset.storage_key)} />
          <code>{asset.filename}</code>
        </>
      ) : (
        <div className="missingAsset">Missing</div>
      )}
    </figure>
  );
}

function AssetCompareRows({
  leftAssets,
  rightAssets
}: {
  leftAssets: AssetResponse[];
  rightAssets: AssetResponse[];
}) {
  const maxLength = Math.max(leftAssets.length, rightAssets.length);

  if (maxLength === 0) {
    return <p className="emptyState">No matching assets found.</p>;
  }

  return (
    <div className="compareRows">
      {Array.from({ length: maxLength }).map((_, index) => (
        <div className="compareRow" key={index}>
          <AssetLink asset={leftAssets[index]} />
          <AssetLink asset={rightAssets[index]} />
        </div>
      ))}
    </div>
  );
}

function AssetLink({ asset }: { asset?: AssetResponse }) {
  if (!asset) {
    return <span className="missingAsset">Missing</span>;
  }

  return (
    <a href={localAssetUrl(asset.storage_key)}>
      {asset.filename}
      <code>{asset.sha256.slice(0, 12)}</code>
    </a>
  );
}

function ManifestDiff({
  leftVersion,
  rightVersion
}: {
  leftVersion: VersionDetailResponse | null;
  rightVersion: VersionDetailResponse | null;
}) {
  const leftManifest = findAsset(leftVersion, "provenance-manifest.json");
  const rightManifest = findAsset(rightVersion, "provenance-manifest.json");
  const changedHashes = compareHashes(leftVersion, rightVersion);

  return (
    <dl className="compareSummary">
      <div>
        <dt>Left manifest</dt>
        <dd>{leftManifest ? leftManifest.sha256.slice(0, 16) : "Missing"}</dd>
      </div>
      <div>
        <dt>Right manifest</dt>
        <dd>{rightManifest ? rightManifest.sha256.slice(0, 16) : "Missing"}</dd>
      </div>
      <div>
        <dt>Changed asset hashes</dt>
        <dd>{changedHashes}</dd>
      </div>
    </dl>
  );
}

function StorageDiff({
  leftVersion,
  rightVersion
}: {
  leftVersion: VersionDetailResponse | null;
  rightVersion: VersionDetailResponse | null;
}) {
  const leftFolder = storageFolder(leftVersion);
  const rightFolder = storageFolder(rightVersion);

  return (
    <div className="storageDiff">
      <code>{leftFolder || "Missing left folder"}</code>
      <code>{rightFolder || "Missing right folder"}</code>
    </div>
  );
}

function orderVersions(versions: VersionResponse[]): VersionResponse[] {
  return [...versions].sort(
    (first, second) => first.version_number - second.version_number
  );
}

function filterAssets(
  version: VersionDetailResponse | null,
  kinds: Set<string>
): AssetResponse[] {
  return (version?.assets ?? [])
    .filter((asset) => kinds.has(asset.kind))
    .sort((first, second) => first.filename.localeCompare(second.filename));
}

function filterAssetsByKind(
  version: VersionDetailResponse | null,
  kind: string
): AssetResponse[] {
  return (version?.assets ?? [])
    .filter((asset) => asset.kind === kind)
    .sort((first, second) => first.filename.localeCompare(second.filename));
}

function findAsset(
  version: VersionDetailResponse | null,
  filename: string
): AssetResponse | undefined {
  return version?.assets.find((asset) => asset.filename === filename);
}

function compareHashes(
  leftVersion: VersionDetailResponse | null,
  rightVersion: VersionDetailResponse | null
): number {
  const rightByName = new Map(
    (rightVersion?.assets ?? []).map((asset) => [asset.filename, asset.sha256])
  );

  return (leftVersion?.assets ?? []).filter(
    (asset) => rightByName.get(asset.filename) !== asset.sha256
  ).length;
}

function storageFolder(version: VersionDetailResponse | null): string {
  const storageKey = version?.assets[0]?.storage_key;

  if (!storageKey) {
    return "";
  }

  const marker = "/versions/";
  const markerIndex = storageKey.indexOf(marker);

  if (markerIndex === -1) {
    return storageKey;
  }

  const afterMarker = storageKey.indexOf("/", markerIndex + marker.length);
  return afterMarker === -1 ? storageKey : storageKey.slice(0, afterMarker);
}
