import test from "node:test";
import assert from "node:assert/strict";

import { createLearningScope } from "../lib/learning-scope.js";

function memoryStorage(initial = {}) {
  const data = new Map(Object.entries(initial));
  return { getItem: key => data.get(key) ?? null, setItem: (key, value) => data.set(key, value) };
}

test("defaults to N3 and restores only valid saved levels", () => {
  assert.equal(createLearningScope({ storage: memoryStorage() }).getLevel(), "N3");
  assert.equal(createLearningScope({ storage: memoryStorage({ "omedetou.learning.level": "N2" }) }).getLevel(), "N2");
  assert.equal(createLearningScope({ storage: memoryStorage({ "omedetou.learning.level": "bad" }) }).getLevel(), "N3");
});

test("keeps the selected level in memory when storage throws", () => {
  const scope = createLearningScope({ storage: { getItem() { throw new Error("blocked"); }, setItem() { throw new Error("blocked"); } } });
  scope.setLevel("N5");
  assert.equal(scope.getLevel(), "N5");
  assert.throws(() => scope.setLevel("N0"), /Unsupported/);
});

test('the shared scope remembers multiple categories independently for each textbook',()=>{
  const storage=memoryStorage(); const first=createLearningScope({storage});
  first.setBookLevels('A',['N2','N1','N2']); first.setBookLevels('B',[]);
  const reloaded=createLearningScope({storage});
  assert.deepEqual(reloaded.getBookLevels('A'),['N1','N2']);
  assert.deepEqual(reloaded.getBookLevels('B'),[]);
  const copy=reloaded.getBookLevels('A');copy.length=0;
  assert.deepEqual(reloaded.getBookLevels('A'),['N1','N2']);
});

test('current textbook persists per account and falls back when unpublished', () => {
  const storage = memoryStorage();
  const scope = createLearningScope({ storage });
  scope.setCurrentBook(1, 'B');
  assert.equal(scope.getCurrentBook(1, ['A', 'B']), 'B');
  assert.equal(scope.getCurrentBook(2, ['A', 'B']), 'A');
  assert.equal(createLearningScope({ storage }).getCurrentBook(1, ['A', 'B']), 'B');
  assert.equal(scope.getCurrentBook(1, ['A']), 'A');
  assert.equal(scope.getCurrentBook(1, []), null);
});

test('textbook selection survives blocked storage in memory', () => {
  const scope = createLearningScope({ storage: { getItem() { throw Error('blocked'); }, setItem() { throw Error('blocked'); } } });
  scope.setCurrentBook(7, 'B');
  assert.equal(scope.getCurrentBook(7, ['A', 'B']), 'B');
});
