var e=e=>`$`+Number(e).toLocaleString(`en-US`,{minimumFractionDigits:2,maximumFractionDigits:4}),t=e=>Number(e).toLocaleString(`en-US`,{maximumFractionDigits:3}),n=e=>{let n=Math.round(Number(e)*1e3)/1e3;if(n<60)return`${t(n)} s`;let r=Math.floor(n/3600),i=Math.floor(n%3600/60),a=Math.round(n%60*1e3)/1e3,o=(a<10?`0`:``)+String(a);return r?`${r}:${String(i).padStart(2,`0`)}:${o}`:`${i}:${o}`},r=e=>String(e??``).replace(/[&<>"']/g,e=>({"&":`&amp;`,"<":`&lt;`,">":`&gt;`,'"':`&quot;`,"'":`&#39;`})[e]),i=`style="padding:4px 8px;border-bottom:1px solid #ddd"`,a=`style="padding:4px 8px;border-bottom:1px solid #ddd;text-align:right"`,o=`style="margin:32px 0 6px"`,s=(e,t,n)=>`<a href="/web/part/${e}/">${r(t?t+` `:``)}${r(n)}</a>`;function c(t,n){return n.length?`<h4 ${o}>${t} <span style="font-weight:normal">(${e(n.reduce((e,t)=>e+t.perUnit,0))} per unit)</span></h4>
      <table style="border-collapse:collapse;width:100%">
        <thead><tr><th ${i}>Kind</th><th ${i}>What</th><th ${a}>Each</th><th ${a}>Times per build</th><th ${a}>Price or rate</th><th ${a}>Per unit</th><th ${i}>Notes</th></tr></thead>
        <tbody>${n.map(t=>`<tr><td ${i}>${t.kind}</td><td ${i}>${t.what}</td><td ${a}>${t.each}</td>
          <td ${a}>${t.times}</td><td ${a}>${t.price}</td><td ${a}>${e(t.perUnit)}</td><td ${i}>${r(t.notes)}</td></tr>`).join(``)}</tbody>
      </table>`:`<h4 ${o}>${t}</h4><p style="margin:0">Nothing.</p>`}async function l(o,l){if(!o)return;o.innerHTML=`<p>Loading…</p>`;let u;try{u=(await l.api.get(l.context.url)).data}catch(e){o.innerHTML=`<p>Could not load the estimate: ${r(e)}</p>`;return}let d={Item:[],Batch:[],Job:[]};for(let n of u.extras)d[n.per].push({kind:`Material`,what:s(n.part,n.ipn,n.name),each:`${t(n.quantity)} ${r(n.units)}`,times:t(n.total_quantity/(n.quantity||1)),price:n.priced?e(n.unit_cost):`<b>no price</b>`,perUnit:n.cost_per_unit,notes:n.notes});for(let i of u.labor)d[i.per].push({kind:`Labor`,what:r(i.process),each:`${n(i.seconds)} × ${t(i.count)}`,times:t(i.total_count/(i.count||1)),price:`${e(i.rate_per_hour)}/h`,perUnit:i.cost_per_unit,notes:i.notes});let f=u.missing.length?`<p style="color:#bf2600"><b>Incomplete:</b> no price for ${u.missing.map(r).join(`, `)}. The estimate is too low by their cost.</p>`:``,p=u.labor_cost_total-u.labor_cost_own;o.innerHTML=`
      ${f}
      <table style="border-collapse:collapse;margin-bottom:8px">
        <tr><td ${i}><b>Estimated cost per unit</b></td><td ${a}><b>${e(u.cost)}</b></td></tr>
        <tr><td ${i}>BOM materials (<a href="/web/part/${u.part}/bom">BOM</a>)</td><td ${a}>${e(u.materials)}</td></tr>
        <tr><td ${i}>Extra materials</td><td ${a}>${e(u.extra_materials)}</td></tr>
        <tr><td ${i}>Labor, this part (${n(u.labor_seconds_own)})</td><td ${a}>${e(u.labor_cost_own)}</td></tr>
        <tr><td ${i}>Labor, in subassemblies</td><td ${a}>${e(p)}</td></tr>
        <tr><td ${i}>Build</td><td ${a}>${u.batch_count} batch(es) of ${u.build_quantity/u.batch_count}, ${u.build_quantity} units</td></tr>
      </table>
      ${c(`Per item`,d.Item)}
      ${c(`Per batch`,d.Batch)}
      ${c(`Per job`,d.Job)}
      ${u.can_edit?`<p style="margin-top:12px">Edit: <a href="/admin/inventree_labor_cost/laborstep/?part__id__exact=${u.part}">labor steps</a> · <a href="/admin/inventree_labor_cost/extramaterial/?part__id__exact=${u.part}">extra materials</a> · <a href="/admin/inventree_labor_cost/buildsize/?part__id__exact=${u.part}">batch sizes</a> · <a href="/admin/inventree_labor_cost/process/">processes and rates</a></p>`:``}
    `}export{l as renderPanel};