const clamp = x => Math.min(.9999, Math.max(.0001, x));
export const logit = p => Math.log(clamp(p) / (1 - clamp(p)));
export const sigmoid = x => x >= 0 ? 1 / (1 + Math.exp(-x)) : Math.exp(x) / (1 + Math.exp(x));
export function predict(current, prior, weights) {
  if (![current, prior].every(x => typeof x === 'number' && Number.isFinite(x) && x >= 0 && x <= 1))
    throw new RangeError('Scores must be between 0 and 1.');
  if (!Array.isArray(weights) || weights.length !== 3 || !weights.every(Number.isFinite)) throw new RangeError('Model weights must contain three finite numbers.');
  const xs = [1, logit(current)/5, (logit(current)-logit(prior))/5];
  const contributions = Object.fromEntries(['intercept','current_score','score_change'].map((k,i) => [k, xs[i]*weights[i]]));
  const log_odds = Object.values(contributions).reduce((a,b) => a+b, 0);
  return {probability:sigmoid(log_odds), log_odds, contributions};
}
export function assess(current, prior, exposure, impact, known, weights, prevalence) {
  for (const v of [exposure, impact])
    if (v !== null && (!Number.isInteger(v) || v < 0 || v > 4)) throw new RangeError('Invalid context.');
  if (known !== null && typeof known !== 'boolean') throw new RangeError('Invalid known exploitation flag.');
  if (typeof prevalence !== 'number' || !Number.isFinite(prevalence) || prevalence <= 0 || prevalence >= 1) throw new RangeError('Prevalence must be strictly between 0 and 1.');
  const prediction = predict(current, prior, weights);
  const relative = sigmoid(prediction.log_odds - Math.log(prevalence / (1 - prevalence)));
  const low = 50*relative + 20*(exposure ?? 0)/4 + 30*(impact ?? 0)/4;
  const high = 50*relative + 20*(exposure ?? 4)/4 + 30*(impact ?? 4)/4;
  const complete = exposure !== null && impact !== null;
  return {priority:complete ? low : null, range:[low,high], prediction,
    status:known ? 'Review known exploitation' : complete ? 'Prioritise for review' : 'Needs context'};
}
