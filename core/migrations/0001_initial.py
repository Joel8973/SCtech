from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name='Publicacion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('seccion', models.CharField(choices=[
                    ('videos', 'Videos educativos'),
                    ('podcasts', 'Pódcasts'),
                    ('noticias', 'Noticias'),
                    ('actividades', 'Actividades'),
                ], max_length=12)),
                ('titulo', models.CharField(max_length=180)),
                ('slug', models.SlugField(max_length=180, unique=True)),
                ('resumen', models.CharField(max_length=350)),
                ('contenido', models.TextField(blank=True)),
                ('enlace', models.URLField(blank=True)),
                ('publicada', models.BooleanField(db_index=True, default=False)),
                ('creada', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['-creada', '-pk'],
                'verbose_name': 'publicación',
                'verbose_name_plural': 'publicaciones',
            },
        ),
    ]
