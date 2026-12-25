import test from 'node:test';
import assert from 'node:assert/strict';
import { createCooldown, createMemory, splitMessage } from './helpers.js';

const FENCE = '`'.repeat(3);

test('short answers stay in one message', () => {
  assert.deepEqual(splitMessage('Hello'), ['Hello']);
});

test('long answers fit the Discord limit and lose no words', () => {
  const text = Array.from({ length: 900 }, (_, i) => `word${i}`).join(' ');
  const parts = splitMessage(text);
  assert.ok(parts.length > 1);
  assert.ok(parts.every((part) => part.length <= 1900));
  assert.equal(parts.join(' '), text);
});

test('code blocks stay complete in every part', () => {
  const code = Array.from({ length: 200 }, (_, i) => `    console.log(${i});`).join('\n');
  const parts = splitMessage(`Try this:\n${FENCE}js\n${code}\n${FENCE}\nDone.`);
  assert.ok(parts.length > 1);
  for (const part of parts) {
    assert.ok(part.length <= 1900);
    assert.equal(part.split(FENCE).length % 2, 1);
  }
  for (let i = 0; i < 200; i++) assert.ok(parts.some((p) => p.includes(`    console.log(${i});`)));
});

test('the same person has to wait 10 seconds', () => {
  const cooldown = createCooldown(10);
  assert.equal(cooldown('sara', 0), 0);
  assert.equal(cooldown('sara', 4000), 6);
  assert.equal(cooldown('omar', 4000), 0);
  assert.equal(cooldown('sara', 10000), 0);
});

test('each channel has its own memory', () => {
  const memory = createMemory();
  memory.add('help', 'Hi', 'Hello');
  assert.equal(memory.get('help').length, 2);
  assert.equal(memory.get('games').length, 0);
});

test('memory stays short and expires after 30 minutes', () => {
  const memory = createMemory();
  for (let i = 0; i < 10; i++) memory.add('help', `Question ${i}`, `Answer ${i}`, 0);
  assert.equal(memory.get('help', 0).length, 8);
  assert.equal(memory.get('help', 31 * 60_000).length, 0);
});
