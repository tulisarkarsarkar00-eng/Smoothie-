const ipInput = document.getElementById("cameraIp");
const connectBtn = document.getElementById("connectBtn");
const video = document.getElementById("videoFeed");
const placeholder = document.getElementById("placeholder");
const statusBox = document.getElementById("status");
const feedMessage = document.getElementById("feedMessage");
const aiToggle = document.getElementById("aiToggle");
const objectCount = document.getElementById("objectCount");
const aiState = document.getElementById("aiState");
const detectionList = document.getElementById("detectionList");

let poller = null;
let currentIp = "";

function setStatus(connected, message) {
  statusBox.classList.toggle("connected", connected);
  statusBox.querySelector("span").textContent = message;
}

function connectCamera() {
  const ip = ipInput.value.trim()
    .replace(/^https?:\/\//, "")
    .replace(/\/$/, "");

  if (!ip) {
    feedMessage.textContent =
      "Enter the ESP32 camera IP address first.";
    ipInput.focus();
    return;
  }

  currentIp = ip;

  connectBtn.disabled = true;
  connectBtn.textContent = "Connecting…";

  setStatus(false, "Connecting");
  feedMessage.textContent =
    "Connecting to camera and loading AI...";

  aiState.textContent = "Loading";
  placeholder.style.display = "flex";
  video.style.display = "none";

  fetch(`/api/connect?ip=${encodeURIComponent(ip)}&ai=${aiToggle.checked ? "1" : "0"}`)
    .then(response => response.json())
    .then(data => {
      if (!data.ok) {
        throw new Error(data.error || "Could not connect");
      }

      video.src =
        `/video_feed?ip=${encodeURIComponent(ip)}&ai=${aiToggle.checked ? "1" : "0"}&t=${Date.now()}`;

      video.onload = () => {
        placeholder.style.display = "none";
        video.style.display = "block";

        setStatus(true, "Connected");

        feedMessage.textContent =
          "Live camera connected. AI is processing on this laptop.";

        connectBtn.disabled = false;
        connectBtn.textContent = "Connect";
      };

      video.onerror = () => {
        setStatus(false, "Feed error");

        feedMessage.textContent =
          "The video stream stopped. Check the camera IP and Wi-Fi.";

        connectBtn.disabled = false;
        connectBtn.textContent = "Connect";
      };

      startPolling();
    })
    .catch(error => {
      setStatus(false, "Not connected");

      aiState.textContent = "Offline";
      feedMessage.textContent = error.message;

      connectBtn.disabled = false;
      connectBtn.textContent = "Connect";
    });
}

function startPolling() {
  if (poller) {
    clearInterval(poller);
  }

  const update = () => {
    if (!currentIp) return;

    fetch(`/api/detections?ip=${encodeURIComponent(currentIp)}`)
      .then(response => response.json())
      .then(data => {
        const items = data.objects || [];

        objectCount.textContent = items.length;
        aiState.textContent =
          data.ai_enabled ? "Active" : "Off";

        if (!items.length) {
          detectionList.innerHTML =
            '<div class="empty-state">No objects detected in the latest frame.</div>';
          return;
        }

        detectionList.innerHTML = items.map(item =>
          `<div class="detection-item">
            <b>${escapeHtml(item.name)}</b>
            <span class="confidence">
              ${Math.round(item.confidence * 100)}% confidence
            </span>
          </div>`
        ).join("");
      })
      .catch(() => {});
  };

  update();
  poller = setInterval(update, 1200);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, character => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;"
  })[character]);
}

connectBtn.addEventListener("click", connectCamera);

ipInput.addEventListener("keydown", event => {
  if (event.key === "Enter") {
    connectCamera();
  }
});

aiToggle.addEventListener("change", () => {
  if (currentIp) {
    connectCamera();
  }
});

window.addEventListener("beforeunload", () => {
  if (poller) {
    clearInterval(poller);
  }
});
