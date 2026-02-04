let userLat = 0,
  userLon = 0,
  recognition,
  isRecording = false,
  selectedFile = null;
let mediaRecorder,
  recordedChunks = [],
  stream;

// Voice Assistant
function speakAdvice(text) {
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = "en-US";
    window.speechSynthesis.speak(u);
  }
}

// Camera
async function openCamera() {
  document.getElementById("camera-container").style.display = "block";
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment" },
      audio: true,
    });
    document.getElementById("live-video").srcObject = stream;
  } catch (err) {
    alert("Camera failed.");
    closeCamera();
  }
}
function startRecording() {
  recordedChunks = [];
  mediaRecorder = new MediaRecorder(stream);
  mediaRecorder.ondataavailable = (e) => {
    if (e.data.size > 0) recordedChunks.push(e.data);
  };
  mediaRecorder.start();
  document.getElementById("cam-record-btn").style.display = "none";
  document.getElementById("cam-stop-btn").style.display = "inline-block";
}
function stopRecording() {
  mediaRecorder.stop();
  mediaRecorder.onstop = () => {
    const blob = new Blob(recordedChunks, { type: "video/webm" });
    selectedFile = new File([blob], "live.webm", { type: "video/webm" });
    closeCamera();
    showPreview(`🎥 Video Ready (${(blob.size / 1024).toFixed(0)} KB)`);
  };
}
function closeCamera() {
  if (stream) stream.getTracks().forEach((t) => t.stop());
  document.getElementById("camera-container").style.display = "none";
  document.getElementById("cam-record-btn").style.display = "inline-block";
  document.getElementById("cam-stop-btn").style.display = "none";
}

// File
function handlePhotoSelect() {
  const f = document.getElementById("photo-input").files[0];
  if (f) {
    selectedFile = f;
    showPreview(`📷 Photo Ready: ${f.name}`);
  }
}
function showPreview(txt) {
  document.getElementById("media-preview").style.display = "block";
  document.getElementById("preview-text").innerHTML = txt;
}
function clearMedia() {
  selectedFile = null;
  document.getElementById("photo-input").value = "";
  document.getElementById("media-preview").style.display = "none";
}

// Speech
if ("webkitSpeechRecognition" in window || "SpeechRecognition" in window) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  recognition = new SR();
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.onresult = (e) => {
    let txt = "";
    for (let i = e.resultIndex; i < e.results.length; ++i)
      if (e.results[i].isFinal) txt += e.results[i][0].transcript;
    const b = document.getElementById("message");
    if (txt) b.value = b.value ? b.value + " " + txt : txt;
  };
  recognition.onstart = () =>
    (document.getElementById("recording-status").style.display = "block");
  recognition.onend = () =>
    (document.getElementById("recording-status").style.display = "none");
}
function toggleRecording() {
  if (recognition) recognition.start();
  else alert("Use Chrome");
}

// GPS
if (navigator.geolocation)
  navigator.geolocation.getCurrentPosition((p) => {
    userLat = p.coords.latitude;
    userLon = p.coords.longitude;
    updateStatus("GPS LOCKED ✅", "#00ff00");
  });
function updateStatus(t, c) {
  const el = document.getElementById("status-box");
  if (el) {
    el.innerHTML = `<i class="fas fa-location-crosshairs loc-icon" style="color:${c}"></i><h3 style="margin:5px 0;font-family:'Rajdhani'">${t}</h3>`;
  }
}

// SMS Fallback
function sendSMS() {
  const msg = document.getElementById("message").value || "EMERGENCY!";
  const text = encodeURIComponent(`SOS! ${msg} LOC: ${userLat},${userLon}`);
  window.open(`sms:112?body=${text}`, "_self");
}

// SOS Logic (Offline Aware)
async function sendSOS() {
  const msg = document.getElementById("message").value;
  const btn = document.getElementById("sos-btn");
  if (!msg && !selectedFile) return alert("Input required.");

  // Offline Check
  if (!navigator.onLine) {
    const q = JSON.parse(localStorage.getItem("sosQueue") || "[]");
    q.push({ msg, lat: userLat, lon: userLon, time: new Date() });
    localStorage.setItem("sosQueue", JSON.stringify(q));
    btn.innerText = "QUEUED (OFFLINE)";
    btn.style.background = "orange";
    return;
  }

  btn.innerText = "UPLOADING...";
  btn.disabled = true;
  const fd = new FormData();
  fd.append("message", msg);
  fd.append("lat", userLat);
  fd.append("lon", userLon);
  if (selectedFile) fd.append("media", selectedFile);

  try {
    const res = await fetch("/api/sos", { method: "POST", body: fd });
    const data = await res.json();

    document.getElementById("status-box").innerHTML = `
            <h3>${data.message}</h3>
            <div style="background:#222;border:1px solid yellow;padding:5px;border-radius:5px;">
                <small style="color:#aaa;">UNIT:</small><br><b style="color:yellow;">${data.team}</b>
            </div>`;

    if (data.tip_title) {
      const tc = document.getElementById("survival-card");
      document.getElementById("tip-title").innerHTML = data.tip_title;
      document.getElementById("tip-body").innerHTML = data.tip_body;
      tc.style.display = "block";
      tc.scrollIntoView({ behavior: "smooth" });

      // Speak Advice
      const clean = data.tip_body.replace(/<[^>]*>/g, ". ");
      speakAdvice(`Alert received. ${data.tip_title}. ${clean}`);
    }

    if (data.id) startTracking(data.id);
    document.getElementById("beacon-btn").classList.remove("hidden");
    btn.innerText = "HELP REQUESTED";
    btn.style.background = "#444";
    clearMedia();
    document.getElementById("message").value = "";
  } catch (e) {
    btn.disabled = false;
    btn.innerText = "RETRY";
    alert("Error");
  }
}

function startTracking(id) {
  const sb = document.getElementById("status-box");
  const interval = setInterval(async () => {
    try {
      const res = await fetch(`/api/check_status/${id}`);
      if (!res.ok) return;
      const d = await res.json();
      if (d.status === "Dispatched")
        sb.innerHTML = `<h3 style="color:orange">🚑 HELP IS COMING</h3><p>Unit: <b>${d.team}</b></p>`;
      else if (d.status === "Resolved") {
        sb.innerHTML = `<h3 style="color:#00ff00">✅ SAFE</h3>`;
        clearInterval(interval);
      }
    } catch (e) {}
  }, 3000);
}

// Beacon
let isPlaying = false,
  ac,
  osc;
document.getElementById("beacon-btn").addEventListener("click", () => {
  const btn = document.getElementById("beacon-btn");
  if (!isPlaying) {
    ac = new (window.AudioContext || window.webkitAudioContext)();
    osc = ac.createOscillator();
    const g = ac.createGain();
    osc.type = "square";
    osc.frequency.setValueAtTime(3000, ac.currentTime);
    osc.connect(g);
    g.connect(ac.destination);
    osc.start();
    isPlaying = true;
    btn.innerText = "⏹ STOP";
  } else {
    osc.stop();
    isPlaying = false;
    btn.innerText = "🔊 ACTIVATE BEACON";
  }
});