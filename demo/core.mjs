const header = 'period,state,total,medicare_advantage_and_other';
const integer = /^(0|[1-9][0-9]*)$/;
const rowKey = (period, state) => period + ':' + state;

export function parseSnapshot(text) {
  const [received, ...lines] = text.trimEnd().split(/\r?\n/);
  if (received !== header) throw Error('Unexpected snapshot columns');
  const snapshots = new Map();
  for (const line of lines) {
    const cells = line.split(',');
    const [period, state, total, enrolled] = cells;
    if (cells.length !== 4 || !/^\d{4}-03$/.test(period) || !/^[A-Z]{2}$/.test(state)
        || !integer.test(total) || !integer.test(enrolled)) throw Error('Invalid aggregate row');
    if (snapshots.has(rowKey(period, state))) throw Error('Duplicate state-month key');
    const denominator = BigInt(total), numerator = BigInt(enrolled);
    if (numerator > denominator) throw Error('Plan enrollment exceeds total enrollment');
    snapshots.set(rowKey(period, state), {period, state, denominator, numerator});
  }
  if (!snapshots.size) throw Error('No aggregate rows');
  return snapshots;
}

export function compare(snapshots, before, after, toleranceBp) {
  if (!Number.isSafeInteger(toleranceBp) || toleranceBp < 0 || toleranceBp > 10000) {
    throw Error('Tolerance must be 0–100 percentage points');
  }
  const states = new Set([...snapshots.values()]
    .filter(row => row.period === before || row.period === after).map(row => row.state));
  return [...states].sort().map(state => {
    const reference = snapshots.get(rowKey(before, state));
    const candidate = snapshots.get(rowKey(after, state));
    if (!reference || !candidate) return {state, reference, candidate, decision: 'Missing group'};
    if (!reference.denominator || !candidate.denominator) {
      return {state, reference, candidate, decision: 'Unavailable'};
    }
    const signed = candidate.numerator * reference.denominator
      - reference.numerator * candidate.denominator;
    const denominator = candidate.denominator * reference.denominator;
    const absolute = signed < 0n ? -signed : signed;
    return {state, reference, candidate, deltaPoints: Number(signed * 100n) / Number(denominator),
      decision: absolute * 10000n > BigInt(toleranceBp) * denominator ? 'Breach' : 'Within tolerance'};
  });
}
