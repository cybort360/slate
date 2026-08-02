"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { getPublicPack, localAssetUrl } from "@/lib/api";
import type { AssetResponse, PublicPackResponse } from "@/lib/api";

type PublicPackState =
  | { kind: "loading" }
  | { kind: "ready"; pack: PublicPackResponse }
  | { kind: "error"; message: string };

export default function PublicPackPage() {
  const params = useParams<{ slug: string }>();
  const [packState, setPackState] = useState<PublicPackState>({
    kind: "loading"
  });

  useEffect(() => {
    let isMounted = true;

    async function loadPack() {
      try {
        const pack = await getPublicPack(params.slug);

        if (isMounted) {
          setPackState({ kind: "ready", pack });
        }
      } catch (error) {
        const message =
          error instanceof Error ? error.message : "Public pack lookup failed";

        if (isMounted) {
          setPackState({ kind: "error", message });
        }
      }
    }

    loadPack();

    return () => {
      isMounted = false;
    };
  }, [params.slug]);

  if (packState.kind === "loading") {
    return (
      <main className="sheetShell">
        <section className="projectStage detailStage">
          <p className="message">Loading public pack</p>
        </section>
      </main>
    );
  }

  if (packState.kind === "error") {
    return (
      <main className="sheetShell">
        <section className="projectStage detailStage">
          <p className="formError">{packState.message}</p>
        </section>
      </main>
    );
  }

  const pack = packState.pack;

  return (
    <main className="sheetShell">
      <section className="projectStage publicPackStage">
        <header className="projectHeader">
          <div>
            <p className="eyebrow">Published pack</p>
            <h1>{pack.title}</h1>
          </div>
          <Link className="secondaryButton linkButton" href={`/projects/${pack.project_id}`}>
            Project
          </Link>
        </header>

        <section className="sceneBlock">
          <h2>Scene summary</h2>
          <p>{pack.scene_summary}</p>
        </section>

        <section className="publicSection">
          <div className="sectionHeader">
            <h2>Approved storyboard frames</h2>
            <p>{pack.storyboard_frames.length} frames</p>
          </div>
          {pack.storyboard_frames.length > 0 ? (
            <div className="previewGrid">
              {pack.storyboard_frames.map((asset) => (
                <figure key={asset.id}>
                  <img alt={asset.filename} src={localAssetUrl(asset.storage_key)} />
                  <figcaption>{asset.filename}</figcaption>
                </figure>
              ))}
            </div>
          ) : (
            <p className="emptyState">No approved storyboard frames found.</p>
          )}
        </section>

        <section className="publicSection">
          <h2>Animatic</h2>
          <AssetLink asset={pack.animatic} label="Open animatic" />
        </section>

        <section className="publicSection">
          <h2>Shot list</h2>
          <AssetLink asset={pack.shot_list} label="Open shot list" />
        </section>

        <section className="publicSection">
          <h2>Download links</h2>
          <div className="packLinks">
            <AssetLink asset={pack.production_pack} label="Download production pack" />
            <AssetLink asset={pack.manifest} label="Open provenance manifest" />
          </div>
        </section>

        <section className="publicSection">
          <h2>Provenance summary</h2>
          <dl className="compareSummary">
            {Object.entries(pack.provenance_summary).map(([key, value]) => (
              <div key={key}>
                <dt>{key.replaceAll("_", " ")}</dt>
                <dd>{String(value)}</dd>
              </div>
            ))}
          </dl>
        </section>
      </section>
    </main>
  );
}

function AssetLink({
  asset,
  label
}: {
  asset: AssetResponse | null;
  label: string;
}) {
  if (!asset) {
    return <p className="emptyState">Asset missing</p>;
  }

  return (
    <a className="assetDownloadLink" href={localAssetUrl(asset.storage_key)}>
      {label}
      <code>{asset.filename}</code>
    </a>
  );
}
