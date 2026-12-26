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

    inventree-labor-cost @ git+https://github.com/hgmelectronics/inventree-labor-cost@v0.3.0

Then:

1. Restart InvenTree, so it installs the plugin and applies its database
   migrations.
2. In the plugin settings, turn on "Enable app integration", "Enable URL
   integration" and "Enable interface integration".
3. Activate the plugin "Labor and Estimated Cost".

Processes, labor steps, extra materials and build sizes are edited in
InvenTree's admin pages, under `/admin/inventree_labor_cost/`, or through the
API.

## API

The addresses are under `/plugin/labor-cost/`:

| Address | What it holds | Fields | Role |
| --- | --- | --- | --- |
| `process/` | Processes and their rates | `name`, `rate_per_hour`, `notes` | Pricing |
| `labor-step/` | Labor steps | `part`, `process`, `seconds`, `count`, `per`, `notes`, `sort_order` | BOM |
| `extra-material/` | Extra materials | `part`, `material`, `quantity`, `per`, `notes`, `sort_order` | BOM |
| `build-size/` | Build sizes, one per part | `part`, `batch_count`, `batch_size` | BOM |
| `part/<id>/estimate/` | A part's estimated cost, read only | | Can view parts |

The first four take the same calls:

| Call | What it does | Permission in the role |
| --- | --- | --- |
| `GET labor-step/` | List the rows | view |
| `GET labor-step/<id>/` | Read one row | view |
| `POST labor-step/` | Add a row | add |
| `PATCH labor-step/<id>/` | Change the fields sent | change |
| `PUT labor-step/<id>/` | Change the row; required fields must be sent | change |
| `DELETE labor-step/<id>/` | Delete the row | delete |

- The roles are InvenTree's own, set on the user's group. Staff status is not
  needed and gives nothing. A superuser can do everything.
- Send an InvenTree API token in the `Authorization` header. InvenTree does not
  accept a user name and password, or an OAuth token, at plugin addresses.
- `labor-step/`, `extra-material/` and `build-size/` list one part's rows with
  `?part=<id>`.
- `part`, `process` and `material` are ids. Rows also show the part's,
  material's and process's name, read only. A labor step does not show its
  rate; reading rates or looking up a process id takes the Pricing role.
- `seconds` takes the same forms as the admin pages: seconds (`90`), a clock
  time (`"1:30"`) or units (`"2 min"`). It is always shown in seconds.
- `per` is `item`, `batch` or `job`.
- A refused value gives status 400 with a message for each field. A missing
  permission gives 403. A process that labor steps use cannot be deleted.

To add a labor step of 1 minute 30 seconds per batch:

    curl -X POST https://inventree.example.com/plugin/labor-cost/labor-step/ \
      -H "Authorization: Token <your token>" \
      -H "Content-Type: application/json" \
      -d '{"part": 123, "process": 4, "seconds": "1:30", "per": "batch"}'

The answer, with status 201:

    {"id": 57, "part": 123, "part_ipn": "50140", "part_name": "Lockup module",
     "process": 4, "process_name": "Potting", "seconds": 90.0, "count": 1.0,
     "per": "batch", "notes": "", "sort_order": 0}

## Changing the panel

The panel's source is `frontend/src/labor_panel.js`. Vite builds it into
`inventree_labor_cost/static/`, under a file name that changes with its contents,
so browsers never reuse an old copy. After a change, with Node.js installed:

    cd frontend
    npm ci
    npm run build

Commit the built files with the source: the install does not run Node.js.

## Tests

The tests are in `tests/`. They need an InvenTree 1.7.6 source tree with this
plugin installed. From `src/backend/InvenTree`, with
`INVENTREE_PLUGINS_ENABLED`, `INVENTREE_PLUGIN_TESTING` and
`INVENTREE_PLUGIN_TESTING_SETUP` set to `True`, and this repository on
`PYTHONPATH`:

    python manage.py test --testrunner=django.test.runner.DiscoverRunner tests.test_api

## License

MIT. See LICENSE.
