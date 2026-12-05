import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {parseSnapshot, compare} from '../core.mjs';

const raw = readFileSync(new URL('../data/cms-state-enrollment.csv', import.meta.url), 'utf8');
const snapshots = parseSnapshot(raw);
const first = '2016-03', middle = '2025-03', last = '2026-03';

test('parses the pinned 50 states plus D.C. across three monthly snapshots', () => {
  assert.equal(snapshots.size, 153);
  assert.equal(snapshots.get('2016-03:CA').numerator, 2374000n);
  assert.equal(snapshots.get('2016-03:CA').denominator, 5759553n);
});

test('real data: distinct periods change tolerance decisions', () => {
  const ca = compare(snapshots, first, last, 500).find(row => row.state === 'CA');
  assert.equal(ca.candidate.numerator, 3697768n);
  assert.equal(ca.candidate.denominator, 7224130n);
  assert.equal(ca.deltaPoints.toFixed(2), '9.97');
  assert.equal(ca.decision, 'Breach');
  assert.equal(compare(snapshots, first, last, 996).find(r => r.state === 'CA').decision, 'Breach');
  assert.equal(compare(snapshots, first, last, 997).find(r => r.state === 'CA').decision, 'Within tolerance');
  const recent = compare(snapshots, middle, last, 500).filter(r => r.decision === 'Breach');
  assert.equal(recent.length, 1);
  assert.equal(recent[0].state, 'VT');
  assert.equal(recent[0].deltaPoints.toFixed(2), '-18.09');
  assert.equal(compare(snapshots, first, last, 500).filter(r => r.decision === 'Breach').length, 49);
});

test('same period matches at zero tolerance', () => {
  assert.ok(compare(snapshots, last, last, 0).every(row => row.decision === 'Within tolerance'));
});

test('full outer group union keeps genuine source rows missing on one side', () => {
  const partial = new Map(snapshots);
  partial.delete('2016-03:CA');
  partial.delete('2026-03:AZ');
  const result = compare(partial, first, last, 500);
  assert.equal(result.length, 51);
  assert.equal(result.find(row => row.state === 'CA').decision, 'Missing group');
  assert.equal(result.find(row => row.state === 'AZ').decision, 'Missing group');
});

test('rejects duplicated official keys, bad headers, and out-of-range tolerances', () => {
  const [header, row] = raw.split('\n');
  assert.throws(() => parseSnapshot([header, row, row].join('\n')), /Duplicate/);
  assert.throws(() => parseSnapshot(raw.replace('total', 'count')), /columns/);
  assert.throws(() => compare(snapshots, first, last, 10001), /Tolerance/);
});

test('a zero denominator is unavailable, not a zero percent measurement', () => {
  const partial = new Map(snapshots);
  const original = partial.get('2016-03:CA');
  partial.set('2016-03:CA', {...original, numerator: 0n, denominator: 0n});
  assert.equal(compare(partial, first, last, 500).find(row => row.state === 'CA').decision, 'Unavailable');
});
