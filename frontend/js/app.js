/**
 * GreenFleetSim – Frontend Application
 * ═══════════════════════════════════════
 * Google Maps / Leaflet route rendering
 * CSV upload + API integration
 * Metric cards with animated updates
 */

const API_BASE = '';

// ═══════════════════════════════════════════════════════════════
// STATE
// ═══════════════════════════════════════════════════════════════
let currentFile = null;
let map = null;
let routeLayer = null;
let markersLayer = null;
// 🔥 Smart Route Intelligence
function getRouteStatus(result) {
    // Example logic (you can later connect to real data)

    const traffic = result.traffic_level || "medium";
    const score = result.sustainability_score || 50;

    if (traffic === "high") {
        return { status: "danger", reason: "Heavy Traffic 🚗" };
    }

    if (score < 40) {
        return { status: "danger", reason: "High Emissions / Risk 🌫️" };
    }

    // Random environmental simulation
    const r = Math.random();
    if (r < 0.2) return { status: "danger", reason: "Flood risk 🌊" };
    if (r < 0.4) return { status: "danger", reason: "Landslide ⛰️" };

    return { status: "safe", reason: "All clear ✅" };
}

// ═══════════════════════════════════════════════════════════════
// TAB SWITCHING
// ═══════════════════════════════════════════════════════════════
function switchTab(tab) {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));

    document.getElementById(`tab-${tab}`).classList.add('active');
    document.getElementById(`content-${tab}`).classList.add('active');
}

// ═══════════════════════════════════════════════════════════════
// FILE UPLOAD
// ═══════════════════════════════════════════════════════════════
function handleFileUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    if (!file.name.endsWith('.csv')) {
        alert('Please upload a CSV file');
        return;
    }

    currentFile = file;
    document.getElementById('file-info').style.display = 'flex';
    document.getElementById('file-name').textContent = `📄 ${file.name} (${formatBytes(file.size)})`;
}

function clearFile() {
    currentFile = null;
    document.getElementById('csv-file').value = '';
    document.getElementById('file-info').style.display = 'none';
}

// Drag & drop
const uploadZone = document.getElementById('upload-zone');
if (uploadZone) {
    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.style.borderColor = '#22c55e';
        uploadZone.style.background = 'rgba(34, 197, 94, 0.08)';
    });
    uploadZone.addEventListener('dragleave', () => {
        uploadZone.style.borderColor = '';
        uploadZone.style.background = '';
    });
    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.style.borderColor = '';
        uploadZone.style.background = '';
        const file = e.dataTransfer.files[0];
        if (file) {
            const dt = new DataTransfer();
            dt.items.add(file);
            document.getElementById('csv-file').files = dt.files;
            handleFileUpload({ target: { files: [file] } });
        }
    });
}

// ═══════════════════════════════════════════════════════════════
// OPTIMIZATION
// ═══════════════════════════════════════════════════════════════
async function runOptimization() {
    const btn = document.getElementById('btn-optimize');
    const activeTab = document.querySelector('.tab-btn.active').id;

    btn.disabled = true;
    showLoading();

    try {
        let result;

        if (activeTab === 'tab-csv') {
            result = await optimizeCSV();
        } else {
            result = await optimizeManual();
        }

        hideLoading();
        displayResults(result);
    } catch (error) {
        hideLoading();
        alert(`Optimization failed: ${error.message}`);
        console.error('Optimization error:', error);
    } finally {
        btn.disabled = false;
    }
}

async function optimizeCSV() {
    if (!currentFile) {
        throw new Error('Please upload a CSV file first');
    }

    const formData = new FormData();
    formData.append('file', currentFile);

    const response = await fetch(`${API_BASE}/api/optimize`, {
        method: 'POST',
        body: formData,
    });

    if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || `Server error: ${response.status}`);
    }

    return await response.json();
}

async function optimizeManual() {
    const citiesText = document.getElementById('cities-input').value.trim();
    if (!citiesText) {
        throw new Error('Please enter at least 2 Indian cities');
    }

    const cities = citiesText.split(',').map(c => c.trim()).filter(c => c.length > 0);
    if (cities.length < 2) {
        throw new Error('Need at least 2 cities for route optimization');
    }

    const vehicleSelect = document.getElementById('vehicle-select').value;
    const useMl = vehicleSelect === 'auto';
    const vehicleType = useMl ? 'Diesel Van' : vehicleSelect;

    const body = {
        cities: cities,
        vehicle_type: vehicleType,
        use_ml_prediction: useMl,
        shipment_weight: parseFloat(document.getElementById('weight-input').value) || 500,
        traffic_level: document.getElementById('traffic-select').value,
    };

    const response = await fetch(`${API_BASE}/api/optimize-manual`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
    });

    if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || `Server error: ${response.status}`);
    }

    return await response.json();
}

// ═══════════════════════════════════════════════════════════════
// LOADING ANIMATION
// ═══════════════════════════════════════════════════════════════
let loadingInterval = null;

