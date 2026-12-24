// Contract tests for the frozen client-side model; not an evaluation of predictive validity.
import test from 'node:test';
import assert from 'node:assert/strict';
import { predict, assess, logit, sigmoid } from './risk-model.mjs';
import results from './results.mjs';

const near = (a, b, tolerance = 1e-12) => assert.ok(Math.abs(a - b) < tolerance, `${a} != ${b}`);
const weights = [0, 1, 0];
const prevalence = 0.01;

test('logit and sigmoid handle endpoints and large magnitudes', () => {
    near(sigmoid(logit(0.2)), 0.2);
    assert.ok(Number.isFinite(logit(0)) && Number.isFinite(logit(1)));
    assert.equal(sigmoid(-1000), 0);
    assert.equal(sigmoid(1000), 1);
});


test('neutral inputs produce a half probability', () => near(predict(0.5, 0.5, weights).probability, 0.5));
test('contributions sum to log odds', () => { const p = predict(0.7, 0.3, [0.2, 0.4, -0.1]); near(Object.values(p.contributions).reduce((a, b) => a + b, 0), p.log_odds); near(sigmoid(p.log_odds), p.probability); });
test('endpoint scores remain finite', () => { for (const x of [0, 1]) assert.ok(Number.isFinite(predict(x, x, weights).probability)); });
test('invalid scores are rejected', () => { for (const x of [NaN, Infinity, -0.01, 1.01, '0.5', null]) { assert.throws(() => predict(x, 0.5, weights), RangeError); assert.throws(() => predict(0.5, x, weights), RangeError); } });

test('complete context has a single priority', () => {
    const a = assess(0.5, 0.5, 0, 0, false, weights, prevalence);
    near(a.priority, 49.5);
    near(a.range[0], a.priority);
    near(a.range[1], a.priority);
    assert.equal(a.status, 'Prioritise for review');
});

test('missing context yields a range rather than a point', () => {
    const a = assess(0.5, 0.5, null, null, false, weights, prevalence);
    assert.equal(a.priority, null);
    assert.equal(a.status, 'Needs context');
    near(a.range[0], 49.5);
    near(a.range[1], 99.5);
});

test('context increases the illustrative index and known exploitation is flagged', () => {
    const low = assess(0.5, 0.5, 0, 0, false, weights, prevalence);
    const high = assess(0.5, 0.5, 4, 4, false, weights, prevalence);
    near(high.priority - low.priority, 50);
    assert.equal(assess(0.5, 0.5, 0, 0, true, weights, prevalence).status, 'Review known exploitation');
});

test('invalid context is rejected', () => {
    for (const x of [-1, 5, 1.5, NaN, '2']) assert.throws(() => assess(0.5, 0.5, x, 0, false, weights, prevalence), RangeError);
    assert.throws(() => assess(0.5, 0.5, 0, 0, 'yes', weights, prevalence), RangeError);
});

test('frozen trend weights produce a finite prediction', () => {
    assert.equal(results.weights.trend_model.length, 3);
    assert.ok(results.weights.trend_model.every(Number.isFinite));
    const p = predict(0.1, 0.05, results.weights.trend_model);
    assert.ok(Number.isFinite(p.probability) && p.probability >= 0 && p.probability <= 1);
});

test('malformed weights and prevalence are rejected', () => {
    for (const w of [null, [], [0, 1], [0, 1, 2, 3], [0, NaN, 0], [0, '1', 0]]) assert.throws(() => predict(0.5, 0.5, w), RangeError);
    for (const p of [0, 1, -1, NaN, Infinity, '0.01', null]) assert.throws(() => assess(0.5, 0.5, 0, 0, false, weights, p), RangeError);
});

test('relative index remains stable when probability rounds to one', () => {
    const base = 1 - 1e-15;
    const a = assess(0.5, 0.5, 0, 0, false, [40, 0, 0], base);
    near(a.priority, 50 * sigmoid(40 - Math.log(base / (1 - base))));
    assert.ok(a.priority < 50);
});

test('frozen training prevalence works with the assessment', () => {
    const t = results.splits.train;
    const a = assess(0.1, 0.05, 1, 2, false, results.weights.trend_model, t.positives / t.n);
    assert.ok(Number.isFinite(a.priority));
    assert.ok(a.priority >= 0 && a.priority <= 100);
});
