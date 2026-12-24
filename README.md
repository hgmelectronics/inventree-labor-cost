# inventree-labor-cost

An InvenTree plugin that adds an estimated cost per unit to each product: its
BOM materials, the materials it uses that are not on the BOM, and its labor.

- **Processes** with an hourly labor rate.
- **Labor steps** on a product: process, time, count, and per item, batch or job.
- **Extra materials** on a product that are not on the BOM, such as mixing
  nozzles, measuring cups and wipes: part, quantity, and per item, batch or job.
- **Build size** for a product: batch count and batch size.
- A **Labor and Cost** panel on part pages, showing the per item, per batch and
  per job bills and the estimated cost per unit.

Estimated cost per unit = BOM materials + (extra materials + labor over the
whole build) / build quantity. Each time is counted per item as count x build
quantity, per batch as count x batch count, and per job as count. A
subassembly's estimate, including its labor, is used as its cost in the parent.

The estimate is shown only on the Labor and Cost panel. It is not written into
InvenTree's pricing.

It uses InvenTree's plugin system (AppMixin, UrlsMixin, UserInterfaceMixin) and
changes no InvenTree code. Tested with InvenTree 1.7.6.

## Install

Add this line to InvenTree's `plugins.txt`, with the version you want:

    inventree-labor-cost @ git+https://github.com/hgmelectronics/inventree-labor-cost@v0.2.2

Then:

1. Restart InvenTree, so it installs the plugin and applies its database
   migrations.
2. In the plugin settings, turn on "Enable app integration", "Enable URL
   integration" and "Enable interface integration".
3. Activate the plugin "Labor and Estimated Cost".

Processes, labor steps, extra materials and build sizes are edited in
InvenTree's admin pages, under `/admin/inventree_labor_cost/`.

## Changing the panel

The panel's source is `frontend/src/labor_panel.js`. Vite builds it into
`inventree_labor_cost/static/`, under a file name that changes with its contents,
so browsers never reuse an old copy. After a change, with Node.js installed:

    cd frontend
    npm ci
    npm run build

Commit the built files with the source: the install does not run Node.js.

## License

MIT. See LICENSE.
