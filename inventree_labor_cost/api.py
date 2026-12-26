"""The web API for processes, labor steps, extra materials and build sizes.

Permissions are InvenTree's own roles: Pricing for processes and their rates,
BOM for the rest. The estimate is calculated (see calc.py) and is not here.
"""

from django.apps import apps
from django.db import IntegrityError, models
from django.db.models import ProtectedError

from django_filters.rest_framework import DjangoFilterBackend
from InvenTree.permissions import RolePermission
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated

from .timeparse import parse_seconds


class CurrentModel:
    """A plugin model, looked up each time it is used.

    InvenTree replaces the plugin's model classes when it reloads plugins, so
    a class kept from import time can be out of date.
    """

    def __init__(self, name):
        self.name = name

    def __get__(self, instance, owner=None):
        return apps.get_model('inventree_labor_cost', self.name)


class NumberField(serializers.DecimalField):
    """A decimal checked against the model's digits and shown as a number."""

    def to_representation(self, value):
        return float(value)


class SecondsField(NumberField):
    """A labor time given as seconds, a clock time or units, kept as seconds."""

    def to_internal_value(self, data):
        text = str(data)
        if len(text) > 100:
            raise serializers.ValidationError('The time is too long.')
        try:
            seconds = parse_seconds(text)
        except ValueError as err:
            raise serializers.ValidationError(str(err))
        return super().to_internal_value(seconds)


class RowSerializer(serializers.ModelSerializer):
    serializer_field_mapping = {
        **serializers.ModelSerializer.serializer_field_mapping,
        models.DecimalField: NumberField,
    }


class ProcessSerializer(RowSerializer):
    class Meta:
        model = CurrentModel('Process')
        fields = ['id', 'name', 'rate_per_hour', 'notes']


class PartRowSerializer(RowSerializer):
    part_ipn = serializers.CharField(source='part.IPN', read_only=True)
    part_name = serializers.CharField(source='part.name', read_only=True)


class LaborStepSerializer(PartRowSerializer):
    # The rate is left out: seeing rates takes the Pricing role.
    process_name = serializers.CharField(source='process.name', read_only=True)

    class Meta:
        model = CurrentModel('LaborStep')
        fields = [
            'id', 'part', 'part_ipn', 'part_name', 'process', 'process_name',
            'seconds', 'count', 'per', 'notes', 'sort_order',
        ]

    def build_standard_field(self, field_name, model_field):
        field_class, kwargs = super().build_standard_field(field_name, model_field)
        return (SecondsField if field_name == 'seconds' else field_class), kwargs


class ExtraMaterialSerializer(PartRowSerializer):
    material_ipn = serializers.CharField(source='material.IPN', read_only=True)
    material_name = serializers.CharField(source='material.name', read_only=True)

    class Meta:
        model = CurrentModel('ExtraMaterial')
        fields = [
            'id', 'part', 'part_ipn', 'part_name', 'material', 'material_ipn', 'material_name',
            'quantity', 'per', 'notes', 'sort_order',
        ]


class BuildSizeSerializer(PartRowSerializer):
    class Meta:
        model = CurrentModel('BuildSize')
        fields = ['id', 'part', 'part_ipn', 'part_name', 'batch_count', 'batch_size']


class RowView(generics.GenericAPIView):
    """Shared by every view. RolePermission checks the role in role_required:
    view to read, add to add, change to change, delete to delete."""

    permission_classes = [IsAuthenticated, RolePermission]
    related = ()

    def get_queryset(self):
        rows = self.serializer_class.Meta.model.objects.all()
        rows = rows.select_related(*self.related) if self.related else rows
        return rows if rows.ordered else rows.order_by('pk')

    def handle_exception(self, exc):
        if isinstance(exc, IntegrityError) and not isinstance(exc, ProtectedError):
            exc = serializers.ValidationError(
                {'detail': 'Someone else changed this at the same time. Try again.'}
            )
        return super().handle_exception(exc)


class ProcessView(RowView):
    serializer_class = ProcessSerializer
    role_required = 'pricing'

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            count = len(exc.protected_objects)
            steps = '1 labor step uses it' if count == 1 else f'{count} labor steps use it'
            raise serializers.ValidationError({'detail': f'{instance.name} cannot be deleted: {steps}.'})


class PartRowView(RowView):
    """Rows that each belong to a part. Lists take ?part=<id>."""

    role_required = 'bom'
    related = ('part',)
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['part']


class LaborStepView(PartRowView):
    serializer_class = LaborStepSerializer
    related = ('part', 'process')


class ExtraMaterialView(PartRowView):
    serializer_class = ExtraMaterialSerializer
    related = ('part', 'material')


class BuildSizeView(PartRowView):
    serializer_class = BuildSizeSerializer


class ProcessList(ProcessView, generics.ListCreateAPIView):
    pass


class ProcessDetail(ProcessView, generics.RetrieveUpdateDestroyAPIView):
    pass


class LaborStepList(LaborStepView, generics.ListCreateAPIView):
    pass


class LaborStepDetail(LaborStepView, generics.RetrieveUpdateDestroyAPIView):
    pass


class ExtraMaterialList(ExtraMaterialView, generics.ListCreateAPIView):
    pass


class ExtraMaterialDetail(ExtraMaterialView, generics.RetrieveUpdateDestroyAPIView):
    pass


class BuildSizeList(BuildSizeView, generics.ListCreateAPIView):
    pass


class BuildSizeDetail(BuildSizeView, generics.RetrieveUpdateDestroyAPIView):
    pass