function showLoading() {
    const overlay = document.getElementById('loading-overlay');
    overlay.style.display = 'flex';

    const stages = overlay.querySelectorAll('.loading-stage');
    stages.forEach(s => { s.classList.remove('active', 'done'); });
    stages[0].classList.add('active');

    let currentStage = 0;
    loadingInterval = setInterval(() => {
        if (currentStage < stages.length - 1) {
            stages[currentStage].classList.remove('active');
            stages[currentStage].classList.add('done');
            currentStage++;
            stages[currentStage].classList.add('active');
        }
    }, 600);
}

function hideLoading() {
    clearInterval(loadingInterval);
    document.getElementById('loading-overlay').style.display = 'none';
}

// ═══════════════════════════════════════════════════════════════
// DISPLAY RESULTS
// ═══════════════════════════════════════════════════════════════
function displayResults(result) {
    const section = document.getElementById('results-section');
    section.style.display = 'block';
    section.scrollIntoView({ behavior: 'smooth', block: 'start' });

    updateMetrics(result);
    updateRouteList(result);
    updateMap(result);
}

function updateMetrics(r) {
    // Distance
    animateValue('metric-distance', `${formatNumber(r.total_distance_km)} km`);
    document.getElementById('metric-distance-traffic').textContent =
        `Traffic adj: ${formatNumber(r.traffic_adjusted_distance)} km`;

    // Fuel cost (Indian comma system)
    animateValue('metric-fuel', `₹${formatINR(r.fuel_cost_inr)}`);
    document.getElementById('metric-vehicle').textContent =
        `Vehicle: ${r.assigned_vehicle}`;

    // CO₂
    animateValue('metric-co2', `${formatNumber(r.co2_emissions_kg)} kg`);
    const co2PerKm = r.total_distance_km > 0
        ? (r.co2_emissions_kg / r.total_distance_km).toFixed(3)
        : '0';
    document.getElementById('metric-co2-sub').textContent =
        `Per km: ${co2PerKm} kg`;

    // Sustainability score
    animateValue('metric-score', `${r.sustainability_score}/100`);
    const gauge = document.getElementById('gauge-fill');
    setTimeout(() => {
        gauge.style.width = `${r.sustainability_score}%`;
        // Color based on score
        if (r.sustainability_score >= 70) {
            gauge.style.background = 'linear-gradient(90deg, #22c55e, #16a34a)';
        } else if (r.sustainability_score >= 40) {
            gauge.style.background = 'linear-gradient(90deg, #f59e0b, #eab308)';
        } else {
            gauge.style.background = 'linear-gradient(90deg, #ef4444, #f59e0b)';
        }
    }, 300);

    // Time
    const stats = r.optimization_stats || {};
    animateValue('metric-time', `${stats.total_time_seconds || 0}s`);
    document.getElementById('metric-iterations').textContent =
        `Iterations: ${stats.aco_iterations || 0}`;

    // Improvement
    animateValue('metric-improvement', `${stats.local_search_improvement_pct || 0}%`);
    document.getElementById('metric-cities').textContent =
        `Cities: ${stats.cities_count || r.optimized_route.length}`;
}

function updateRouteList(r) {
    const list = document.getElementById('route-list');
    list.innerHTML = '';

    r.optimized_route.forEach((city, i) => {
        const li = document.createElement('li');
        li.style.animationDelay = `${i * 0.05}s`;
        li.textContent = city;
        list.appendChild(li);
    });

    // Summary
    const summary = document.getElementById('route-summary');
    summary.innerHTML = `
        <strong>${r.optimized_route.length}</strong> cities optimized<br>
        <strong>${formatNumber(r.total_distance_km)} km</strong> total distance<br>
        Vehicle: <strong>${r.assigned_vehicle}</strong><br>
        Status: <strong style="color: ${r.status === 'success' ? '#22c55e' : '#f59e0b'}">${r.status}</strong>
    `;
}

// ═══════════════════════════════════════════════════════════════
// MAP (Leaflet / OpenStreetMap)
// ═══════════════════════════════════════════════════════════════
function updateMap(result) {
    const coords = result.route_coordinates;
    if (!coords || coords.length === 0) return;

    // Initialize map if needed
    if (!map) {
        map = L.map('map', {
            zoomControl: true,
            scrollWheelZoom: true,
        });

        L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
            attribution: '&copy; OpenStreetMap & CARTO',
            maxZoom: 18,
        }).addTo(map);
    }

    // Clear previous layers
    if (routeLayer) map.removeLayer(routeLayer);
    if (markersLayer) map.removeLayer(markersLayer);

    markersLayer = L.layerGroup().addTo(map);

    // Add markers
    const latLngs = coords.map((c, i) => {
        const latlng = [c.lat, c.lon];

        const isFirst = i === 0;

        const markerIcon = L.divIcon({
            className: 'custom-marker',
            html: `<div style="
                background: ${isFirst ? '#22c55e' : '#3b82f6'};
                width: ${isFirst ? '20px' : '14px'};
                height: ${isFirst ? '20px' : '14px'};
                border-radius: 50%;
                border: 3px solid white;
                box-shadow: 0 0 12px ${isFirst ? 'rgba(34,197,94,0.6)' : 'rgba(59,130,246,0.5)'};
            "></div>`,
            iconSize: [isFirst ? 20 : 14, isFirst ? 20 : 14],
            iconAnchor: [isFirst ? 10 : 7, isFirst ? 10 : 7],
        });

        const marker = L.marker(latlng, { icon: markerIcon })
            .bindPopup(`${i + 1}. ${c.name}`);

        markersLayer.addLayer(marker);
        return latlng;
    });

    // Close loop
    if (latLngs.length > 1) {
        latLngs.push(latLngs[0]);
    }

    // 🔥 Smart Route Intelligence
    const routeInfo = getRouteStatus(result);
    // Show status on screen
