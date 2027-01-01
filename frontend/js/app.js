// Set this to your deployed FastAPI URL when publishing the frontend.
const API_BASE = "http://127.0.0.1:8000";

const form = document.querySelector("#video-form");
const urlInput = document.querySelector("#video-url");
const fetchButton = document.querySelector("#fetch-btn");
const downloadButton = document.querySelector("#download-btn");
const pasteButton = document.querySelector("#paste-btn");
const statusEl = document.querySelector("#status");
const resultCard = document.querySelector("#result");

let currentVideoUrl = "";

function setStatus(message, type = "") {
  statusEl.textContent = message;
  statusEl.className = `status ${type}`;
}

function formatDuration(seconds) {
  if (!Number.isFinite(seconds)) return "Duration unavailable";
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  return h ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}` : `${m}:${String(s).padStart(2, "0")}`;
}

async function parseError(response) {
  try {
    const data = await response.json();
    return data.detail || "Something went wrong.";
  } catch {
    return `Request failed (${response.status}).`;
  }
}

pasteButton.addEventListener("click", async () => {
  try {
    urlInput.value = await navigator.clipboard.readText();
    urlInput.focus();
  } catch {
    setStatus("Clipboard access is unavailable. Paste the URL manually.", "error");
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const url = urlInput.value.trim();
  if (!url) return;

  fetchButton.disabled = true;
  resultCard.classList.add("hidden");
  setStatus("Fetching video information…");

  try {
    const response = await fetch(`${API_BASE}/api/info`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url, quality: 720 })
    });
    if (!response.ok) throw new Error(await parseError(response));

    const video = await response.json();
    currentVideoUrl = url;
    document.querySelector("#thumbnail").src = video.thumbnail || "";
    document.querySelector("#thumbnail").alt = `Thumbnail for ${video.title}`;
    document.querySelector("#video-title").textContent = video.title;
    document.querySelector("#uploader").textContent = `Uploaded by ${video.uploader}`;
    document.querySelector("#duration").textContent = formatDuration(video.duration);
    resultCard.classList.remove("hidden");
    setStatus("Video information loaded. Choose a quality to continue.", "success");
  } catch (error) {
    setStatus(error.message || "Unable to fetch video information.", "error");
  } finally {
    fetchButton.disabled = false;
  }
});

downloadButton.addEventListener("click", async () => {
  if (!currentVideoUrl) return;
  downloadButton.disabled = true;
  setStatus("Preparing your download. This may take a little while…");

  try {
    const response = await fetch(`${API_BASE}/api/download`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        url: currentVideoUrl,
        quality: Number(document.querySelector("#quality").value)
      })
    });
    if (!response.ok) throw new Error(await parseError(response));

    const blob = await response.blob();
    const disposition = response.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename\*=UTF-8''([^;]+)|filename="?([^"]+)"?/i);
    const filename = match ? decodeURIComponent(match[1] || match[2]) : "streamfetch-video.mp4";
    const objectUrl = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = objectUrl;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(objectUrl);
    setStatus("Download started.", "success");
  } catch (error) {
    setStatus(error.message || "Download failed.", "error");
  } finally {
    downloadButton.disabled = false;
  }
});
