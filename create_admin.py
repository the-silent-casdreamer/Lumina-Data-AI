import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User

def create_superuser():
    username = os.environ.get('ADMIN_USERNAME', 'admin')
    email = os.environ.get('ADMIN_EMAIL', 'admin@example.com')
    password = os.environ.get('ADMIN_PASSWORD', 'admin123')

    if not User.objects.filter(username=username).exists():
        user = User.objects.create_superuser(username=username, email=email, password=password)
        print(f"Superusuario '{username}' creado exitosamente.")
        
        # Opcional: configurar perfil si existe
        if hasattr(user, 'profile'):
            user.profile.hierarchy = 'ADMIN'
            user.profile.save()
    else:
        print(f"Superusuario '{username}' ya existe.")

if __name__ == '__main__':
    create_superuser()
