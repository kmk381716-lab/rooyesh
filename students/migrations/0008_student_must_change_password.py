from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("students", "0007_student_portal_user"),
    ]

    operations = [
        migrations.AddField(
            model_name="student",
            name="must_change_password",
            field=models.BooleanField(
                default=False,
                verbose_name="الزام به تغییر رمز عبور",
            ),
        ),
    ]
