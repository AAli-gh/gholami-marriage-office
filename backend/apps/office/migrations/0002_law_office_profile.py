from django.db import migrations, models


def rename_default_profile(apps, schema_editor):
    OfficeProfile = apps.get_model("office", "OfficeProfile")
    OfficeProfile.objects.filter(pk=1, display_name="دفتر ازدواج غلامی").update(
        display_name="دفتر وکالت غلامی"
    )


class Migration(migrations.Migration):
    dependencies = [("office", "0001_initial")]

    operations = [
        migrations.AlterField(
            model_name="officeprofile",
            name="display_name",
            field=models.CharField(default="دفتر وکالت غلامی", max_length=180),
        ),
        migrations.AlterModelOptions(
            name="officeprofile",
            options={
                "verbose_name": "اطلاعات دفتر حقوقی",
                "verbose_name_plural": "اطلاعات دفتر حقوقی",
            },
        ),
        migrations.RunPython(rename_default_profile, migrations.RunPython.noop),
    ]
