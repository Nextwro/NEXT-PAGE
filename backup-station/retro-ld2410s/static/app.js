/* NEXTpage RETRO-OS V3: English dashboard, LD2410S distance proxy. */
const el = (id) => document.getElementById(id);
const showDistance = (x) => Number.isFinite(x) ? x.toFixed(2) + ' m' : '--';
function refreshClock() {
  el('clock').textContent = new Date().toLocaleTimeString('en-GB', {hour12: false});
}
refreshClock(); setInterval(refreshClock, 1000);
el('themeToggle').addEventListener('click', () => {
  document.body.classList.toggle('amber');
  el('themeName').textContent = document.body.classList.contains('amber') ? 'AMBER' : 'GREEN';
});

const conditions = {
  low: 'RELAXED READING',
  moderate: 'RESTLESS READING',
  high: 'POSSIBLE LOW FOCUS',
  calibrating: 'CALIBRATING',
  no_presence: 'NO PRESENCE',
  unavailable: 'DISTANCE UNAVAILABLE'
};
function renderOffline(reason) {
  el('conn').textContent = 'SENSOR OFFLINE';
  el('conn').className = 'status offline';
  el('presenceLine').textContent = 'HUMAN PRESENCE: --';
  el('heroIcon').textContent = '?';
  el('heroTitle').textContent = 'WAITING FOR SENSOR';
  el('heroSubtitle').textContent = 'CHECK UART, POWER AND SENSOR PROCESS';
  el('distance').textContent = '--';
  el('presence').textContent = '--';
  el('movementScore').textContent = '--';
  el('movementCategory').textContent = 'NO LIVE ASSESSMENT';
  el('frameFormat').textContent = '--';
  el('statusCode').textContent = '--';
  el('consoleStatus').textContent = reason || 'WAITING';
  el('progressBar').style.width = '0%';
}
async function updateDashboard() {
  try {
    const response = await fetch('/api/state', {cache: 'no-store'});
    if (!response.ok) throw new Error('HTTP ' + response.status);
    const d = await response.json();
    const online = d.online === true;
    const demo = d.mode === 'demo';
    el('mode').textContent = demo ? '⚠ SIMULATION' : 'REAL SENSOR';
    el('mode').className = 'mode ' + (demo ? 'demo' : '');
    if (!online) {
      renderOffline((d.connection_status || 'waiting').toUpperCase());
      el('lastSeen').textContent = d.timestamp ? new Date(d.timestamp).toLocaleTimeString('en-GB',{hour12:false}) : '--';
      return;
    }
    const presence = d.presence_detected === true;
    const category = d.reading_mode_estimate || (presence ? 'calibrating' : 'no_presence');
    const headline = conditions[category] || 'WAITING FOR SENSOR';
    el('conn').textContent = 'RADAR ONLINE';
    el('conn').className = 'status online';
    el('presenceLine').textContent = 'HUMAN PRESENCE: ' + (presence ? 'DETECTED' : 'NOT DETECTED');
    el('heroIcon').textContent = presence ? '█' : '·';
    el('heroTitle').textContent = headline;
    el('heroSubtitle').textContent = !presence ? 'READING AREA CLEAR — MONITORING' :
      category === 'calibrating' ? 'COLLECTING DISTANCE HISTORY · ABOUT 15 SECONDS' :
      category === 'unavailable' ? 'WAITING FOR A VALID DISTANCE READING' :
      'DISTANCE-CHANGE HEURISTIC · NOT A VERIFIED FOCUS MEASUREMENT';
    el('distance').textContent = showDistance(d.distance_m);
    el('presence').textContent = presence ? 'DETECTED' : 'CLEAR';
    el('movementScore').textContent = Number.isFinite(d.movement_estimate_score) ? d.movement_estimate_score : '--';
    el('movementCategory').textContent = category === 'calibrating' ? 'CALIBRATING · ' + (d.assessment_samples || 0) + ' SAMPLES' : 'DISTANCE PROXY · NOT A FOCUS %';
    el('statusCode').textContent = Number.isInteger(d.target_state_code) ? d.target_state_code : '--';
    el('frameFormat').textContent = d.report_format ? d.report_format.toUpperCase() : '--';
    const score = Number.isFinite(d.movement_estimate_score) ? Math.min(100, Math.max(0, d.movement_estimate_score)) : 0;
    el('progressBar').style.width = presence ? Math.max(score, 5) + '%' : '0%';
    el('consoleStatus').textContent = demo ? 'SIMULATED DATA' : 'LIVE UART DATA';
    el('lastSeen').textContent = d.timestamp ? new Date(d.timestamp).toLocaleTimeString('en-GB',{hour12:false}) : '--';
    el('port').textContent = d.port || '--';
    el('baud').textContent = d.baud_rate || 115200;
  } catch (err) {
    renderOffline('FASTAPI ERROR: ' + err.message);
  }
}
updateDashboard(); setInterval(updateDashboard, 800);
