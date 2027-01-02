from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0100_botm_optional_entries')]
    operations = [migrations.AddField(model_name='challengeprompt', name='is_optional',
                                     field=models.BooleanField(default=False))]
