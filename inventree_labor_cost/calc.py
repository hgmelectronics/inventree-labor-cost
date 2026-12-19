"""Estimated cost per unit.

    labor per unit     = sum(step seconds x total count x rate / 3600) / build quantity
    materials per unit = sum(BOM quantity x unit cost of the line's part)
    extras per unit    = sum(extra material quantity x total count x price) / build quantity
    estimated cost     = materials + extras + labor, per unit

Total count is per item: count x build quantity; per batch: count x batch
count; per job: count. Build quantity is batch count x batch size.

The unit cost of a BOM line's part is its own estimated cost when it is an
assembly with a BOM (so a subassembly's labor rolls up into its parent), and
otherwise its lowest price in InvenTree's pricing. Virtual parts on a BOM are
ignored.
"""

from decimal import Decimal

SECONDS_PER_HOUR = Decimal(3600)


def _price(part):
    """The lowest unit price InvenTree knows for a purchased part, or None."""
    pricing = getattr(part, 'pricing_data', None)
    if pricing is None:
        try:
            pricing = part.pricing
        except Exception:
            return None
    for field in ('overall_min', 'purchase_cost_min', 'supplier_price_min', 'internal_cost_min'):
        money = getattr(pricing, field, None)
        if money is not None:
            return Decimal(str(money.amount))
    return None


def labor(part):
    """Labor for one unit of part: (cost, seconds, rows)."""
    size = getattr(part, 'labor_build_size', None) if hasattr(part, 'labor_build_size') else None
    batch_count = size.batch_count if size else 1
    build_qty = size.build_quantity if size else 1
    cost = secs = Decimal(0)
    rows = []
    for step in part.labor_steps.select_related('process').all():
        total = step.total_count(batch_count, build_qty)
        step_secs = step.seconds * total
        step_cost = step_secs * step.process.rate_per_hour / SECONDS_PER_HOUR
        cost += step_cost
        secs += step_secs
        rows.append({
            'id': step.pk,
            'process': step.process.name,
            'rate_per_hour': float(step.process.rate_per_hour),
            'seconds': float(step.seconds),
            'count': float(step.count),
            'per': step.get_per_display(),
            'total_count': float(total),
            'cost_per_unit': float(step_cost / build_qty),
            'seconds_per_unit': float(step_secs / build_qty),
            'notes': step.notes,
        })
    return cost / build_qty, secs / build_qty, rows, batch_count, build_qty


def extras(part, batch_count, build_qty):
    """Batch, job and item materials not on the BOM: (cost per unit, rows, missing)."""
    from .models import total_count

    cost = Decimal(0)
    rows, missing = [], []
    for x in part.labor_extra_materials.select_related('material').all():
        unit = _price(x.material)
        if unit is None:
            missing.append(str(x.material))
            unit = Decimal(0)
        total = total_count(x.per, x.quantity, batch_count, build_qty)
        line = total * unit / build_qty
        cost += line
        rows.append({
            'id': x.pk, 'part': x.material.pk, 'ipn': x.material.IPN or '', 'name': x.material.name,
            'units': x.material.units or '', 'quantity': float(x.quantity), 'per': x.get_per_display(),
            'total_quantity': float(total), 'unit_cost': float(unit), 'cost_per_unit': float(line),
            'priced': _price(x.material) is not None, 'notes': x.notes,
        })
    return cost, rows, missing


def estimate(part, _seen=None):
    """Estimated cost of one unit of part, with a breakdown.

    Returns a dict; 'missing' lists parts with no price, so the total is a
    lower bound when it is not empty.
    """
    from part.models import BomItem

    seen = set(_seen or ())
    if part.pk in seen:
        return {'cost': Decimal(0), 'missing': [f'{part} (BOM loop)'], 'lines': [], 'labor': []}
    seen.add(part.pk)

    lab_cost, lab_secs, lab_rows, batch_count, build_qty = labor(part)
    materials = Decimal(0)
    sub_labor = Decimal(0)
    sub_secs = Decimal(0)
    missing = []
    lines = []

    bom = BomItem.objects.filter(part=part).select_related('sub_part') if part.assembly else []
    for item in bom:
        sub = item.sub_part
        if sub.virtual:
            continue
        qty = Decimal(str(item.quantity))
        if sub.assembly and BomItem.objects.filter(part=sub).exists():
            inner = estimate(sub, seen)
            unit = inner['cost']
            sub_labor += qty * inner['labor_cost_total']
            sub_secs += qty * inner['labor_seconds_total']
            missing += inner['missing']
            kind = 'assembly'
        else:
            unit = _price(sub)
            kind = 'purchased'
            if unit is None:
                missing.append(str(sub))
                unit = Decimal(0)
        line_cost = qty * unit
        if kind == 'assembly':
            materials += line_cost - qty * inner['labor_cost_total']
        else:
            materials += line_cost
        lines.append({
            'part': sub.pk, 'ipn': sub.IPN or '', 'name': sub.name, 'kind': kind,
            'quantity': float(qty), 'units': sub.units or '',
            'unit_cost': float(unit), 'line_cost': float(line_cost),
            'priced': kind == 'assembly' or _price(sub) is not None,
        })

    extra_cost, extra_rows, extra_missing = extras(part, batch_count, build_qty)
    missing += extra_missing
    total = materials + extra_cost + sub_labor + lab_cost
    return {
        'cost': total,
        'materials': materials,
        'extra_materials': extra_cost,
        'extras': extra_rows,
        'labor_cost_own': lab_cost,
        'labor_seconds_own': lab_secs,
        'labor_cost_total': lab_cost + sub_labor,
        'labor_seconds_total': lab_secs + sub_secs,
        'batch_count': batch_count,
        'build_quantity': build_qty,
        'labor': lab_rows,
        'lines': lines,
        'missing': sorted(set(missing)),
    }


def as_json(part):
    e = estimate(part)
    return {
        'part': part.pk,
        'cost': float(e['cost']),
        'materials': float(e['materials']),
        'extra_materials': float(e['extra_materials']),
        'extras': e['extras'],
        'labor_cost_own': float(e['labor_cost_own']),
        'labor_seconds_own': float(e['labor_seconds_own']),
        'labor_cost_total': float(e['labor_cost_total']),
        'labor_seconds_total': float(e['labor_seconds_total']),
        'batch_count': e['batch_count'],
        'build_quantity': e['build_quantity'],
        'labor': e['labor'],
        'lines': e['lines'],
        'missing': e['missing'],
    }
