"""Labor and estimated cost plugin for InvenTree.

Adds processes with labor rates, and labor steps, extra materials and build
sizes for each product, and a "Labor and Cost" panel on part pages showing
the estimated cost per unit. It changes no InvenTree code.
"""

from django.http import JsonResponse
from django.urls import path

from plugin import InvenTreePlugin
from plugin.mixins import AppMixin, UrlsMixin, UserInterfaceMixin


def part_estimate(request, pk):
    from part.models import Part

    from .calc import as_json

    if not request.user.is_authenticated or not request.user.has_perm('part.view_part'):
        return JsonResponse({'detail': 'Not allowed'}, status=403)
    try:
        part = Part.objects.get(pk=pk)
    except Part.DoesNotExist:
        return JsonResponse({'detail': 'No such part'}, status=404)
    data = as_json(part)
    data['can_edit'] = request.user.is_staff
    return JsonResponse(data)


class LaborCostPlugin(AppMixin, UrlsMixin, UserInterfaceMixin, InvenTreePlugin):
    NAME = 'LaborCost'
    SLUG = 'labor-cost'
    TITLE = 'Labor and Estimated Cost'
    DESCRIPTION = 'Labor steps, labor rates, batch sizes and estimated cost per unit'
    VERSION = '0.2.1'
    AUTHOR = 'HGM Automotive Electronics'

    def setup_urls(self):
        return [path('part/<int:pk>/estimate/', part_estimate, name='part-estimate')]

    def get_ui_panels(self, request, context, **kwargs):
        context = context or {}
        if context.get('target_model') != 'part' or context.get('target_id') is None:
            return []
        try:
            from part.models import Part
            part = Part.objects.get(pk=context['target_id'])
        except Exception:
            return []
        if not part.assembly and not part.labor_steps.exists():
            return []
        return [{
            'key': 'labor-cost',
            'title': 'Labor and Cost',
            'icon': 'ti:clock-dollar:outline',
            'source': self.plugin_static_file('labor_panel.js:renderPanel'),
            'context': {'url': f'/plugin/{self.SLUG}/part/{part.pk}/estimate/'},
        }]
