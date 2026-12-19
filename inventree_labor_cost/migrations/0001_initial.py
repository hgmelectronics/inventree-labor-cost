import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('part', '0155_move_pricing_models'),
    ]

    operations = [
        migrations.CreateModel(
            name='Process',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True)),
                ('rate_per_hour', models.DecimalField(decimal_places=2, help_text='Labor rate in dollars per hour', max_digits=10, validators=[django.core.validators.MinValueValidator(0)])),
                ('notes', models.TextField(blank=True)),
            ],
            options={
                'verbose_name_plural': 'processes',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='BuildSize',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('batch_count', models.PositiveIntegerField(default=1, validators=[django.core.validators.MinValueValidator(1)])),
                ('batch_size', models.PositiveIntegerField(default=1, validators=[django.core.validators.MinValueValidator(1)])),
                ('part', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='labor_build_size', to='part.part')),
            ],
        ),
        migrations.CreateModel(
            name='LaborStep',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('seconds', models.DecimalField(decimal_places=3, help_text='Time for one occurrence of the step, stored in seconds', max_digits=12, validators=[django.core.validators.MinValueValidator(0)], verbose_name='time')),
                ('count', models.DecimalField(decimal_places=3, default=1, help_text='How many times the step happens per item, per batch or per job', max_digits=12, validators=[django.core.validators.MinValueValidator(0)])),
                ('per', models.CharField(choices=[('item', 'Item'), ('batch', 'Batch'), ('job', 'Job')], default='item', max_length=10)),
                ('notes', models.TextField(blank=True)),
                ('sort_order', models.PositiveIntegerField(default=0)),
                ('part', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='labor_steps', to='part.part')),
                ('process', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='steps', to='inventree_labor_cost.process')),
            ],
            options={
                'ordering': ['part', 'sort_order', 'pk'],
            },
        ),
        migrations.CreateModel(
            name='ExtraMaterial',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('quantity', models.DecimalField(decimal_places=5, help_text="Quantity used each time, in the material's own units", max_digits=12, validators=[django.core.validators.MinValueValidator(0)])),
                ('per', models.CharField(choices=[('item', 'Item'), ('batch', 'Batch'), ('job', 'Job')], default='batch', max_length=10)),
                ('notes', models.TextField(blank=True)),
                ('sort_order', models.PositiveIntegerField(default=0)),
                ('material', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='labor_used_as_extra', to='part.part')),
                ('part', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='labor_extra_materials', to='part.part')),
            ],
            options={
                'ordering': ['part', 'sort_order', 'pk'],
            },
        ),
    ]
