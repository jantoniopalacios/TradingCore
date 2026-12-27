const {test} = require('node:test');
const assert = require('node:assert/strict');
const sort = require('../../scenarios/BacktestWeb/static/js/history_sort.js');

const kinds = new Map([
    ['symbol', 'text'], ['position', 'text'], ['stop_distance', 'number'],
    ['return_pct', 'number'], ['last_change', 'date'],
]);
const criteria = (...pairs) => pairs.map(([key, direction]) => ({key, direction}));
const order = (rows, rules) => [...rows].sort((a, b) => sort.compareRows(
    a, b, rules, kinds, (row, key) => row[key], row => row.symbol, row => row.id));

test('normaliza claves visibles, tipos ordenables y direcciones sin mutar el original', () => {
    const source = criteria(['symbol','asc'], ['return_pct','desc'], ['symbol','desc'],
        ['graph','asc'], ['position','invalid'], ['stop_distance','asc']);
    const clean = sort.normalize(source, ['symbol','graph','return_pct','position'], kinds);
    assert.deepEqual(clean, criteria(['symbol','asc'],['return_pct','desc']));
    clean[0].direction = 'desc';
    assert.equal(source[0].direction, 'asc');
});

test('cabeceras: reemplazar, agregar, alternar sentido y quitar solo ese criterio', () => {
    const a = sort.advance(sort.defaultCriteria(), 'position');
    const b = sort.advance(a, 'return_pct', true);
    const c = sort.advance(b, 'position');
    const d = sort.advance(c, 'position');
    assert.deepEqual(a, criteria(['position','asc']));
    assert.deepEqual(b, criteria(['position','asc'], ['return_pct','asc']));
    assert.deepEqual(c, criteria(['position','desc'], ['return_pct','asc']));
    assert.deepEqual(d, criteria(['return_pct','asc']));
});

test('prioridades sucesivas: estado, distancia y rentabilidad; N/D al final y cero valido', () => {
    const rows = [
        {symbol:'SAN', position:'Fuera', stop_distance:'', return_pct:'70', id:'1'},
        {symbol:'ACS', position:'Dentro', stop_distance:'15', return_pct:'115', id:'2'},
        {symbol:'ACX', position:'Dentro', stop_distance:'15', return_pct:'25', id:'3'},
        {symbol:'ELE', position:'Dentro', stop_distance:'0', return_pct:'-4', id:'4'},
        {symbol:'IBE', position:'Dentro', stop_distance:'', return_pct:'58', id:'5'},
        {symbol:'AAA', position:'', stop_distance:'1', return_pct:'100', id:'6'},
    ];
    const rules = criteria(['position','asc'],['stop_distance','asc'],['return_pct','desc']);
    assert.deepEqual(order(rows,rules).map(r=>r.symbol), ['ELE','ACS','ACX','IBE','SAN','AAA']);
    rules[1].direction = 'desc';
    assert.deepEqual(order(rows,rules).map(r=>r.symbol), ['ACS','ACX','ELE','IBE','SAN','AAA']);
    assert.equal(rows[0].symbol, 'SAN');
});

test('dos N/D permiten comparar el criterio siguiente; desempate por simbolo e ID', () => {
    const rows = [
        {symbol:'ZZZ', stop_distance:'', return_pct:'20', id:'1'},
        {symbol:'AAA', stop_distance:null, return_pct:'20', id:'10'},
        {symbol:'AAA', stop_distance:'NaN', return_pct:'20', id:'2'},
        {symbol:'MMM', stop_distance:'', return_pct:'30', id:'3'},
        {symbol:'T10', stop_distance:'0', return_pct:'0', id:'4'},
        {symbol:'T2', stop_distance:'0', return_pct:'0', id:'5'},
    ];
    assert.deepEqual(order(rows,criteria(['stop_distance','desc'],['return_pct','desc'])).map(r=>r.id),
        ['5','4','3','2','10','1']);
    assert.deepEqual(order(rows,[]).map(r=>r.id), ['2','10','3','5','4','1']);
});

test('orden numerico bruto, no texto ni redondeo de presentacion', () => {
    assert.ok(sort.compareValues('10','2','number','asc') > 0);
    assert.ok(sort.compareValues('2.00001','2.00002','number','asc') < 0);
    assert.ok(sort.compareValues('0','','number','desc') < 0);
    assert.ok(sort.compareValues('Infinity','0','number','desc') > 0);
});

test('fechas ISO intradia, separadores, zonas y valores ausentes', () => {
    const compare = (a,b) => sort.compareValues(a,b,'date','asc');
    assert.equal(compare('2026-12-24','2026-12-24T00:00:00'),0);
    assert.ok(compare('2026-12-24 09:59:00','2026-12-24T10:00:00') < 0);
    assert.equal(compare('2026-12-24T11:00:00+01:00','2026-12-24T10:00:00Z'),0);
    assert.ok(compare('2026-12-24T10:00:00.001001','2026-12-24T10:00:00.001002') < 0);
    assert.ok(sort.compareValues('','2026-12-24','date','desc') > 0);
});
