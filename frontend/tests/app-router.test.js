import test from "node:test";
import assert from "node:assert/strict";

import { canonicalHash, navigateTo, resolveRoute } from "../lib/app-router.js";

test("resolves supported hashes and sends unknown routes to learning", () => {
  assert.equal(resolveRoute("#/rewards"), "rewards");
  assert.equal(resolveRoute("#/learning/cards"), "cards");
  assert.equal(resolveRoute("#/learning/meaning-practice"), "meaning-practice");
  assert.equal(resolveRoute("#/learning/connection-practice"), "connection-practice");
  assert.equal(resolveRoute("#/me"), "me");
  assert.equal(resolveRoute(""), "learning");
  assert.equal(resolveRoute("#/unknown"), "learning");
});

test("navigates by writing the canonical hash", () => {
  const locationLike = { hash: "" };
  navigateTo("cards", locationLike);
  assert.equal(locationLike.hash, "#/learning/cards");
});

test("exposes the canonical learning hash for empty and unknown locations", () => {
  assert.equal(canonicalHash(""), "#/learning");
  assert.equal(canonicalHash("#/unknown"), "#/learning");
  assert.equal(canonicalHash("#/me"), "#/me");
  assert.equal(canonicalHash("#/learning/connection-practice"), "#/learning/connection-practice");
});

test('resolves account routes and retains only supported one-time-token queries', () => {
  for (const route of ['login', 'register', 'verify-email', 'forgot-password', 'reset-password']) {
    assert.equal(resolveRoute(`#/${route}`), route);
    assert.equal(canonicalHash(`#/${route}`), `#/${route}`);
  }
  assert.equal(resolveRoute('#/me/account-status'), 'account-status');
  assert.equal(canonicalHash('#/verify-email?token=abc_DEF-123&next=https://evil.test'), '#/verify-email?token=abc_DEF-123');
  assert.equal(canonicalHash('#/login?session=raw&csrf=raw'), '#/login');
  assert.equal(canonicalHash('#/learning?next=https://evil.test'), '#/learning');
});
