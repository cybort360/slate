"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

type HealthResponse = {
  status: string;
  service: string;
  generation_mode: string;
};

type ApiState =
  | { kind: "loading" }
  | { kind: "online"; data: HealthResponse }
  | { kind: "offline"; message: string };

const apiBaseUrl =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

export default function Home() {
  const [apiState, setApiState] = useState<ApiState>({ kind: "loading" });

  useEffect(() => {
    const controller = new AbortController();

    async function loadHealth() {
      try {
        const response = await fetch(`${apiBaseUrl}/health`, {
          signal: controller.signal
        });

        if (!response.ok) {
          throw new Error(`API returned ${response.status}`);
        }

        const data = (await response.json()) as HealthResponse;
        setApiState({ kind: "online", data });
      } catch (error) {
        if (controller.signal.aborted) {
          return;
        }

        const message =
          error instanceof Error ? error.message : "Unable to reach the API";
        setApiState({ kind: "offline", message });
      }
    }

    loadHealth();

    return () => {
      controller.abort();
    };
  }, []);

  const statusText = useMemo(() => {
    if (apiState.kind === "loading") {
      return "Checking API";
    }

    if (apiState.kind === "online") {
      return "API online";
    }

    return "API offline";
  }, [apiState]);

  return (
    <main className="sheetShell">
      <div className="sheetFrame">
      <section className="siteHero">
        <div className="heroContent">
          <p className="eyebrow">Fig. 1 — The production pack, exploded</p>
          <h1>Every frame, accounted for.</h1>
          <p>
            Slate turns one scene into a versioned production pack with
            storyboards, mood boards, shot lists, manifest verification, and
            approval.
          </p>
          <div className="heroActions">
            <Link className="primaryButton linkButton" href="/signup">
              Create account
            </Link>
            <Link className="secondaryButton linkButton" href="/projects/new">
              Start Rain at Terminal 9
            </Link>
            <Link className="secondaryButton linkButton" href="/architecture">
              View architecture
            </Link>
          </div>
        </div>
        <div className="heroFigure" aria-hidden="true">
          <ExplodedPackFigure />
        </div>
      </section>

      <section className="siteSection">
        <div className="sectionIntro">
          <p className="eyebrow">Studio workflow</p>
          <h2>From scene to review pack</h2>
        </div>

        <div className="bentoGrid">
          <article className="bentoCard hatchCard">
            <p className="panelLabel">Fig. 2 — Studio</p>
            <h3>New ways to create.</h3>
          </article>

          <article className="bentoCard imageCard wideBento">
            <div className="figureArt" aria-hidden="true">
              <ConsoleFigure />
            </div>
            <div>
              <p className="panelLabel">Fig. 3 — Interface</p>
              <h3>Production console</h3>
            </div>
          </article>

          <article className="bentoCard imageCard">
            <div className="figureArt" aria-hidden="true">
              <StorageFigure />
            </div>
            <div>
              <p className="panelLabel">Fig. 4 — Infrastructure</p>
              <h3>Local or B2 storage</h3>
            </div>
          </article>

          <article className="bentoCard bondCard wideBento">
            <p className="panelLabel">Fig. 5 — Traceability</p>
            <h3>Versioned. Verified. Publishable.</h3>
            <p>
              Every generated file receives a database row, storage key,
              SHA-256 hash, provider field, model field, and manifest entry.
            </p>
          </article>
        </div>
      </section>

      <section className="siteSection splitSection">
        <div className="sectionIntro stickyIntro">
          <p className="eyebrow">Manifest contract</p>
          <h2>
            Versioned.
            <br />
            Traceable.
            <br />
            <span>Immutable.</span>
          </h2>
        </div>
        <ul className="featureList">
          {[
            "Provenance Manifest",
            "SHA-256 Hash Verification",
            "Backblaze B2 Sync",
            "Version Comparison",
            "Approval Workflow",
            "Public Pack Publishing",
            "Server-Sent Events Pipeline",
            "Mock Mode Generation"
          ].map((feature) => (
            <li key={feature}>
              <span>{feature}</span>
            </li>
          ))}
        </ul>
      </section>

      <section className="siteSection terminalSection">
        <div className="terminalPanel">
          <div className="terminalBar">
            <span />
            <span />
            <span />
            <code>slate-generate --scene=terminal-9</code>
          </div>
          <pre>
            <span>$</span> slate scene create --name="Rain at Terminal 9"
            {"\n"}✓ Project initialized
            {"\n"}✓ Scene text parsed
            {"\n"}✓ Storyboard frames generated: frame-01.png .. frame-05.png
            {"\n"}✓ Mood boards generated: mood-01.png .. mood-03.png
            {"\n"}✓ Shot list compiled
            {"\n"}✓ Temp audio rendered: temp-audio.mp3
            {"\n"}✓ Animatic placeholder: animatic.mp4
            {"\n"}✓ Provenance manifest: provenance-manifest.json
            {"\n"}✓ SHA-256 hashes verified
            {"\n"}★ Production pack ready: production-pack.zip
          </pre>
        </div>
        <div className="statusPanel" aria-live="polite">
          <div className="statusHeader">
            <span
              className={`statusDot ${
                apiState.kind === "online" ? "online" : "pending"
              }`}
            />
            <span>{statusText}</span>
          </div>

          {apiState.kind === "online" ? (
            <dl className="statusGrid">
              <div>
                <dt>Service</dt>
                <dd>{apiState.data.service}</dd>
              </div>
              <div>
                <dt>Status</dt>
                <dd>{apiState.data.status}</dd>
              </div>
              <div>
                <dt>Generation mode</dt>
                <dd>{apiState.data.generation_mode}</dd>
              </div>
              <div>
                <dt>API URL</dt>
                <dd>{apiBaseUrl}</dd>
              </div>
            </dl>
          ) : (
            <p className="message">
              {apiState.kind === "loading"
                ? `Calling ${apiBaseUrl}/health`
                : apiState.message}
            </p>
          )}
        </div>
      </section>
      </div>
    </main>
  );
}

