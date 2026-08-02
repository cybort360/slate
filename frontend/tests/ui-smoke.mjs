// UI smoke test for the Slate frontend.
//
// Drives a real headless Chrome through every route class: anonymous pages,
// an authenticated project workspace (fresh signup, generated version), and
// the published public pack. Asserts HTTP status, key content markers, image
// rendering, and zero console/page errors.
//
// Requires the dev servers to be running (`npm run dev`).
//
// Cleanup: the fixture project is deleted via the API (soft delete) and its
// local storage directory is removed. In Backblaze B2 mode the fixture's
// uploaded objects are NOT reclaimed (no delete endpoint); an occasional
// bucket sweep against live `assets.b2_key` values clears them.
//
// Usage:
//   node frontend/tests/ui-smoke.mjs
// Env:
//   SLATE_APP_URL  (default http://localhost:3000)
//   SLATE_API_URL  (default http://localhost:8000)
//   CHROME_PATH    (default: playwright headless-shell cache path)

import puppeteer from "puppeteer-core";

const APP = process.env.SLATE_APP_URL ?? "http://localhost:3000";
const API = process.env.SLATE_API_URL ?? "http://localhost:8000";
const CHROME =
  process.env.CHROME_PATH ??
  "/Users/user/Library/Caches/ms-playwright/chromium_headless_shell-1234/chrome-headless-shell-mac-arm64/chrome-headless-shell";

const failures = [];
const passes = [];

function check(name, condition, detail = "") {
  if (condition) {
    passes.push(name);
    console.log(`  ok    ${name}`);
  } else {
    failures.push(`${name}${detail ? ` — ${detail}` : ""}`);
    console.error(`  FAIL  ${name}${detail ? ` — ${detail}` : ""}`);
  }
}

async function probe(url) {
  try {
    const response = await fetch(url, { signal: AbortSignal.timeout(5000) });
    return response.ok;
  } catch {
    return false;
  }
}

// Minimal cookie jar for the API setup calls.
const jar = new Map();
function cookieHeader() {
  return [...jar.entries()].map(([k, v]) => `${k}=${v}`).join("; ");
}
function storeCookies(response) {
  for (const raw of response.headers.getSetCookie?.() ?? []) {
    const [pair] = raw.split(";");
    const index = pair.indexOf("=");
    jar.set(pair.slice(0, index).trim(), pair.slice(index + 1).trim());
  }
}

