"""Edit processes, labor steps and batch sizes in InvenTree's admin pages."""

from django import forms
from django.contrib import admin

from .models import BuildSize, ExtraMaterial, LaborStep, Process
from .timeparse import HELP, format_seconds, parse_seconds


class SecondsField(forms.CharField):
    """A labor time typed as seconds, a clock time or units, stored as seconds."""

    def __init__(self, *, max_digits=None, decimal_places=None, **kwargs):
        kwargs.pop('max_length', None)
        kwargs.setdefault('help_text', HELP)
        super().__init__(**kwargs)
        self.widget.attrs.setdefault('size', 10)

    def prepare_value(self, value):
        if isinstance(value, str):
            return value
        return format_seconds(value)

    def to_python(self, value):
        value = super().to_python(value)
        if value in self.empty_values:
            return None
        try:
            return parse_seconds(value)
        except ValueError as err:
            raise forms.ValidationError(str(err))


class PartRowsAdmin(admin.ModelAdmin):
    """A list of rows that each belong to a part.

    The Part column shows only the part number. When the list is filtered to
    one part (the Labor and Cost tab's edit links do this), the Part column is
    left out, and the heading names the part with a link to its Labor and
    Cost tab.
    """

    list_select_related = ('part',)
    change_list_template = 'inventree_labor_cost/part_rows_change_list.html'
    # The column that opens a row when the Part column is left out.
    row_link = None

    @admin.display(description='Part', ordering='part__IPN')
    def part_number(self, obj):
        return obj.part.IPN or obj.part.name

    @staticmethod
    def _filtered(request):
        return request.GET.get('part__id__exact', '').isdigit()

    def get_list_display(self, request):
        columns = super().get_list_display(request)
        if self._filtered(request):
            return [c for c in columns if c != 'part_number']
        return columns

    def get_list_display_links(self, request, list_display):
        if self._filtered(request) and self.row_link:
            return (self.row_link,)
        return super().get_list_display_links(request, list_display)

    def changelist_view(self, request, extra_context=None):
        from part.models import Part

        part = Part.objects.filter(pk=request.GET['part__id__exact']).first() if self._filtered(request) else None
        if part:
            heading = f'{self.model._meta.verbose_name_plural.capitalize()} for'
            label = f'{part.IPN} | {part.name}' if part.IPN else part.name
            extra_context = {
                **(extra_context or {}),
                'title': f'{heading} {label}',
                'labor_part': part,
                'labor_heading': heading,
                'labor_part_label': label,
            }
        return super().changelist_view(request, extra_context=extra_context)


@admin.register(ExtraMaterial)
class ExtraMaterialAdmin(PartRowsAdmin):
    row_link = 'material'
    list_display = ('part_number', 'material', 'quantity', 'per', 'sort_order')
    list_filter = ('per',)
    search_fields = ('part__IPN', 'part__name', 'material__IPN', 'material__name', 'notes')
    raw_id_fields = ('part', 'material')
    list_editable = ('quantity', 'per', 'sort_order')


@admin.register(Process)
class ProcessAdmin(admin.ModelAdmin):
    list_display = ('name', 'rate_per_hour')
    search_fields = ('name',)


@admin.register(BuildSize)
class BuildSizeAdmin(PartRowsAdmin):
    row_link = 'batch_count'
    list_display = ('part_number', 'batch_count', 'batch_size')
    search_fields = ('part__IPN', 'part__name')
    raw_id_fields = ('part',)


@admin.register(LaborStep)
class LaborStepAdmin(PartRowsAdmin):
    row_link = 'process'
    list_display = ('part_number', 'process', 'seconds', 'count', 'per', 'sort_order')
    list_filter = ('per', 'process')
    search_fields = ('part__IPN', 'part__name', 'process__name', 'notes')
    raw_id_fields = ('part',)
    list_editable = ('seconds', 'count', 'per', 'sort_order')

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'seconds':
            return SecondsField(required=not db_field.blank, label='Time')
        return super().formfield_for_dbfield(db_field, request, **kwargs)
