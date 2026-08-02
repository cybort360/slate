export const apiBaseUrl =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

const csrfCookieName = "slate_csrf";

export type ProjectPayload = {
  title: string;
  source_scene: string;
  genre: string;
  visual_style: string;
  aspect_ratio: string;
  storyboard_frame_count: number;
  director_note: string;
};

export type UserResponse = {
  id: string;
  email: string;
  display_name: string;
  plan: string;
};

export type ProjectResponse = {
  id: string;
  title: string;
  slug: string;
  logline: string;
  source_scene: string;
  genre: string;
  visual_style: string;
  aspect_ratio: string;
  storyboard_frame_count: number;
  storage_mode: string;
  approved_version_id: string;
  published_at: string | null;
  archived_at: string | null;
  deleted_at: string | null;
  versions: VersionResponse[];
  pipeline_events: PipelineEventResponse[];
};

export type VersionResponse = {
  id: string;
  version_number: number;
  title: string;
  status: string;
  storage_mode: string;
  director_note: string;
  created_at: string;
  updated_at: string;
};

export type AssetResponse = {
  id: string;
  kind: string;
  filename: string;
  storage_key: string;
  b2_key: string;
  content_type: string;
  provider: string;
  model: string;
  sha256: string;
  created_at: string;
};

export type VersionDetailResponse = VersionResponse & {
  assets: AssetResponse[];
};

export type ManifestVerificationAsset = {
  filename: string;
  storage_key: string;
  expected_sha256: string;
  actual_sha256: string;
  passed: boolean;
};

export type ManifestVerificationResponse = {
  project_id: string;
  version_id: string;
  passed: boolean;
  assets: ManifestVerificationAsset[];
};

export type PublicPackResponse = {
  project_id: string;
  version_id: string;
  slug: string;
  title: string;
  scene_summary: string;
  storyboard_frames: AssetResponse[];
  animatic: AssetResponse | null;
  shot_list: AssetResponse | null;
  production_pack: AssetResponse | null;
  manifest: AssetResponse | null;
  provenance_summary: Record<string, string | number>;
};

export type ReviewInviteResponse = {
  id: string;
  project_id: string;
  version_id: string;
  label: string;
  review_url: string;
  created_at: string;
};

export type UsageResponse = {
  plan: string;
  generation_limit: number;
  generation_count: number;
  generation_remaining: number;
};

export type PipelineEventResponse = {
  id: string;
  project_id: string;
  version_id: string;
  step: string;
  status: "queued" | "running" | "completed" | "failed" | string;
  message: string;
  created_at: string;
};

async function apiErrorMessage(
  response: Response,
  fallback: string
): Promise<string> {
  try {
    const body = (await response.json()) as {
      detail?: string | Array<{ msg?: string }>;
    };

    if (typeof body.detail === "string") {
      return body.detail;
    }

    if (Array.isArray(body.detail)) {
      return body.detail
        .map((item) => item.msg)
        .filter(Boolean)
        .join(", ");
    }
  } catch {
    return `${fallback} (${response.status})`;
  }

  return `${fallback} (${response.status})`;
}

function readCookie(name: string): string {
  if (typeof document === "undefined") {
    return "";
  }

  const cookie = document.cookie
    .split("; ")
    .find((item) => item.startsWith(`${name}=`));

  return cookie ? decodeURIComponent(cookie.split("=").slice(1).join("=")) : "";
}

async function csrfHeaders(): Promise<Record<string, string>> {
  let token = readCookie(csrfCookieName);

  if (!token) {
    await getCurrentUser();
    token = readCookie(csrfCookieName);
  }

  return token ? { "X-CSRF-Token": token } : {};
}

export async function createProject(
  payload: ProjectPayload
): Promise<ProjectResponse> {
  const response = await fetch(`${apiBaseUrl}/api/projects`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(await csrfHeaders())
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Project creation failed"));
  }

  return (await response.json()) as ProjectResponse;
}

export async function getProject(projectId: string): Promise<ProjectResponse> {
  const response = await fetch(`${apiBaseUrl}/api/projects/${projectId}`, {
    cache: "no-store",
    credentials: "include"
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Project lookup failed"));
  }

  return (await response.json()) as ProjectResponse;
}

export async function listProjects(): Promise<ProjectResponse[]> {
  const response = await fetch(`${apiBaseUrl}/api/projects`, {
    cache: "no-store",
    credentials: "include"
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Project list failed"));
  }

  return (await response.json()) as ProjectResponse[];
}

export async function createVersion(
  projectId: string,
  directorNote = ""
): Promise<VersionResponse> {
  const response = await fetch(`${apiBaseUrl}/api/projects/${projectId}/versions`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(await csrfHeaders())
    },
    body: JSON.stringify({
      director_note: directorNote
    })
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Version creation failed"));
  }

  return (await response.json()) as VersionResponse;
}

export async function generateVersion(
  projectId: string,
  versionId: string
): Promise<VersionResponse> {
  const response = await fetch(
    `${apiBaseUrl}/api/projects/${projectId}/versions/${versionId}/generate`,
    {
      method: "POST",
      credentials: "include",
      headers: await csrfHeaders()
    }
  );

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Version generation failed"));
  }

  return (await response.json()) as VersionResponse;
}

export function versionEventsUrl(projectId: string, versionId: string): string {
  return `${apiBaseUrl}/api/projects/${projectId}/versions/${versionId}/events`;
}

