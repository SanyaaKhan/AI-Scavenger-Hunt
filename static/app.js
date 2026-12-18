const homePanel = document.querySelector("#homePanel");
const setupPanel = document.querySelector("#setupPanel");
const gamePanel = document.querySelector("#gamePanel");
const rankingPanel = document.querySelector("#rankingPanel");
const setupForm = document.querySelector("#setupForm");
const enterHuntButton = document.querySelector("#enterHuntButton");
const settingsButton = document.querySelector("#settingsButton");
const settingsMenu = document.querySelector("#settingsMenu");
const closeSettingsButton = document.querySelector("#closeSettingsButton");
const soundToggle = document.querySelector("#soundToggle");
const playerCountStep = document.querySelector("#playerCountStep");
const playerNamesStep = document.querySelector("#playerNamesStep");
const environmentStep = document.querySelector("#environmentStep");
const playerCountSelect = document.querySelector("#playerCountSelect");
const playerCountNextButton = document.querySelector("#playerCountNextButton");
const namesNextButton = document.querySelector("#namesNextButton");
const playerNameFields = document.querySelector("#playerNameFields");
const environmentSelect = document.querySelector("#environmentSelect");
const playerLabel = document.querySelector("#playerLabel");
const roundLabel = document.querySelector("#roundLabel");
const scoreValue = document.querySelector("#scoreValue");
const timerValue = document.querySelector("#timerValue");
const riddleText = document.querySelector("#riddleText");
const detectionText = document.querySelector("#detectionText");
const messageText = document.querySelector("#messageText");
const roundFeedback = document.querySelector("#roundFeedback");
const exitGameButton = document.querySelector("#exitGameButton");
const playAgainButton = document.querySelector("#playAgainButton");
const rankingList = document.querySelector("#rankingList");
const webcam = document.querySelector("#webcam");
const canvas = document.querySelector("#captureCanvas");
const cameraOverlay = document.querySelector("#cameraOverlay");

const QUESTIONS_PER_PLAYER = 3;
const DETECTION_INTERVAL_MS = 260;
const DETECTION_CAPTURE_WIDTH = 320;

let players = [];
let environmentId = "home";
let currentPlayerIndex = -1;
let session = null;
let currentRound = null;
let stream = null;
let timerHandle = null;
let detectionHandle = null;
let autoNextHandle = null;
let detectionInFlight = false;
let detectionRunId = 0;
let roundEnding = false;
let timeoutRevealed = false;
let audioContext = null;
let masterGain = null;
let compressor = null;
let smoothedDetections = new Map();

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  return response.json();
}

async function loadInitialData() {
  const environmentData = await api("/api/environments");
  environmentSelect.innerHTML = environmentData.environments
    .map((item) => `<option value="${item.id}">${item.name}</option>`)
    .join("");
}

function getAudioContext() {
  if (!soundToggle.checked) return null;
  const AudioContextClass = window.AudioContext || window.webkitAudioContext;
  if (!AudioContextClass) return null;
  if (!audioContext) audioContext = new AudioContextClass();
  if (!masterGain) {
    compressor = audioContext.createDynamicsCompressor();
    masterGain = audioContext.createGain();
    masterGain.gain.setValueAtTime(0.72, audioContext.currentTime);
    compressor.connect(masterGain);
    masterGain.connect(audioContext.destination);
  }
  if (audioContext.state === "suspended") audioContext.resume();
  return audioContext;
}

function connectToMaster(node) {
  const context = getAudioContext();
  if (!context) return;
  node.connect(compressor || context.destination);
}

function playTone(frequency, startTime, duration, type = "sine", volume = 0.05) {
  const context = getAudioContext();
  if (!context) return;
  const oscillator = context.createOscillator();
  const gain = context.createGain();
  oscillator.type = type;
  oscillator.frequency.setValueAtTime(frequency, startTime);
  gain.gain.setValueAtTime(0.0001, startTime);
  gain.gain.exponentialRampToValueAtTime(volume, startTime + 0.015);
  gain.gain.exponentialRampToValueAtTime(0.0001, startTime + duration);
  oscillator.connect(gain);
  connectToMaster(gain);
  oscillator.start(startTime);
  oscillator.stop(startTime + duration + 0.04);
}

function playSuccessSound() {
  const context = getAudioContext();
  if (!context) return;
  const now = context.currentTime;
  playTone(659.25, now, 0.2, "sine", 0.06);
  playTone(880, now + 0.12, 0.24, "triangle", 0.055);
  playTone(1174.66, now + 0.28, 0.28, "sine", 0.052);
}

function playFailureSound() {
  const context = getAudioContext();
  if (!context) return;
  const now = context.currentTime;
  playTone(220, now, 0.22, "sawtooth", 0.055);
  playTone(164.81, now + 0.2, 0.28, "triangle", 0.05);
  playTone(110, now + 0.46, 0.34, "sine", 0.045);
}