function ExplodedPackFigure() {
  const ink = "#0f172a";
  const carmine = "#b01f2e";
  const muted = "#55677c";

  return (
    <svg viewBox="0 0 560 780" role="img" aria-label="Exploded view of a Slate production pack">
      <defs>
        <pattern
          id="hatch"
          width="7"
          height="7"
          patternTransform="rotate(45)"
          patternUnits="userSpaceOnUse"
        >
          <rect width="7" height="7" fill="#ffffff" />
          <line x1="0" y1="0" x2="0" y2="7" stroke={ink} strokeWidth="1" opacity="0.75" />
        </pattern>
      </defs>

      {/* registration marks */}
      <g stroke={ink} strokeWidth="1">
        <path d="M18 24h12M24 18v12" />
        <path d="M530 24h12M536 18v12" />
        <path d="M18 756h12M24 750v12" />
        <path d="M530 756h12M536 750v12" />
      </g>

      {/* center axis */}
      <line x1="250" y1="20" x2="250" y2="642" stroke={ink} strokeWidth="1" strokeDasharray="9 6" />

      {/* 12 — mood board */}
      <g stroke={ink} strokeWidth="1.5" fill="#ffffff">
        <rect x="185" y="40" width="130" height="84" />
        <line x1="228" y1="40" x2="228" y2="124" />
        <line x1="271" y1="40" x2="271" y2="124" />
        <rect x="228" y="40" width="43" height="84" fill="url(#hatch)" stroke="none" />
        <rect x="228" y="40" width="43" height="84" fill="none" />
      </g>
      <path d="M96 54 Q146 42 178 74" fill="none" stroke={ink} strokeWidth="1" />
      <circle cx="181" cy="77" r="3" fill="#ffffff" stroke={ink} strokeWidth="1" />
      <text x="76" y="58" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize="13">12</text>

      {/* 14 — storyboard */}
      <g stroke={ink} strokeWidth="1.5" fill="#ffffff">
        <rect x="160" y="154" width="180" height="104" />
        <line x1="160" y1="206" x2="340" y2="206" />
        <line x1="220" y1="154" x2="220" y2="258" />
        <line x1="280" y1="154" x2="280" y2="258" />
        <rect x="280" y="206" width="60" height="52" fill="url(#hatch)" stroke="none" />
        <rect x="280" y="206" width="60" height="52" fill="none" />
      </g>
      <path d="M432 172 Q392 150 348 198" fill="none" stroke={ink} strokeWidth="1" />
      <circle cx="345" cy="201" r="3" fill="#ffffff" stroke={ink} strokeWidth="1" />
      <text x="438" y="176" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize="13">14</text>

      {/* 18 — shot list */}
      <g stroke={ink} strokeWidth="1.5" fill="#ffffff">
        <rect x="190" y="288" width="120" height="118" />
        <line x1="204" y1="310" x2="296" y2="310" strokeWidth="1" />
        <line x1="204" y1="328" x2="296" y2="328" strokeWidth="1" />
        <line x1="204" y1="346" x2="296" y2="346" strokeWidth="1" />
        <line x1="204" y1="364" x2="296" y2="364" strokeWidth="1" />
        <line x1="204" y1="382" x2="264" y2="382" strokeWidth="1" />
      </g>
      <path d="M96 322 Q142 306 183 340" fill="none" stroke={ink} strokeWidth="1" />
      <circle cx="186" cy="343" r="3" fill="#ffffff" stroke={ink} strokeWidth="1" />
      <text x="76" y="326" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize="13">18</text>

      {/* 20 — temp audio */}
      <g stroke={ink} strokeWidth="1.5" fill="#ffffff">
        <rect x="170" y="436" width="160" height="56" />
      </g>
      <g stroke={ink} strokeWidth="1.25">
        <path d="M182 464v-8M190 464v-16M198 464v-24M206 464v-12M214 464v-20M222 464v-28M230 464v-14M238 464v-22M246 464v-10M254 464v-18M262 464v-26M270 464v-12M278 464v-20M286 464v-28M294 464v-14M302 464v-22M310 464v-8M318 464v-16" />
        <path d="M182 464v8M190 464v16M198 464v24M206 464v12M214 464v20M222 464v28M230 464v14M238 464v22M246 464v10M254 464v18M262 464v26M270 464v12M278 464v20M286 464v28M294 464v14M302 464v22M310 464v8M318 464v16" opacity="0.45" />
      </g>
      <path d="M432 446 Q392 430 338 458" fill="none" stroke={ink} strokeWidth="1" />
      <circle cx="335" cy="460" r="3" fill="#ffffff" stroke={ink} strokeWidth="1" />
      <text x="438" y="450" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize="13">20</text>

      {/* 22 — animatic */}
      <g stroke={ink} strokeWidth="1.5" fill="#ffffff">
        <rect x="178" y="522" width="144" height="90" />
        <polygon points="236,545 236,589 272,567" fill={ink} stroke="none" />
        <rect x="186" y="528" width="6" height="5" strokeWidth="1" />
        <rect x="204" y="528" width="6" height="5" strokeWidth="1" />
        <rect x="222" y="528" width="6" height="5" strokeWidth="1" />
        <rect x="240" y="528" width="6" height="5" strokeWidth="1" />
        <rect x="258" y="528" width="6" height="5" strokeWidth="1" />
        <rect x="276" y="528" width="6" height="5" strokeWidth="1" />
        <rect x="294" y="528" width="6" height="5" strokeWidth="1" />
      </g>
      <path d="M96 556 Q140 540 171 562" fill="none" stroke={ink} strokeWidth="1" />
      <circle cx="174" cy="564" r="3" fill="#ffffff" stroke={ink} strokeWidth="1" />
      <text x="76" y="560" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize="13">22</text>

      {/* 26 — production pack plinth */}
      <g stroke={ink} strokeWidth="1.5">
        <rect x="150" y="642" width="200" height="44" fill="url(#hatch)" />
        <rect x="150" y="642" width="200" height="44" fill="none" />
      </g>
      <text x="250" y="668" textAnchor="middle" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize="10" letterSpacing="2">
        PRODUCTION PACK
      </text>
      <path d="M432 652 Q400 640 358 658" fill="none" stroke={ink} strokeWidth="1" />
      <circle cx="355" cy="660" r="3" fill="#ffffff" stroke={ink} strokeWidth="1" />
      <text x="438" y="656" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize="13">26</text>

      {/* 23 — provenance manifest, under examination */}
      <g stroke={carmine} strokeWidth="1.5" fill="#ffffff">
        <rect x="384" y="596" width="92" height="80" />
        <line x1="394" y1="612" x2="440" y2="612" strokeWidth="1" />
        <line x1="394" y1="622" x2="440" y2="622" strokeWidth="1" />
        <line x1="394" y1="632" x2="426" y2="632" strokeWidth="1" />
        <circle cx="448" cy="652" r="14" fill="none" />
        <circle cx="448" cy="652" r="9.5" fill="none" strokeWidth="1" strokeDasharray="2.5 2.5" />
        <path d="M443 652 L447 656 L454 648" fill="none" strokeWidth="1.5" />
      </g>
      <path d="M508 580 Q502 606 482 626" fill="none" stroke={carmine} strokeWidth="1" />
      <circle cx="479" cy="629" r="3" fill="#ffffff" stroke={carmine} strokeWidth="1" />
      <text x="492" y="576" fill={carmine} fontFamily="JetBrains Mono, monospace" fontSize="13">23</text>

      {/* spec card for part 23 */}
      <polygon
        points="366,700 548,700 548,756 538,766 366,766 356,756 356,710"
        fill="#ffffff"
        stroke={carmine}
        strokeWidth="1.5"
      />
      <text x="372" y="730" fill={carmine} fontFamily="Cinzel, serif" fontSize="19" fontWeight="700">23</text>
      <text x="400" y="718" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize="9" letterSpacing="1.5">
        PROVENANCE MANIFEST
      </text>
      <text x="400" y="734" fill={muted} fontFamily="JetBrains Mono, monospace" fontSize="8.5">
        MAT&apos;L — JSON · SHA-256
      </text>
      <text x="400" y="750" fill={muted} fontFamily="JetBrains Mono, monospace" fontSize="8.5">
        STATUS — VERIFIED
      </text>

      <text x="24" y="740" fill={muted} fontFamily="JetBrains Mono, monospace" fontSize="9" letterSpacing="2">
        PACK CONTENTS — DRAWN TO SCALE
      </text>
    </svg>
  );
}

