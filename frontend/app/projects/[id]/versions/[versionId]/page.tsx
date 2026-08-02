"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import {
  formatStorageMode,
  getVersion,
  localAssetUrl,
  verifyManifest
} from "@/lib/api";
import type {
  AssetResponse,
  ManifestVerificationResponse,
  VersionDetailResponse
} from "@/lib/api";

const tabs = [
  "Overview",
  "Breakdown",
  "Mood Board",
  "Storyboard",
  "Shot List",
  "Animatic",
  "Audio",
  "Provenance",
  "B2 Archive"
] as const;

type TabName = (typeof tabs)[number];

type VersionState =
  | { kind: "loading" }
  | { kind: "ready"; version: VersionDetailResponse }
  | { kind: "error"; message: string };

const assetGroups: Record<TabName, (asset: AssetResponse) => boolean> = {
  Overview: () => true,
  Breakdown: (asset) =>
    ["scene", "brief", "scene-breakdown", "style-bible"].includes(asset.kind),
  "Mood Board": (asset) => asset.kind === "mood-board",
  Storyboard: (asset) => asset.kind === "storyboard-frame",
  "Shot List": (asset) => asset.kind === "shot-list",
  Animatic: (asset) =>
    asset.kind === "animatic" || asset.kind === "production-pack",
  Audio: (asset) => asset.kind === "temp-audio" || asset.kind === "captions",
  Provenance: (asset) =>
    asset.kind === "provenance-manifest" || asset.kind === "pipeline-events",
  "B2 Archive": () => true
};

export default function VersionProductionPackPage() {
  const params = useParams<{ id: string; versionId: string }>();
  const projectId = params.id;
  const versionId = params.versionId;
  const [activeTab, setActiveTab] = useState<TabName>("Overview");
  const [versionState, setVersionState] = useState<VersionState>({
    kind: "loading"
  });
  const [isVerifying, setIsVerifying] = useState(false);
  const [verification, setVerification] =
    useState<ManifestVerificationResponse | null>(null);
  const [verifyError, setVerifyError] = useState("");

  useEffect(() => {
    let isMounted = true;

    async function loadVersion() {
      try {
        const version = await getVersion(projectId, versionId);

        if (isMounted) {
          setVersionState({ kind: "ready", version });
        }
      } catch (error) {
        const message =
          error instanceof Error ? error.message : "Version lookup failed";

        if (isMounted) {
          setVersionState({ kind: "error", message });
        }
      }
    }

    loadVersion();

    return () => {
      isMounted = false;
    };
  }, [projectId, versionId]);

  const version = versionState.kind === "ready" ? versionState.version : null;
  const visibleAssets = useMemo(() => {
    return (version?.assets ?? [])
      .filter(assetGroups[activeTab])
      .sort((first, second) => first.filename.localeCompare(second.filename));
  }, [activeTab, version]);
  const imageAssets = visibleAssets.filter((asset) =>
    asset.content_type.startsWith("image/")
  );
  const manifestAsset = version?.assets.find(
    (asset) => asset.filename === "provenance-manifest.json"
  );
  const zipAsset = version?.assets.find(
    (asset) => asset.filename === "production-pack.zip"
  );

  async function handleVerifyManifest() {
    setIsVerifying(true);
    setVerifyError("");

    try {
      const result = await verifyManifest(projectId, versionId);
      setVerification(result);
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Manifest verification failed";
      setVerifyError(message);
    } finally {
      setIsVerifying(false);
    }
  }

  if (versionState.kind === "loading") {
    return (
      <main className="sheetShell">
        <section className="projectStage detailStage">
          <p className="message">Loading version</p>
        </section>
      </main>
    );
  }

  if (versionState.kind === "error") {
    return (
      <main className="sheetShell">
        <section className="projectStage detailStage">
          <p className="formError">{versionState.message}</p>
        </section>
      </main>
    );
  }

  const currentVersion = versionState.version;

  return (
    <main className="sheetShell">
      <section className="projectStage packStage">
        <header className="projectHeader">
          <div>
            <p className="eyebrow">Production pack</p>
            <h1>Version {currentVersion.version_number}</h1>
          </div>
          <div className="projectActions">
            <Link className="secondaryButton linkButton" href={`/projects/${projectId}`}>
              Project
            </Link>
            <span className="projectBadge">
              Storage mode: {formatStorageMode(currentVersion.storage_mode)}
            </span>
          </div>
        </header>

        <dl className="packStats">
          <div>
            <dt>Status</dt>
            <dd>
              <StatusChip status={currentVersion.status} />
            </dd>
          </div>
          <div>
            <dt>Assets</dt>
            <dd>{currentVersion.assets.length}</dd>
          </div>
          <div>
            <dt>Manifest</dt>
            <dd>{manifestAsset ? "Present" : "Missing"}</dd>
          </div>
          <div>
            <dt>ZIP</dt>
            <dd>{zipAsset ? "Present" : "Missing"}</dd>
          </div>
        </dl>

        <nav className="packTabs" aria-label="Version pack sections">
          {tabs.map((tab) => (
            <button
              aria-pressed={activeTab === tab}
              key={tab}
              onClick={() => setActiveTab(tab)}
              type="button"
            >
              {tab}
            </button>
          ))}
        </nav>

        <section className="packPanel">
          <div className="sectionHeader">
            <h2>{activeTab}</h2>
            {activeTab === "Provenance" ? (
              <button
                className="secondaryButton"
                disabled={isVerifying}
                onClick={handleVerifyManifest}
                type="button"
              >
                {isVerifying ? "Verifying" : "Verify Manifest"}
              </button>
            ) : (
              <p>{visibleAssets.length} assets</p>
            )}
          </div>

          {activeTab === "B2 Archive" ? (
            <ArchivePanel assets={visibleAssets} />
          ) : (
            <>
              {activeTab === "Provenance" ? (
                <VerificationPanel error={verifyError} verification={verification} />
              ) : null}
              {imageAssets.length > 0 ? <PreviewGrid assets={imageAssets} /> : null}
              <AssetTable assets={visibleAssets} />
              <DownloadLinks manifestAsset={manifestAsset} zipAsset={zipAsset} />
            </>
          )}
        </section>
      </section>
    </main>
  );
}

