export function gapsBeyond(conditions, thresholdPp) {
  if (!Number.isFinite(thresholdPp) || thresholdPp < 0 || thresholdPp > 100) {
    throw Error('Threshold must be from 0 to 100 percentage points');
  }
  return conditions.filter(row => Number(row.absolute_error_pp) > thresholdPp);
}

export function barWidth(prevalence) {
  const value = Number(prevalence) * 100;
  if (!Number.isFinite(value) || value < 0) return 0;
  return Math.min(value, 100);
}
