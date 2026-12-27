/* HIST-02.3.C: ordenacion de valores brutos, sin dependencias ni escrituras. */
const HistorySort = (() => {
    const defaultCriteria = () => [{key: 'symbol', direction: 'asc'}];

    function normalize(criteria, visible, kinds) {
        const used = new Set();
        return criteria.filter(item => {
            if (!item || !visible.includes(item.key) || !kinds.has(item.key) ||
                used.has(item.key) || !['asc', 'desc'].includes(item.direction)) return false;
            used.add(item.key);
            return true;
        }).map(({key, direction}) => ({key, direction}));
    }

    // Clic en una columna nueva: criterio unico; Mayus+clic: agregar al final.
    // Una columna activa conserva su prioridad: asc -> desc -> desactivada.
    function advance(criteria, key, append = false) {
        const index = criteria.findIndex(item => item.key === key);
        if (index < 0) {
            return [...(append ? criteria : []), {key, direction: 'asc'}];
        }
        if (criteria[index].direction === 'asc') {
            return criteria.map((item, i) => i === index ? {...item, direction: 'desc'} : item);
        }
        return criteria.filter((_, i) => i !== index);
    }

    const textOrder = (a, b) => String(a).localeCompare(String(b), 'es', {numeric: true});

    function comparable(value, kind) {
        if (value == null || String(value).trim() === '') return null;
        if (kind === 'number') {
            const n = Number(value);
            return Number.isFinite(n) ? n : null;
        }
        if (kind === 'date') {
            // Fechas ISO sin zona: misma referencia civil, no la zona del navegador.
            let iso = String(value).replace(' ', 'T');
            if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) iso += 'T00:00:00Z';
            else if (!/(Z|[+-]\d{2}:?\d{2})$/i.test(iso)) iso += 'Z';
            const ms = Date.parse(iso);
            if (!Number.isFinite(ms)) return null;
            // Date.parse conserva milisegundos; recuperar la fraccion inferior.
            const fraction = iso.match(/\.(\d{4,})/);
            return ms + (fraction ? Number('0.' + fraction[1].slice(3)) : 0);
        }
        return String(value);
    }

    function compareValues(a, b, kind, direction) {
        const x = comparable(a, kind), y = comparable(b, kind);
        // N/D al final en los dos sentidos; dos ausencias permiten el siguiente criterio.
        if (x === null || y === null) return x === y ? 0 : (x === null ? 1 : -1);
        const order = kind === 'text' ? textOrder(x, y) : (x < y ? -1 : x > y ? 1 : 0);
        return direction === 'desc' ? -order : order;
    }

    function compareRows(a, b, criteria, kinds, value, symbol, id) {
        for (const {key, direction} of criteria) {
            const order = compareValues(value(a, key), value(b, key), kinds.get(key), direction);
            if (order) return order;
        }
        return textOrder(symbol(a), symbol(b)) || textOrder(id(a), id(b));
    }

    return {defaultCriteria, normalize, advance, compareValues, compareRows};
})();

if (typeof module !== 'undefined' && module.exports) module.exports = HistorySort;