// Remove old status if exists
const old = document.getElementById("route-status");
if (old) old.remove();

const statusDiv = document.createElement("div");
statusDiv.id = "route-status";

statusDiv.innerHTML = `
    <div style="
        position: absolute;
        top: 20px;
        right: 20px;
        background: ${routeInfo.status === "safe" ? "#22c55e" : "#ef4444"};
        color: white;
        padding: 10px 15px;
        border-radius: 8px;
        font-weight: 600;
        z-index: 1000;
    ">
        ${routeInfo.reason}
    </div>
`;

document.body.appendChild(statusDiv);

    // Create route line
    routeLayer = L.polyline([], {
        color: routeInfo.status === "safe" ? "#22c55e" : "#ef4444",
        weight: 3,
        opacity: 0.9,
        dashArray: '10, 5',
    }).addTo(map);

    // Animate drawing
    let pointIndex = 0;
    const animateRoute = () => {
        if (pointIndex < latLngs.length) {
            routeLayer.addLatLng(latLngs[pointIndex]);
            pointIndex++;
            requestAnimationFrame(animateRoute);
        } else {
            routeLayer.setStyle({
                dashArray: null,
                weight: 4,
            });
        }
    };

    // Fit map
    const bounds = L.latLngBounds(latLngs);
    map.fitBounds(bounds, { padding: [50, 50] });

    // Start animation
    setTimeout(animateRoute, 500);
}

// ═══════════════════════════════════════════════════════════════
// UTILITIES
// ═══════════════════════════════════════════════════════════════

/** Format number with commas */
function formatNumber(num) {
    if (num == null) return '0';
    return Number(num).toLocaleString('en-IN', {
        maximumFractionDigits: 1,
    });
}

/** Format INR with Indian comma system (₹1,23,456.78) */
function formatINR(num) {
    if (num == null) return '0';
    const n = Number(num);
    const parts = n.toFixed(2).split('.');
    let intPart = parts[0];
    const decPart = parts[1];

    // Indian numbering: last 3 digits, then groups of 2
    const lastThree = intPart.slice(-3);
    const remaining = intPart.slice(0, -3);

    if (remaining.length > 0) {
        intPart = remaining.replace(/\B(?=(\d{2})+(?!\d))/g, ',') + ',' + lastThree;
    } else {
        intPart = lastThree;
    }

    return `${intPart}.${decPart}`;
}

/** Format bytes to human readable */
function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1048576).toFixed(1)} MB`;
}

/** Animate value change in metric cards */
function animateValue(elementId, newValue) {
    const el = document.getElementById(elementId);
    el.style.opacity = '0';
    el.style.transform = 'translateY(8px)';

    setTimeout(() => {
        el.textContent = newValue;
        el.style.transition = 'all 0.4s cubic-bezier(0.34, 1.56, 0.64, 1)';
        el.style.opacity = '1';
        el.style.transform = 'translateY(0)';
    }, 150);
}

// ═══════════════════════════════════════════════════════════════
// INITIALIZATION
// ═══════════════════════════════════════════════════════════════
document.addEventListener('DOMContentLoaded', () => {
    console.log('🌿 GreenFleetSim Frontend loaded');

    // Pre-fill demo cities
    const citiesInput = document.getElementById('cities-input');
    if (citiesInput && !citiesInput.value) {
        citiesInput.value = 'Mumbai, Delhi, Bangalore, Chennai, Hyderabad, Pune, Jaipur, Kolkata';
    }
});


function getRouteStatus(result) {
    const traffic = result.traffic_level || "medium";
    const distance = result.total_distance || 0;

    if (traffic === "high") {
        return { status: "risky", reason: "Heavy Traffic 🚗" };
    }

    if (distance > 2000) {
        return { status: "risky", reason: "Long Route ⛽" };
    }

    const risks = ["Flood risk 🌊", "Landslide ⛰️", "Weather ⚡", "Safe Route ✅"];
    const pick = risks[Math.floor(Math.random() * risks.length)];

    if (pick !== "Safe Route ✅") {
        return { status: "risky", reason: pick };
    }

    return { status: "safe", reason: "All Clear ✅" };
}