function showRoundMessage(text, type = "neutral") {
  messageText.classList.remove("is-danger", "is-success", "is-animated");
  if (type === "danger") messageText.classList.add("is-danger");
  if (type === "success") messageText.classList.add("is-success");
  messageText.textContent = text;
  requestAnimationFrame(() => messageText.classList.add("is-animated"));
}

function showFeedback(text, type = "neutral") {
  roundFeedback.classList.remove("hidden", "is-danger", "is-success", "is-animated");
  if (type === "danger") roundFeedback.classList.add("is-danger");
  if (type === "success") roundFeedback.classList.add("is-success");
  roundFeedback.textContent = text;
  requestAnimationFrame(() => roundFeedback.classList.add("is-animated"));
}

function hideFeedback() {
  roundFeedback.classList.add("hidden");
  roundFeedback.textContent = "";
}

async function startCamera() {
  if (stream) return;
  stream = await navigator.mediaDevices.getUserMedia({
    video: { width: { ideal: 960 }, height: { ideal: 720 }, facingMode: "user" },
    audio: false,
  });
  webcam.srcObject = stream;
  cameraOverlay.textContent = "Bring the riddle object into frame";
}

function stopCamera() {
  if (!stream) return;
  stream.getTracks().forEach((track) => track.stop());
  stream = null;
  webcam.srcObject = null;
}

function buildPlayerNameFields() {
  const count = Number(playerCountSelect.value);
  playerNameFields.innerHTML = Array.from({ length: count }, (_, index) => `
    <label>
      Player ${index + 1} name
      <input class="player-name-input" type="text" maxlength="40" placeholder="Enter player ${index + 1} name" required />
    </label>
  `).join("");
}

settingsButton.addEventListener("click", () => settingsMenu.classList.toggle("hidden"));
closeSettingsButton.addEventListener("click", () => settingsMenu.classList.add("hidden"));

enterHuntButton.addEventListener("click", () => {
  getAudioContext();
  homePanel.classList.add("hidden");
  setupPanel.classList.remove("hidden");
});

playerCountNextButton.addEventListener("click", () => {
  buildPlayerNameFields();
  playerCountStep.classList.add("hidden");
  playerNamesStep.classList.remove("hidden");
  playerNameFields.querySelector("input").focus();
});

namesNextButton.addEventListener("click", () => {
  const inputs = [...playerNameFields.querySelectorAll("input")];
  if (inputs.some((input) => !input.reportValidity())) return;
  players = inputs.map((input, index) => ({
    name: input.value.trim() || `Player ${index + 1}`,
    session: null,
    score: 0,
    roundsPlayed: 0,
    totalTime: 0,
  }));
  playerNamesStep.classList.add("hidden");
  environmentStep.classList.remove("hidden");
});

setupForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  environmentId = environmentSelect.value;
  await createSessions();
  setupPanel.classList.add("hidden");
  gamePanel.classList.remove("hidden");
  await startCamera();
  await startNextTurn();
});

exitGameButton.addEventListener("click", () => {
  clearRoundLoops();
  stopCamera();
  showRankings();
});

playAgainButton.addEventListener("click", () => window.location.reload());

async function createSessions() {
  for (const player of players) {
    player.session = await api("/api/game/start", {
      method: "POST",
      body: JSON.stringify({ player_name: player.name, environment: environmentId }),
    });
  }
}

async function startNextTurn() {
  clearRoundLoops();
  hideFeedback();
  roundEnding = false;
  timeoutRevealed = false;
  smoothedDetections = new Map();

  const nextIndex = findNextPlayerIndex();
  if (nextIndex === -1) {
    showRankings();
    return;
  }

  currentPlayerIndex = nextIndex;
  const player = players[currentPlayerIndex];
  session = player.session;
  detectionText.textContent = "Waiting...";
  showRoundMessage("Generating a new riddle...");

  const data = await api("/api/round/next", {
    method: "POST",
    body: JSON.stringify({ session_id: session.id }),
  });

  session = data.session;
  player.session = data.session;
  currentRound = data.round;
  playerLabel.textContent = player.name;
  roundLabel.textContent = `Question ${player.roundsPlayed + 1} of ${QUESTIONS_PER_PLAYER}`;
  scoreValue.textContent = player.score;
  riddleText.textContent = currentRound.riddle;
  showRoundMessage("Timer started. Show the object when you solve the riddle.");
  startTimer();
  startDetectionLoop();
}

function findNextPlayerIndex() {
  for (let offset = 1; offset <= players.length; offset += 1) {
    const index = (currentPlayerIndex + offset + players.length) % players.length;
    if (players[index].roundsPlayed < QUESTIONS_PER_PLAYER) return index;
  }
  return -1;
}

function clearRoundLoops() {
  window.clearInterval(timerHandle);
  window.clearInterval(detectionHandle);
  window.clearTimeout(autoNextHandle);
  timerHandle = null;
  detectionHandle = null;
  autoNextHandle = null;
  detectionInFlight = false;
  detectionRunId += 1;
}