function ConsoleFigure() {
  const ink = "#0f172a";
  const carmine = "#b01f2e";

  return (
    <svg viewBox="0 0 400 300" preserveAspectRatio="xMidYMid meet">
      <defs>
        <pattern id="hatch-console" width="7" height="7" patternTransform="rotate(45)" patternUnits="userSpaceOnUse">
          <rect width="7" height="7" fill="#ffffff" />
          <line x1="0" y1="0" x2="0" y2="7" stroke={ink} strokeWidth="1" opacity="0.75" />
        </pattern>
      </defs>
      <rect width="400" height="300" fill="#ffffff" />
      <line x1="30" y1="150" x2="370" y2="150" stroke={ink} strokeWidth="1" strokeDasharray="8 5" />
      <g stroke={ink} strokeWidth="1.5" fill="#ffffff">
        <rect x="48" y="96" width="66" height="70" />
        <rect x="126" y="76" width="66" height="110" />
        <rect x="204" y="96" width="66" height="70" />
        <rect x="282" y="66" width="66" height="130" />
      </g>
      <rect x="126" y="76" width="66" height="110" fill="url(#hatch-console)" />
      <rect x="126" y="76" width="66" height="110" fill="none" stroke={ink} strokeWidth="1.5" />
      <g stroke={ink} strokeWidth="1">
        <line x1="60" y1="116" x2="102" y2="116" />
        <line x1="60" y1="128" x2="92" y2="128" />
        <line x1="216" y1="116" x2="258" y2="116" />
        <line x1="216" y1="128" x2="248" y2="128" />
      </g>
      <polygon points="304,110 304,152 330,131" fill={ink} />
      <line x1="159" y1="40" x2="159" y2="220" stroke={carmine} strokeWidth="1.25" />
      <circle cx="159" cy="40" r="4" fill="#ffffff" stroke={carmine} strokeWidth="1.25" />
      <text x="30" y="252" fill={carmine} fontFamily="JetBrains Mono, monospace" fontSize="10" letterSpacing="2">
        REVISION PASS — V2 UNDER EXAMINATION
      </text>
    </svg>
  );
}

