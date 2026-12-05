import { parseSnapshot, compare } from './core.mjs';
import { barWidth, gapsBeyond } from './fidelity.mjs';

const STATES = {
  AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas', CA: 'California', CO: 'Colorado',
  CT: 'Connecticut', DE: 'Delaware', DC: 'Washington, D.C.', FL: 'Florida', GA: 'Georgia',
  HI: 'Hawaii', ID: 'Idaho', IL: 'Illinois', IN: 'Indiana', IA: 'Iowa', KS: 'Kansas',
  KY: 'Kentucky', LA: 'Louisiana', ME: 'Maine', MD: 'Maryland', MA: 'Massachusetts',
  MI: 'Michigan', MN: 'Minnesota', MS: 'Mississippi', MO: 'Missouri', MT: 'Montana',
  NE: 'Nebraska', NV: 'Nevada', NH: 'New Hampshire', NJ: 'New Jersey', NM: 'New Mexico',
  NY: 'New York', NC: 'North Carolina', ND: 'North Dakota', OH: 'Ohio', OK: 'Oklahoma',
  OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina', SD: 'South Dakota',
  TN: 'Tennessee', TX: 'Texas', UT: 'Utah', VT: 'Vermont', VA: 'Virginia', WA: 'Washington',
  WV: 'West Virginia', WI: 'Wisconsin', WY: 'Wyoming',
};

const form = document.querySelector('#controls');
const body = document.querySelector('#rows');
const status = document.querySelector('#status');
const fidelityForm = document.querySelector('#fidelity-controls');
const fidelityBody = document.querySelector('#fidelity-rows');
const fidelityStatus = document.querySelector('#fidelity-status');
const headline = document.querySelector('#headline');
const finding = document.querySelector('#finding');
const stats = document.querySelector('#stats');
const integers = new Intl.NumberFormat('en-US');
let snapshots;
let fidelity;

function area(code) {
  return STATES[code] || code;
}

function addCell(row, value, extra, header = false) {
  const cell = document.createElement(header ? 'th' : 'td');
  if (header) cell.scope = 'row';
  cell.textContent = value;
  if (extra) cell.append(extra);
  row.append(cell);
  return cell;
}

function share(row, item) {
  if (!item || !item.denominator) return addCell(row, 'Unavailable');
  const raw = document.createElement('span');
  raw.className = 'raw';
  raw.textContent = integers.format(item.numerator) + ' / ' + integers.format(item.denominator);
  addCell(row, (100 * Number(item.numerator) / Number(item.denominator)).toFixed(2) + '%', raw);
}

function renderEnrollment() {
  if (!snapshots) return;
  if (!form.checkValidity()) {
    body.replaceChildren();
    status.textContent = 'Enter a tolerance from 0 to 100, with at most two decimal places.';
    return;
  }
  const fields = form.elements;
  const tolerance = Math.round(Number(fields.tolerance.value) * 100);
  const all = compare(snapshots, fields.before.value, fields.after.value, tolerance);
  const failures = all.filter(row => row.decision === 'Breach').length;
  const unavailable = all.filter(row => row.decision === 'Unavailable' || row.decision === 'Missing group').length;
  const visible = fields.breaches.checked ? all.filter(row => row.decision === 'Breach') : all;
  status.textContent = failures + ' of ' + all.length + ' areas breach the contract. '
    + unavailable + ' missing or unavailable. ' + visible.length + ' shown.';
  const out = document.createDocumentFragment();
  for (const group of visible) {
    const row = document.createElement('tr');
    addCell(row, area(group.state), null, true);
    share(row, group.reference);
    share(row, group.candidate);
    addCell(row, group.deltaPoints === undefined ? 'Unavailable' :
      ((group.deltaPoints > 0 ? '+' : '') + group.deltaPoints.toFixed(2)));
    const decision = document.createElement('span');
    decision.className = 'decision';
    decision.dataset.kind = group.decision;
    decision.textContent = group.decision;
    addCell(row, '', decision);
    out.append(row);
  }
  if (!visible.length) {
    const empty = document.createElement('tr');
    addCell(empty, 'No areas match the current filter.');
    empty.firstChild.colSpan = 5;
    out.append(empty);
  }
  body.replaceChildren(out);
}

