// Dark Matter Map Setup
const map = L.map("map", { zoomControl: false }).setView(
  [23.4123, 85.4399],
  13,
);
L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
  maxZoom: 20,
}).addTo(map);
L.control.zoom({ position: "bottomright" }).addTo(map);

let heatLayer = null;
const markers = {};

async function fetchReports() {
  try {
    const res = await fetch("/api/reports");
    const reports = await res.json();
    const list = document.getElementById("signal-list");
    list.innerHTML = ""; // Clear current list
    let crit = 0;

    // 1. Heatmap Data Update
    const heatData = reports.map((r) => [r.lat, r.lon, r.severity_score / 100]);
    if (heatLayer) map.removeLayer(heatLayer);
    if (window.L && L.heatLayer)
      heatLayer = L.heatLayer(heatData, {
        radius: 25,
        gradient: { 0.4: "blue", 0.8: "orange", 1.0: "red" },
      }).addTo(map);

    reports.forEach((r) => {
      if (r.status === "Resolved") return;
      if (r.urgency === "CRITICAL") crit++;

      // 2. Media Handling
      let media = "";
      if (r.media_url) {
        media =
          r.media_url.endsWith(".webm") || r.media_url.endsWith(".mp4")
            ? `<div style="margin-top:10px;border:1px solid #333;border-radius:4px;overflow:hidden;"><video src="${r.media_url}" controls style="width:100%;display:block;"></video></div>`
            : `<div style="margin-top:10px;"><img src="${r.media_url}" style="width:100%;border-radius:4px;border:1px solid #333;"></div>`;
      }

      // 3. SEVERITY SCORE VISUALIZER (NEW FEATURE)
      // Color logic: Red for high scores, Green for low
      let color =
        r.severity_score > 80
          ? "#ff2a2a"
          : r.severity_score > 50
            ? "#ff9f1c"
            : "#28a745";

      // We use inline styles here to ensure NO global CSS files are touched
      const scoreBar = `
                <div style="margin-top: 10px; margin-bottom: 5px;">
                    <div style="display:flex; justify-content:space-between; font-size:0.75rem; color:#aaa; margin-bottom:2px; font-family:'Rajdhani', sans-serif;">
                        <span>THREAT SCORE</span> 
                        <span style="color:${color}; font-weight:bold;">${r.severity_score}/100</span>
                    </div>
                    <div style="background:rgba(255,255,255,0.1); height:6px; width:100%; border-radius:3px; overflow:hidden;">
                        <div style="background:${color}; height:100%; width:${r.severity_score}%; box-shadow: 0 0 10px ${color}; transition: width 0.5s;"></div>
                    </div>
                </div>
            `;

      // 4. Badges
      let clusterBadge =
        r.report_count > 1
          ? '<span class="badge" style="background:#6f42c1;color:white;margin-left:5px;">👥 CLUSTER</span>'
          : "";
      let teamBadge = `<span class="badge" style="background:#333;color:white;border:1px solid #555;">${r.team}</span>`;

      // 5. Construct Card HTML
      const card = document.createElement("div");
      card.className = `card ${r.urgency}`;
      // Injecting scoreBar into the card body
      card.innerHTML = `
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:5px;">
                    <h3 style="color:${color};margin:0;">${r.urgency}</h3>
                    <small style="color:#666;">${r.timestamp}</small>
                </div>
                
                <div style="margin-bottom:8px;">${teamBadge}${clusterBadge}</div>
                
                ${scoreBar} 
                
                <p style="color:#ccc; font-style:italic;">"${r.message}"</p>
                ${media}
                
                <div style="margin-top:12px;display:flex;justify-content:space-between;">
                    <small style="color:#555;">${r.lat.toFixed(4)}, ${r.lon.toFixed(4)}</small> 
                    <button onclick="map.flyTo([${r.lat},${r.lon}],16,{animate:true,duration:1.5})" class="locate-btn">LOCATE</button>
                </div>
            `;
      list.appendChild(card);

      // 6. Map Markers (with Score in Popup)
      const key = `${r.lat}-${r.lon}`;
      if (!markers[key]) {
        const m = L.circleMarker([r.lat, r.lon], {
          color: color,
          fillColor: color,
          fillOpacity: 0.6,
          radius: 8 + r.report_count * 3,
        }).addTo(map);
        m.bindPopup(
          `<div style="color:black"><b>${r.team}</b><br>Severity: ${r.severity_score}%<br>${r.message}</div>`,
        );
        markers[key] = m;
      } else {
        markers[key].setRadius(8 + r.report_count * 3);
      }
    });

    document.getElementById("critical-badge").innerText = `${crit} CRITICAL`;
    document.getElementById("total-count").innerText = reports.length;
  } catch (e) {
    console.error(e);
  }
}

async function triggerScrape() {
  await fetch("/api/scan_social", { method: "POST" });
  fetchReports();
}

setInterval(fetchReports, 4000);
fetchReports();