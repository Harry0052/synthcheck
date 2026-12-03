import { parseSnapshot, compare } from './core.mjs';

const form = document.querySelector('#controls');
const body = document.querySelector('#rows');
const status = document.querySelector('#status');
const integers = new Intl.NumberFormat('en-US');
let snapshots;

function area(code) {
  // Intl.DisplayNames only covers countries; state names below are not folded into that namespace.
  return code === 'DC' ? 'Washington, D.C.' : code;
}

function addCell(row, value, extra, header = false) {
  const cell = document.createElement(header ? 'th' : 'td');
  if (header) cell.scope = 'row';
  cell.textContent = value;
  if (extra) cell.append(extra);
  row.append(cell);
}

function share(row, item) {
  if (!item || !item.denominator) return addCell(row, 'Unavailable');
  const raw = document.createElement('span');
  raw.className = 'raw';
  raw.textContent = integers.format(item.numerator) + ' / ' + integers.format(item.denominator);
  addCell(row, (100 * Number(item.numerator) / Number(item.denominator)).toFixed(2) + '%', raw);
}

function render() {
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

form.addEventListener('submit', event => event.preventDefault());
form.addEventListener('input', render);
try {
  const response = await fetch('./data/cms-state-enrollment.csv');
  if (!response.ok) throw Error('Data request failed');
  snapshots = parseSnapshot(await response.text());
  render();
} catch (error) {
  status.textContent = 'Enrollment data could not be validated. Please reload or download the original CMS data.';
}
