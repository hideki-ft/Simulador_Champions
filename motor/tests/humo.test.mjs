// Test de humo de la Fase 0: el módulo del motor carga.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { VERSION } from '../index.js';

test('el motor carga y expone la versión', () => {
  assert.equal(VERSION, '2.0.0');
});
