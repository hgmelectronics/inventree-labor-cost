"""Tables for the estimated labor cost: processes with an hourly rate, labor
steps on a product, extra materials, and build sizes (batch count and size).
"""

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Process(models.Model):
    """A kind of work, such as Potting, with its labor rate."""

    name = models.CharField(max_length=100, unique=True)
    rate_per_hour = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)],
        help_text='Labor rate in dollars per hour',
    )
    notes = models.TextField(blank=True)

    class Meta:
        app_label = 'inventree_labor_cost'
        ordering = ['name']
        verbose_name_plural = 'processes'

    def __str__(self):
        return self.name


class BuildSize(models.Model):
    """How a product is built: in Batch count batches of Batch size units."""

    part = models.OneToOneField('part.Part', on_delete=models.CASCADE, related_name='labor_build_size')
    batch_count = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    batch_size = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    class Meta:
        app_label = 'inventree_labor_cost'

    def __str__(self):
        return f'{self.part}: {self.batch_count} x {self.batch_size}'

    @property
    def build_quantity(self):
        return self.batch_count * self.batch_size


class LaborStep(models.Model):
    """One labor step of one product."""

    PER_ITEM, PER_BATCH, PER_JOB = 'item', 'batch', 'job'
    PER_CHOICES = [(PER_ITEM, 'Item'), (PER_BATCH, 'Batch'), (PER_JOB, 'Job')]

    part = models.ForeignKey('part.Part', on_delete=models.CASCADE, related_name='labor_steps')
    process = models.ForeignKey(Process, on_delete=models.PROTECT, related_name='steps')
    seconds = models.DecimalField(
        'time', max_digits=12, decimal_places=3, validators=[MinValueValidator(0)],
        help_text='Time for one occurrence of the step, stored in seconds',
    )
    count = models.DecimalField(
        max_digits=12, decimal_places=3, default=1, validators=[MinValueValidator(0)],
        help_text='How many times the step happens per item, per batch or per job',
    )
    per = models.CharField(max_length=10, choices=PER_CHOICES, default=PER_ITEM)
    notes = models.TextField(blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = 'inventree_labor_cost'
        ordering = ['part', 'sort_order', 'pk']

    def __str__(self):
        return f'{self.part}: {self.process.name} {self.seconds}s x {self.count} per {self.per}'

    def total_count(self, batch_count, build_quantity):
        """How many times the step happens in one build."""
        return total_count(self.per, self.count, batch_count, build_quantity)


def total_count(per, count, batch_count, build_quantity):
    """How many times something happens in one build."""
    if per == LaborStep.PER_ITEM:
        return Decimal(build_quantity) * count
    if per == LaborStep.PER_BATCH:
        return Decimal(batch_count) * count
    return count


class ExtraMaterial(models.Model):
    """A part used per item, per batch or per job that is not on the BOM,
    such as a mixing nozzle per potting batch, measuring cups or wipes."""

    part = models.ForeignKey('part.Part', on_delete=models.CASCADE, related_name='labor_extra_materials')
    material = models.ForeignKey('part.Part', on_delete=models.PROTECT, related_name='labor_used_as_extra')
    quantity = models.DecimalField(
        max_digits=12, decimal_places=5, validators=[MinValueValidator(0)],
        help_text="Quantity used each time, in the material's own units",
    )
    per = models.CharField(max_length=10, choices=LaborStep.PER_CHOICES, default=LaborStep.PER_BATCH)
    notes = models.TextField(blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = 'inventree_labor_cost'
        ordering = ['part', 'sort_order', 'pk']

    def __str__(self):
        return f'{self.part}: {self.quantity} {self.material} per {self.per}'
