from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0002_alter_category_id_alter_contactmessage_id_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='SiteProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(default='Skillployment Edtech Consult Ltd', max_length=160)),
                ('short_name', models.CharField(default='Skillployment', max_length=80)),
                ('tagline', models.CharField(blank=True, default='Empowering People · Transforming Learning · Building Futures', max_length=220)),
                ('phone', models.CharField(blank=True, default='+2347066660291', max_length=40)),
                ('email', models.EmailField(blank=True, default='skillployment1@gmail.com', max_length=254)),
                ('address', models.CharField(blank=True, default='Office Room 9, Commissioner Lodge Road, G.R.A., Ilorin, Kwara State, Nigeria', max_length=255)),
                ('whatsapp', models.CharField(blank=True, default='2347066660291', max_length=30)),
                ('linkedin', models.URLField(blank=True, default='https://linkedin.com/in/nuhu-kehinde-muritala-4937166b')),
                ('hero_eyebrow', models.CharField(blank=True, default='SKILLPLOYMENT EDTECH CONSULT LTD', max_length=120)),
                ('hero_title', models.CharField(blank=True, default='Empowering People. Transforming Learning. Building Futures.', max_length=240)),
                ('hero_description', models.TextField(blank=True, default='We connect skills, technology and employment through research-informed training and educational technology solutions designed for people and institutions.')),
                ('hero_proof', models.CharField(blank=True, default='Incorporated in Nigeria · Based in Ilorin, Kwara State', max_length=200)),
                ('hero_image_url', models.URLField(blank=True, help_text='Optional externally hosted image URL. Use durable object storage for production media.')),
                ('hero_image_alt', models.CharField(blank=True, default='Skillployment — learning, digital skills and technology', max_length=180)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={'verbose_name': 'site profile', 'verbose_name_plural': 'site profile'},
        ),
        migrations.CreateModel(
            name='MediaAsset',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120)),
                ('url', models.URLField()),
                ('alt_text', models.CharField(blank=True, max_length=180)),
                ('notes', models.CharField(blank=True, max_length=240)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='AdminAuditLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action', models.CharField(choices=[('create', 'Created'), ('update', 'Updated'), ('delete', 'Deleted'), ('access', 'Access')], max_length=10)),
                ('section', models.CharField(max_length=60)),
                ('object_label', models.CharField(blank=True, max_length=180)),
                ('detail', models.CharField(blank=True, max_length=255)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('actor', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='skillployment_admin_actions', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at']},
        ),
    ]
