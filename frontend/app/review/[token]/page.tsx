"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { getReviewPack, localReviewAssetUrl } from "@/lib/api";
import type { AssetResponse, PublicPackResponse } from "@/lib/api";

type ReviewState =
  | { kind: "loading" }
  | { kind: "ready"; pack: PublicPackResponse }
  | { kind: "error"; message: string };

export default function ReviewPackPage() {
  const params = useParams<{ token: string }>();
  const [reviewState, setReviewState] = useState<ReviewState>({
    kind: "loading"
  });

  useEffect(() => {
    let isMounted = true;

    async function loadReview() {
      try {
        const pack = await getReviewPack(params.token);
        if (isMounted) {
          setReviewState({ kind: "ready", pack });
        }
      } catch (error) {
        setReviewState({
          kind: "error",
          message: error instanceof Error ? error.message : "Review lookup failed"
        });
      }
    }

    loadReview();

    return () => {
      isMounted = false;
    };
  }, [params.token]);

  if (reviewState.kind === "loading") {
    return (
      <main className="sheetShell">
        <section className="projectStage detailStage">
          <p className="message">Loading review pack</p>
        </section>
      </main>
    );
  }

  if (reviewState.kind === "error") {
    return (
      <main className="sheetShell">
        <section className="projectStage detailStage">
          <p className="formError">{reviewState.message}</p>
        </section>
      </main>
    );
  }

  const pack = reviewState.pack;

  return (
    <main className="sheetShell">
      <section className="projectStage publicPackStage">
        <header className="projectHeader">
          <div>
            <p className="eyebrow">Review pack</p>
            <h1>{pack.title}</h1>
          </div>
        </header>

        <section className="sceneBlock">
          <h2>Scene summary</h2>
          <p>{pack.scene_summary}</p>
        </section>

        <section className="publicSection">
          <div className="sectionHeader">
            <h2>Storyboard frames</h2>
            <p>{pack.storyboard_frames.length} frames</p>
          </div>
          {pack.storyboard_frames.length > 0 ? (
            <div className="previewGrid">
              {pack.storyboard_frames.map((asset) => (
                <figure key={asset.id}>
                  <img
                    alt={asset.filename}
                    src={localReviewAssetUrl(asset.storage_key, params.token)}
                  />
                  <figcaption>{asset.filename}</figcaption>
                </figure>
              ))}
            </div>
          ) : (
            <p className="emptyState">No storyboard frames found.</p>
          )}
        </section>

        <section className="publicSection">
          <h2>Review links</h2>
          <div className="packLinks">
            <AssetLink asset={pack.animatic} label="Open animatic" token={params.token} />
            <AssetLink asset={pack.shot_list} label="Open shot list" token={params.token} />
            <AssetLink asset={pack.manifest} label="Open manifest" token={params.token} />
          </div>
        </section>
      </section>
    </main>
  );
}

function AssetLink({
  asset,
  label,
  token
}: {
  asset: AssetResponse | null;
  label: string;
  token: string;
}) {
  if (!asset) {
    return <p className="emptyState">Asset missing</p>;
  }

  return (
    <a className="assetDownloadLink" href={localReviewAssetUrl(asset.storage_key, token)}>
      {label}
      <code>{asset.filename}</code>
    </a>
  );
}
