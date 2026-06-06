const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000";

async function parseResponse(response) {
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `请求失败：${response.status}`);
  }
  return response.json();
}

export async function fetchSettings() {
  return parseResponse(await fetch(`${API_BASE}/api/settings`));
}

export async function saveSettings(settings) {
  return parseResponse(
    await fetch(`${API_BASE}/api/settings`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings),
    }),
  );
}

export async function formatFiles(files) {
  const body = new FormData();
  Array.from(files).forEach((file) => body.append("files", file));
  return parseResponse(
    await fetch(`${API_BASE}/api/format`, {
      method: "POST",
      body,
    }),
  );
}

export function downloadUrl(jobId) {
  return `${API_BASE}/api/jobs/${jobId}/download`;
}