async function api(method, path, payload) {
  const response = await fetch(`${API}${path}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      Cookie: cookieHeader(),
      "X-CSRF-Token": jar.get("slate_csrf") ?? "",
    },
    body: payload === undefined ? undefined : JSON.stringify(payload),
  });
  storeCookies(response);
  const body = await response.json().catch(() => null);
  return { status: response.status, body };
}

const pageErrors = [];
const consoleErrors = [];

async function visit(page, path, marker) {
  const response = await page.goto(`${APP}${path}`, {
    waitUntil: "networkidle0",
    timeout: 30000,
  });
  const status = response?.status() ?? 0;
  check(`GET ${path} → 200`, status === 200, `got ${status}`);
  if (marker) {
    const found = await page.evaluate(
      (text) => document.body.innerText.toUpperCase().includes(text.toUpperCase()),
      marker
    );
    check(`${path} renders "${marker}"`, found);
  }
}

async function main() {
  console.log("slate ui smoke\n");

  const apiUp = await probe(`${API}/health`);
  const appUp = await probe(APP);
  if (!apiUp || !appUp) {
    console.error(
      `dev servers not reachable (app ${APP}: ${appUp ? "up" : "DOWN"}, api ${API}: ${apiUp ? "up" : "DOWN"})\nstart them with: npm run dev`
    );
    process.exit(2);
  }

  const browser = await puppeteer.launch({
    executablePath: CHROME,
    args: ["--no-sandbox"],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900 });
  page.on("pageerror", (error) => pageErrors.push(String(error)));
  page.on("console", (message) => {
    if (message.type() !== "error") return;
    const text = message.text();
    // Anonymous pages probe /api/auth/me and get an expected 401.
    if (/Failed to load resource.*\b401\b/.test(text)) return;
    consoleErrors.push(text);
  });

  // ——— Anonymous routes ———
  console.log("anonymous routes");
  await visit(page, "/", "EVERY FRAME");
  await visit(page, "/signin", "SIGN IN");
  await visit(page, "/signup", "CREATE ACCOUNT");
  await visit(page, "/architecture", "SLATE SYSTEM MAP");

  // ——— API setup: fresh user, project, generated version ———
  console.log("api setup");
  const stamp = Date.now();
  const email = `ui-smoke-${stamp}@slate.local`;
  const password = `smoke-pass-${stamp}`;
  const signup = await api("POST", "/api/auth/signup", {
    email,
    password,
    display_name: "UI Smoke",
  });
  check("signup", signup.status === 201, `got ${signup.status}`);

  const project = await api("POST", "/api/projects", {
    title: `Smoke Scene ${stamp}`,
    logline: "A smoke-test scene.",
    source_scene: "Rain floods Terminal 9. Mara runs.",
    genre: "Near-future thriller",
    visual_style: "Rain-soaked noir",
    storyboard_frame_count: 3,
  });
  check("create project", project.status === 201, `got ${project.status}`);
  const projectId = project.body?.id;

  const version = await api("POST", `/api/projects/${projectId}/versions`, {
    director_note: "smoke",
  });
  check("create version", version.status === 201, `got ${version.status}`);
  const versionId = version.body?.id;

  const generate = await api(
    "POST",
    `/api/projects/${projectId}/versions/${versionId}/generate`
  );
  check("generate", generate.status === 200, `got ${generate.status}`);

  let ready = null;
  const deadline = Date.now() + 90000;
  while (Date.now() < deadline) {
    await new Promise((resolve) => setTimeout(resolve, 2000));
    const poll = await api(
      "GET",
      `/api/projects/${projectId}/versions/${versionId}`
    );
    if (["ready", "ready_for_review", "approved"].includes(poll.body?.status)) {
      ready = poll.body;
      break;
    }
    if (poll.body?.status === "failed") break;
  }
  check("pipeline completes", ready !== null, "timed out or failed");

  // ——— Authenticated routes ———
  console.log("authenticated routes");
  await page.setCookie(
    { name: "slate_session", value: jar.get("slate_session") ?? "", url: APP },
    { name: "slate_csrf", value: jar.get("slate_csrf") ?? "", url: APP }
  );
  await visit(page, "/projects", `Smoke Scene ${stamp}`);
  await visit(page, `/projects/${projectId}`, `Smoke Scene ${stamp}`);
  const versionNumber = version.body?.version_number ?? 1;
  await visit(
    page,
    `/projects/${projectId}/versions/${versionId}`,
    `VERSION ${versionNumber}`
  );

  // Storyboard tab: every preview image must actually render.
  const tabClicked = await page.evaluate(() => {
    const tab = [...document.querySelectorAll("button, a")].find((el) =>
      el.textContent.trim().toUpperCase().includes("STORYBOARD")
    );
    if (tab) {
      tab.click();
      return true;
    }
    return false;
  });
  check("storyboard tab present", tabClicked);
  await new Promise((resolve) => setTimeout(resolve, 1500));
  const brokenImages = await page.evaluate(() =>
    [...document.querySelectorAll("img")].filter(
      (img) => img.complete && img.naturalWidth === 0
    ).length
  );
  check("all images render", brokenImages === 0, `${brokenImages} broken`);

  await visit(page, `/projects/${projectId}/compare`, "COMPARISON");
  await visit(page, "/account", email);

  // ——— Approve, publish, public pack ———
  console.log("publish flow");
  const approve = await api(
    "POST",
    `/api/projects/${projectId}/versions/${versionId}/approve`
  );
  check("approve", approve.status === 200, `got ${approve.status}`);
  const publish = await api("POST", `/api/projects/${projectId}/publish`);
  check("publish", publish.status === 200, `got ${publish.status}`);
  const slug = publish.body?.slug;
  await visit(page, `/public/packs/${slug}`, "PUBLISHED PACK");

  await browser.close();

  // Leave no fixtures behind: soft delete via API, then drop the local
  // storage directory (the API does not remove files).
  const cleanup = await api("DELETE", `/api/projects/${projectId}`);
  if (cleanup.status !== 200) {
    console.warn(`  warn  fixture cleanup failed (${cleanup.status}) — delete project ${projectId} manually`);
  }
  const { rmSync } = await import("node:fs");
  const repoRoot = new URL("../../", import.meta.url).pathname;
  const storageRoot = process.env.LOCAL_STORAGE_ROOT ?? ".local-storage/slate";
  rmSync(`${repoRoot}${storageRoot}/projects/${projectId}`, {
    recursive: true,
    force: true,
  });

  // ——— Error sweep ———
  check("zero page errors", pageErrors.length === 0, pageErrors[0] ?? "");
  check(
    "zero console errors",
    consoleErrors.length === 0,
    consoleErrors[0] ?? ""
  );

  console.log(`\n${passes.length} passed, ${failures.length} failed`);
  if (failures.length) {
    for (const failure of failures) console.error(`  - ${failure}`);
    process.exit(1);
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
