/**
 * "Labor and Cost" panel: estimated cost per unit, shown as three bills: per
 * item, per batch and per job.
 */

const money = (v) => '$' + Number(v).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 4});
const num = (v) => Number(v).toLocaleString('en-US', {maximumFractionDigits: 3});
// A time in seconds: "45 s" under a minute, otherwise m:ss or h:mm:ss, as typed in the admin pages.
const dur = (v) => {
    const t = Math.round(Number(v) * 1000) / 1000;
    if (t < 60) return `${num(t)} s`;
    const h = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), s = Math.round((t % 60) * 1000) / 1000;
    const ss = (s < 10 ? '0' : '') + String(s);
    return h ? `${h}:${String(m).padStart(2, '0')}:${ss}` : `${m}:${ss}`;
};
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));

const TD = 'style="padding:4px 8px;border-bottom:1px solid #ddd"';
const TR = 'style="padding:4px 8px;border-bottom:1px solid #ddd;text-align:right"';
const partLink = (pk, ipn, name) => `<a href="/web/part/${pk}/">${esc(ipn ? ipn + ' ' : '')}${esc(name)}</a>`;

function bill(title, rows) {
    if (!rows.length) return `<h4 style="margin-top:16px">${title}</h4><p>Nothing.</p>`;
    const total = rows.reduce((s, r) => s + r.perUnit, 0);
    return `<h4 style="margin-top:16px">${title} <span style="font-weight:normal">(${money(total)} per unit)</span></h4>
      <table style="border-collapse:collapse;width:100%">
        <thead><tr><th ${TD}>Kind</th><th ${TD}>What</th><th ${TR}>Each</th><th ${TR}>Times per build</th><th ${TR}>Price or rate</th><th ${TR}>Per unit</th><th ${TD}>Notes</th></tr></thead>
        <tbody>${rows.map((r) => `<tr><td ${TD}>${r.kind}</td><td ${TD}>${r.what}</td><td ${TR}>${r.each}</td>
          <td ${TR}>${r.times}</td><td ${TR}>${r.price}</td><td ${TR}>${money(r.perUnit)}</td><td ${TD}>${esc(r.notes)}</td></tr>`).join('')}</tbody>
      </table>`;
}

export async function renderPanel(target, data) {
    if (!target) return;
    target.innerHTML = '<p>Loading…</p>';
    let e;
    try {
        e = (await data.api.get(data.context.url)).data;
    } catch (err) {
        target.innerHTML = `<p>Could not load the estimate: ${esc(err)}</p>`;
        return;
    }

    const groups = {Item: [], Batch: [], Job: []};
    for (const l of e.lines) {
        groups.Item.push({
            kind: 'BOM', what: partLink(l.part, l.ipn, l.name), each: `${num(l.quantity)} ${esc(l.units)}`, times: '',
            price: l.priced ? money(l.unit_cost) + (l.kind === 'assembly' ? ' (its own estimate)' : '') : '<b>no price</b>',
            perUnit: l.line_cost, notes: '',
        });
    }
    for (const x of e.extras) {
        groups[x.per].push({
            kind: 'Material', what: partLink(x.part, x.ipn, x.name), each: `${num(x.quantity)} ${esc(x.units)}`,
            times: num(x.total_quantity / (x.quantity || 1)), price: x.priced ? money(x.unit_cost) : '<b>no price</b>',
            perUnit: x.cost_per_unit, notes: x.notes,
        });
    }
    for (const r of e.labor) {
        groups[r.per].push({
            kind: 'Labor', what: esc(r.process), each: `${dur(r.seconds)} × ${num(r.count)}`, times: num(r.total_count / (r.count || 1)),
            price: `${money(r.rate_per_hour)}/h`, perUnit: r.cost_per_unit, notes: r.notes,
        });
    }

    const warn = e.missing.length
        ? `<p style="color:#bf2600"><b>Incomplete:</b> no price for ${e.missing.map(esc).join(', ')}. The estimate is too low by their cost.</p>` : '';
    const sub = e.labor_cost_total - e.labor_cost_own;

    target.innerHTML = `
      ${warn}
      <table style="border-collapse:collapse;margin-bottom:8px">
        <tr><td ${TD}><b>Estimated cost per unit</b></td><td ${TR}><b>${money(e.cost)}</b></td></tr>
        <tr><td ${TD}>BOM materials</td><td ${TR}>${money(e.materials)}</td></tr>
        <tr><td ${TD}>Extra materials</td><td ${TR}>${money(e.extra_materials)}</td></tr>
        <tr><td ${TD}>Labor, this part (${dur(e.labor_seconds_own)})</td><td ${TR}>${money(e.labor_cost_own)}</td></tr>
        <tr><td ${TD}>Labor, in subassemblies</td><td ${TR}>${money(sub)}</td></tr>
        <tr><td ${TD}>Build</td><td ${TR}>${e.batch_count} batch(es) of ${e.build_quantity / e.batch_count}, ${e.build_quantity} units</td></tr>
      </table>
      ${bill('Per item', groups.Item)}
      ${bill('Per batch', groups.Batch)}
      ${bill('Per job', groups.Job)}
      ${e.can_edit ? `<p style="margin-top:12px">Edit: <a href="/admin/inventree_labor_cost/laborstep/?part__id__exact=${e.part}">labor steps</a> · <a href="/admin/inventree_labor_cost/extramaterial/?part__id__exact=${e.part}">extra materials</a> · <a href="/admin/inventree_labor_cost/buildsize/?part__id__exact=${e.part}">batch sizes</a> · <a href="/admin/inventree_labor_cost/process/">processes and rates</a></p>` : ''}
    `;
}