export function localAssetUrl(storageKey: string): string {
  return `${apiBaseUrl}/local-assets/${storageKey}`;
}

export function localReviewAssetUrl(storageKey: string, token: string): string {
  return `${apiBaseUrl}/local-assets/${storageKey}?review_token=${encodeURIComponent(token)}`;
}

export function formatStorageMode(storageMode: string): string {
  return storageMode === "b2" ? "Backblaze B2" : "Local mock storage";
}

export async function getVersion(
  projectId: string,
  versionId: string
): Promise<VersionDetailResponse> {
  const response = await fetch(
    `${apiBaseUrl}/api/projects/${projectId}/versions/${versionId}`,
    {
      cache: "no-store",
      credentials: "include"
    }
  );

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Version lookup failed"));
  }

  return (await response.json()) as VersionDetailResponse;
}

export async function verifyManifest(
  projectId: string,
  versionId: string
): Promise<ManifestVerificationResponse> {
  const response = await fetch(
    `${apiBaseUrl}/api/projects/${projectId}/versions/${versionId}/verify`,
    {
      method: "POST",
      credentials: "include",
      headers: await csrfHeaders()
    }
  );

  if (!response.ok) {
    throw new Error(
      await apiErrorMessage(response, "Manifest verification failed")
    );
  }

  return (await response.json()) as ManifestVerificationResponse;
}

export async function approveVersion(
  projectId: string,
  versionId: string
): Promise<VersionDetailResponse> {
  const response = await fetch(
    `${apiBaseUrl}/api/projects/${projectId}/versions/${versionId}/approve`,
    {
      method: "POST",
      credentials: "include",
      headers: await csrfHeaders()
    }
  );

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Version approval failed"));
  }

  return (await response.json()) as VersionDetailResponse;
}

export async function publishProject(projectId: string): Promise<ProjectResponse> {
  const response = await fetch(`${apiBaseUrl}/api/projects/${projectId}/publish`, {
    method: "POST",
    credentials: "include",
    headers: await csrfHeaders()
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Project publish failed"));
  }

  return (await response.json()) as ProjectResponse;
}

export async function archiveProject(projectId: string): Promise<ProjectResponse> {
  const response = await fetch(`${apiBaseUrl}/api/projects/${projectId}/archive`, {
    method: "POST",
    credentials: "include",
    headers: await csrfHeaders()
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Project archive failed"));
  }

  return (await response.json()) as ProjectResponse;
}

export async function deleteProject(projectId: string): Promise<ProjectResponse> {
  const response = await fetch(`${apiBaseUrl}/api/projects/${projectId}`, {
    method: "DELETE",
    credentials: "include",
    headers: await csrfHeaders()
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Project delete failed"));
  }

  return (await response.json()) as ProjectResponse;
}

export async function createReviewInvite(
  projectId: string,
  versionId: string
): Promise<ReviewInviteResponse> {
  const response = await fetch(`${apiBaseUrl}/api/projects/${projectId}/invites`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(await csrfHeaders())
    },
    body: JSON.stringify({
      version_id: versionId,
      label: "Review link"
    })
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Review link creation failed"));
  }

  return (await response.json()) as ReviewInviteResponse;
}

export async function getPublicPack(slug: string): Promise<PublicPackResponse> {
  const response = await fetch(`${apiBaseUrl}/api/public/packs/${slug}`, {
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Public pack lookup failed"));
  }

  return (await response.json()) as PublicPackResponse;
}

export async function getReviewPack(token: string): Promise<PublicPackResponse> {
  const response = await fetch(`${apiBaseUrl}/api/public/review/${token}`, {
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Review pack lookup failed"));
  }

  return (await response.json()) as PublicPackResponse;
}

export async function getCurrentUser(): Promise<UserResponse | null> {
  const response = await fetch(`${apiBaseUrl}/api/auth/me`, {
    cache: "no-store",
    credentials: "include"
  });

  if (response.status === 401) {
    return null;
  }

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Session lookup failed"));
  }

  return (await response.json()) as UserResponse;
}

export async function signIn(payload: {
  email: string;
  password: string;
}): Promise<UserResponse> {
  const response = await fetch(`${apiBaseUrl}/api/auth/signin`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Sign in failed"));
  }

  return (await response.json()) as UserResponse;
}

export async function signUp(payload: {
  email: string;
  password: string;
  display_name: string;
}): Promise<UserResponse> {
  const response = await fetch(`${apiBaseUrl}/api/auth/signup`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Sign up failed"));
  }

  return (await response.json()) as UserResponse;
}

export async function signOut(): Promise<void> {
  const response = await fetch(`${apiBaseUrl}/api/auth/signout`, {
    method: "POST",
    credentials: "include",
    headers: await csrfHeaders()
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Sign out failed"));
  }
}

export async function updateProfile(payload: {
  display_name: string;
}): Promise<UserResponse> {
  const response = await fetch(`${apiBaseUrl}/api/auth/me`, {
    method: "PATCH",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(await csrfHeaders())
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Profile update failed"));
  }

  return (await response.json()) as UserResponse;
}

export async function getUsage(): Promise<UsageResponse> {
  const response = await fetch(`${apiBaseUrl}/api/projects/usage/me`, {
    cache: "no-store",
    credentials: "include"
  });

  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, "Usage lookup failed"));
  }

  return (await response.json()) as UsageResponse;
}
