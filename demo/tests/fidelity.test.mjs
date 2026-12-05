import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { barWidth, gapsBeyond } from '../fidelity.mjs';

const report = JSON.parse(readFileSync(new URL('../data/fidelity.json', import.meta.url), 'utf8'));

test('a threshold keeps only gaps strictly wider than it', () => {
  const rows = [
    { condition: 'A', absolute_error_pp: '5.00' },
    { condition: 'B', absolute_error_pp: '5.01' },
    { condition: 'C', absolute_error_pp: '0.10' },
  ];
  assert.deepEqual(gapsBeyond(rows, 5).map(row => row.condition), ['B']);
  assert.equal(barWidth('0.6018').toFixed(2), '60.18');
  assert.equal(barWidth('1.4'), 100);
  assert.throws(() => gapsBeyond(rows, -1), /Threshold/);
});

test('published report has 21 CMS conditions and a reproducible headline', () => {
  assert.equal(report.conditions.length, 21);
  assert.equal(report.cohort.state, 'Massachusetts');
  assert.equal(report.cohort.seed, 16);
  assert.ok(report.cohort.patients > 100);
  assert.equal(report.summary.headline.includes(report.summary.largest_gap.condition), true);
  assert.equal(report.summary.finding.includes(report.summary.mean_absolute_error_pp_display), true);
  const page = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  assert.equal(page.includes(report.summary.headline), true);
  const widths = report.conditions.map(row => barWidth(row.synthea_prevalence));
  assert.ok(widths.every(width => width >= 0 && width <= 100));
});
