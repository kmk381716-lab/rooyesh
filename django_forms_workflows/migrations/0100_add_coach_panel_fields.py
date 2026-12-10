from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("django_forms_workflows", "0099_pendingnotification_rule"),
    ]

    operations = [
        migrations.AddField(
            model_name="formdefinition",
            name="open_date",
            field=models.DateField(
                blank=True,
                null=True,
                help_text="Date from which submissions are accepted (local site date).",
            ),
        ),
        migrations.AddField(
            model_name="formdefinition",
            name="is_coach_managed",
            field=models.BooleanField(
                default=False,
                help_text="Form is managed through the Rooyesh coach forms panel.",
            ),
        ),
    ]
