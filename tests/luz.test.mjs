import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const { investigar, simular } = await import(`data:text/javascript;base64,${readFileSync(new URL('../site/luz.js', import.meta.url)).toString('base64')}`);

for (const [periodo, razao, ruido] of [[3.7, 0.045, 5e-4], [1.274, 0.031, 5e-4], [8.36, 0.04, 5e-4], [6.268, 0.0168, 2.2e-4]]) {
  test(`a busca do navegador acha o período de ${periodo} dias`, () => {
    const { achado } = investigar(simular({ periodo, razao, ruido, semente: 11 }));
    assert.ok(Math.abs(achado.periodo / periodo - 1) < 0.002, `achou ${achado.periodo}`);
  });
}
test('a busca do navegador não inventa planeta', () => {
  let falsos = 0;
  for (let i = 0; i < 10; i++) falsos += Boolean(investigar(simular({ periodo: 5, razao: 0, semente: 500 + i * 77 })).achado);
  assert.equal(falsos, 0);
});