function VerificationPanel({
  error,
  verification
}: {
  error: string;
  verification: ManifestVerificationResponse | null;
}) {
  if (error) {
    return <p className="formError">{error}</p>;
  }

  if (!verification) {
    return <p className="emptyState">Run verification to compare manifest hashes.</p>;
  }

  return (
    <div className="verifyPanel" data-passed={verification.passed}>
      <div className="verifySummary">
        <strong>{verification.passed ? "Manifest passed" : "Manifest failed"}</strong>
        <span>{verification.assets.length} checked</span>
      </div>
      <div className="assetTableWrap">
        <table className="assetTable">
          <thead>
            <tr>
              <th>Asset</th>
              <th>Result</th>
              <th>Expected SHA-256</th>
              <th>Actual SHA-256</th>
            </tr>
          </thead>
          <tbody>
            {verification.assets.map((asset) => (
              <tr key={asset.filename}>
                <td>{asset.filename}</td>
                <td>
                  <StatusChip status={asset.passed ? "pass" : "fail"} />
                </td>
                <td className="monoCell">
                  <code className="hashPill" title={asset.expected_sha256}>
                    {shortHash(asset.expected_sha256)}
                  </code>
                </td>
                <td className="monoCell">
                  <code className="hashPill" title={asset.actual_sha256 || "missing"}>
                    {asset.actual_sha256 ? shortHash(asset.actual_sha256) : "missing"}
                  </code>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function PreviewGrid({ assets }: { assets: AssetResponse[] }) {
  return (
    <div className="previewGrid">
      {assets.map((asset) => (
        <figure key={asset.id}>
          <img alt={asset.filename} src={localAssetUrl(asset.storage_key)} />
          <figcaption>{asset.filename}</figcaption>
        </figure>
      ))}
    </div>
  );
}

function AssetTable({ assets }: { assets: AssetResponse[] }) {
  if (assets.length === 0) {
    return <p className="emptyState">No assets for this section.</p>;
  }

  return (
    <div className="assetTableWrap">
      <table className="assetTable">
        <thead>
          <tr>
            <th>Filename</th>
            <th>Type</th>
            <th>Provider</th>
            <th>Model</th>
            <th>SHA-256</th>
            <th>Storage key</th>
            <th>B2 key</th>
          </tr>
        </thead>
        <tbody>
          {assets.map((asset) => (
            <tr key={asset.id}>
              <td>
                {isLinkedAsset(asset) ? (
                  <a href={localAssetUrl(asset.storage_key)}>{asset.filename}</a>
                ) : (
                  asset.filename
                )}
              </td>
              <td>
                <span className="assetKind">{asset.kind}</span>
              </td>
              <td>{asset.provider}</td>
              <td>{asset.model}</td>
              <td className="monoCell">
                <code className="hashPill" title={asset.sha256}>
                  {shortHash(asset.sha256)}
                </code>
              </td>
              <td className="monoCell">
                <code className="storagePill" title={asset.storage_key}>
                  {asset.storage_key}
                </code>
              </td>
              <td className="monoCell">
                <code className="storagePill" title={asset.b2_key || "local fallback"}>
                  {asset.b2_key || "local fallback"}
                </code>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ArchivePanel({ assets }: { assets: AssetResponse[] }) {
  if (assets.length === 0) {
    return <p className="emptyState">No archive assets found.</p>;
  }

  return (
    <div className="archiveList">
      {assets.map((asset) => (
        <div key={asset.id}>
          <span>{asset.kind}</span>
          <code>{asset.b2_key || asset.storage_key}</code>
        </div>
      ))}
    </div>
  );
}

function DownloadLinks({
  manifestAsset,
  zipAsset
}: {
  manifestAsset?: AssetResponse;
  zipAsset?: AssetResponse;
}) {
  if (!manifestAsset && !zipAsset) {
    return <p className="emptyState">No manifest or ZIP link available.</p>;
  }

  return (
    <div className="packLinks">
      {manifestAsset ? (
        <a href={localAssetUrl(manifestAsset.storage_key)}>Open manifest</a>
      ) : null}
      {zipAsset ? (
        <a href={localAssetUrl(zipAsset.storage_key)}>Download ZIP</a>
      ) : null}
    </div>
  );
}

function isLinkedAsset(asset: AssetResponse): boolean {
  return (
    asset.filename === "provenance-manifest.json" ||
    asset.filename === "production-pack.zip"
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

  return status.replaceAll("_", " ");
}

function shortHash(hash: string): string {
  return hash.length > 16 ? `${hash.slice(0, 12)}...${hash.slice(-6)}` : hash;
}