function stat(label, value) {
  const item = document.createElement('div');
  const number = document.createElement('strong');
  number.textContent = value;
  const caption = document.createElement('span');
  caption.textContent = label;
  item.append(number, caption);
  return item;
}

function bars(row) {
  const wrap = document.createElement('div');
  wrap.className = 'bars';
  for (const [kind, prevalence] of [['cms', row.cms_prevalence], ['synthea', row.synthea_prevalence]]) {
    const track = document.createElement('div');
    track.className = 'track';
    const fill = document.createElement('span');
    fill.className = kind;
    fill.style.width = barWidth(prevalence).toFixed(2) + '%';
    track.append(fill);
    wrap.append(track);
  }
  return wrap;
}

function renderFidelity() {
  if (!fidelity) return;
  const threshold = Number(fidelityForm.elements.gap.value);
  if (!fidelityForm.checkValidity() || !Number.isFinite(threshold)) {
    fidelityStatus.textContent = 'Enter a gap threshold from 0 to 100 percentage points.';
    return;
  }
  const beyond = gapsBeyond(fidelity.conditions, threshold);
  headline.textContent = fidelity.summary.headline;
  finding.textContent = fidelity.summary.finding;
  stats.replaceChildren(
    stat('Synthea cohort', integers.format(fidelity.cohort.patients)),
    stat('Mean absolute gap', fidelity.summary.mean_absolute_error_pp_display + ' pp'),
    stat('Correlation', fidelity.summary.pearson_r_display),
    stat('Wider than ' + threshold + ' pp', beyond.length + ' of ' + fidelity.conditions.length),
  );
  fidelityStatus.textContent = beyond.length + ' of ' + fidelity.conditions.length
    + ' conditions differ by more than ' + threshold + ' percentage points. '
    + 'Sampling error is the binomial standard error of the Synthea share. CMS rates are treated as fixed.';
  const out = document.createDocumentFragment();
  for (const row of fidelity.conditions) {
    const tr = document.createElement('tr');
    if (Number(row.absolute_error_pp) > threshold) tr.dataset.beyond = 'true';
    addCell(tr, row.condition, null, true);
    addCell(tr, row.cms_prevalence_display);
    const raw = document.createElement('span');
    raw.className = 'raw';
    raw.textContent = integers.format(row.synthea_patients) + ' / ' + integers.format(fidelity.cohort.patients);
    addCell(tr, row.synthea_prevalence_display, raw);
    const gap = addCell(tr, row.signed_error_pp_display);
    gap.className = 'num';
    const visual = document.createElement('td');
    visual.append(bars(row));
    tr.append(visual);
    out.append(tr);
  }
  fidelityBody.replaceChildren(out);
}

form.addEventListener('submit', event => event.preventDefault());
form.addEventListener('input', renderEnrollment);
fidelityForm.addEventListener('submit', event => event.preventDefault());
fidelityForm.addEventListener('input', renderFidelity);

try {
  const response = await fetch('./data/fidelity.json');
  if (!response.ok) throw Error('Fidelity report missing');
  fidelity = await response.json();
  renderFidelity();
} catch (error) {
  headline.textContent = 'The measured comparison did not load.';
  finding.textContent = 'The fidelity report is missing from this copy of the demo.';
  fidelityStatus.textContent = 'Reload the page or open the report from the repository.';
}

try {
  const response = await fetch('./data/cms-state-enrollment.csv');
  if (!response.ok) throw Error('Data request failed');
  snapshots = parseSnapshot(await response.text());
  renderEnrollment();
} catch (error) {
  status.textContent = 'Enrollment data could not be validated. Please reload or download the original CMS data.';
}