function StorageFigure() {
  const ink = "#0f172a";
  const carmine = "#b01f2e";

  return (
    <svg viewBox="0 0 400 300" preserveAspectRatio="xMidYMid meet">
      <defs>
        <pattern id="hatch-storage" width="7" height="7" patternTransform="rotate(45)" patternUnits="userSpaceOnUse">
          <rect width="7" height="7" fill="#ffffff" />
          <line x1="0" y1="0" x2="0" y2="7" stroke={ink} strokeWidth="1" opacity="0.75" />
        </pattern>
      </defs>
      <rect width="400" height="300" fill="#ffffff" />
      <g stroke={ink} strokeWidth="1.5" fill="#ffffff">
        <path d="M90 190 v56 c0 14 49 14 49 0 v-56" />
        <ellipse cx="114.5" cy="190" rx="24.5" ry="8" />
        <path d="M170 190 v56 c0 14 49 14 49 0 v-56" />
        <ellipse cx="194.5" cy="190" rx="24.5" ry="8" />
        <path d="M250 190 v56 c0 14 49 14 49 0 v-56" />
        <ellipse cx="274.5" cy="190" rx="24.5" ry="8" />
      </g>
      <path d="M170 190 v56 c0 14 49 14 49 0 v-56 Z" fill="url(#hatch-storage)" opacity="0.55" />
      <g stroke={ink} strokeWidth="1.5" fill="#ffffff">
        <rect x="150" y="60" width="90" height="52" />
        <line x1="150" y1="86" x2="240" y2="86" strokeWidth="1" />
      </g>
      <text x="162" y="79" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize="9" letterSpacing="1.5">
        B2 ARCHIVE
      </text>
      <text x="162" y="103" fill="#55677c" fontFamily="JetBrains Mono, monospace" fontSize="8">
        slate/projects/…
      </text>
      <path d="M195 138 v38" stroke={carmine} strokeWidth="1.25" strokeDasharray="5 4" />
      <polygon points="195,182 190,172 200,172" fill={carmine} />
      <text x="90" y="286" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize="10" letterSpacing="2">
        LOCAL VAULT → OBJECT STORAGE
      </text>
    </svg>
  );
}