function startTimer() {
  updateTimer();
  timerHandle = window.setInterval(() => {
    const remaining = updateTimer();
    if (remaining <= 0) {
      clearRoundLoops();
      revealAnswerAfterTimeout();
    }
  }, 250);
}

function updateTimer() {
  if (!currentRound) return 0;
  const remaining = Math.max(0, Math.ceil(currentRound.expires_at - Date.now() / 1000));
  timerValue.textContent = String(remaining);
  timerValue.classList.toggle("is-danger", remaining <= 8);
  return remaining;
}

function startDetectionLoop() {
  const runId = detectionRunId;
  detectionHandle = window.setInterval(async () => {
    if (!currentRound || !stream || roundEnding || detectionInFlight || runId !== detectionRunId) return;
    try {
      detectionInFlight = true;
      await submitFrame(runId, currentRound.id);
    } catch (error) {
      if (!roundEnding) showRoundMessage(`Detection error: ${error.message}`, "danger");
    } finally {
      detectionInFlight = false;
    }
  }, DETECTION_INTERVAL_MS);
}

async function submitFrame(runId, roundId) {
  if (!webcam.videoWidth || !webcam.videoHeight) return;
  const context = canvas.getContext("2d");
  canvas.width = DETECTION_CAPTURE_WIDTH;
  canvas.height = Math.round((webcam.videoHeight / webcam.videoWidth) * DETECTION_CAPTURE_WIDTH);
  context.translate(canvas.width, 0);
  context.scale(-1, 1);
  context.drawImage(webcam, 0, 0, canvas.width, canvas.height);
  context.setTransform(1, 0, 0, 1, 0, 0);

  const data = await api("/api/detect", {
    method: "POST",
    body: JSON.stringify({
      session_id: session.id,
      round_id: roundId,
      image_data: canvas.toDataURL("image/jpeg", 0.72),
    }),
  });

  if (runId !== detectionRunId || !currentRound || currentRound.id !== roundId || roundEnding) return;
  detectionText.textContent = formatDetections(data.detections);
  showRoundMessage(data.message);
  if (data.matched) handleCorrectRound();
}

function handleCorrectRound() {
  if (roundEnding) return;
  roundEnding = true;
  clearRoundLoops();
  const player = players[currentPlayerIndex];
  const elapsed = Math.max(1, Math.round(Date.now() / 1000 - currentRound.started_at));
  player.score += 1;
  player.roundsPlayed += 1;
  player.totalTime += elapsed;
  scoreValue.textContent = player.score;
  playSuccessSound();
  showFeedback("Correct! You guessed it right!", "success");
  showRoundMessage("Correct! You guessed it right!", "success");
  autoNextHandle = window.setTimeout(() => {
    showFeedback("Moving to next round...", "success");
    autoNextHandle = window.setTimeout(startNextTurn, 1200);
  }, 1400);
}

async function revealAnswerAfterTimeout() {
  if (!currentRound || timeoutRevealed) return;
  timeoutRevealed = true;
  roundEnding = true;
  const player = players[currentPlayerIndex];
  player.roundsPlayed += 1;
  player.totalTime += 45;
  playFailureSound();

  try {
    const data = await api("/api/round/timeout", {
      method: "POST",
      body: JSON.stringify({ session_id: session.id, round_id: currentRound.id }),
    });
    showFeedback(`You lost! Timer is up and you guessed it wrong. Correct answer: ${data.answer}.`, "danger");
    showRoundMessage(`You lost! Timer is up and you guessed it wrong. Correct answer: ${data.answer}.`, "danger");
    detectionText.textContent = `Answer: ${data.answer}`;
  } catch {
    showFeedback("You lost! Timer is up and you guessed it wrong.", "danger");
  }

  autoNextHandle = window.setTimeout(() => {
    showFeedback("Moving to next round...", "danger");
    autoNextHandle = window.setTimeout(startNextTurn, 1400);
  }, 2600);
}

function formatDetections(detections) {
  if (!detections.length) return "No object detected yet";
  const activeLabels = new Set(detections.map((item) => item.label));
  for (const label of smoothedDetections.keys()) {
    if (!activeLabels.has(label)) smoothedDetections.delete(label);
  }
  return detections.map((item) => {
    const previous = smoothedDetections.get(item.label) ?? item.confidence;
    const confidence = previous * 0.55 + item.confidence * 0.45;
    smoothedDetections.set(item.label, confidence);
    return `${item.label} ${Math.round(confidence * 100)}%`;
  }).join(", ");
}

function showRankings() {
  clearRoundLoops();
  stopCamera();
  gamePanel.classList.add("hidden");
  rankingPanel.classList.remove("hidden");
  const ranked = [...players].sort((a, b) => b.score - a.score || a.totalTime - b.totalTime);
  rankingList.innerHTML = ranked.map((player, index) => `
    <li>
      <span>${index + 1}. ${player.name}</span>
      <strong>${player.score}/${QUESTIONS_PER_PLAYER} - ${player.totalTime}s</strong>
    </li>
  `).join("");
}

loadInitialData().catch((error) => {
  console.error(error);
});
