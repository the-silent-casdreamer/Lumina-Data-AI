import os
import django
from django.core.management import call_command

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User
from web_core.models import CareerTemplate, UserProfile

def initialize():
    print("--- Iniciando Inicialización de Base de Datos ---")
    
    # 1. Gestionar Superusuario
    # Prioridad: admin/admin123 como solicitó el usuario
    username = 'admin'
    password = 'admin123'
    email = 'admin@donbosco.edu'
    
    user, created = User.objects.get_or_create(username=username, defaults={'email': email, 'is_superuser': True, 'is_staff': True})
    
    if created or user.username == 'admin':
        user.set_password(password)
        user.is_superuser = True
        user.is_staff = True
        user.save()
        UserProfile.objects.get_or_create(user=user, defaults={'hierarchy': 'ADMIN', 'document_number': '123456'})
        print(f"Superusuario '{username}' configurado con éxito. Clave: {password}")
    
    # 2. Sembrar Programas (CareerTemplate)
    programas_data = [
        {"name": "COCINA", "profile": "Experto en artes culinarias y gestión de cocina.", "plan": "Módulo 1: Higiene, Módulo 2: Técnicas de Corte, Módulo 3: Cocina Internacional"},
        {"name": "LOGÍSTICA", "profile": "Especialista en cadena de suministro y almacenes.", "plan": "Módulo 1: Inventarios, Módulo 2: Transporte, Módulo 3: Distribución"},
        {"name": "SISTEMAS", "profile": "Técnico en mantenimiento y desarrollo de software.", "plan": "Módulo 1: Hardware, Módulo 2: Redes, Módulo 3: Programación"},
        {"name": "MECÁNICA", "profile": "Técnico en mantenimiento automotriz.", "plan": "Módulo 1: Motores, Módulo 2: Frenos, Módulo 3: Electricidad"},
        {"name": "CONFECCIÓN", "profile": "Experto en diseño y producción textil.", "plan": "Módulo 1: Patronaje, Módulo 2: Costura, Módulo 3: Acabados"},
        {"name": "SOFTWARE", "profile": "Especialista en desarrollo de aplicaciones y bases de datos.", "plan": "Módulo 1: Lógica, Módulo 2: Backend, Módulo 3: Frontend"},
    ]

    print("Verificando programas...")
    for prog in programas_data:
        obj, created = CareerTemplate.objects.get_or_create(
            name=prog["name"],
            defaults={
                "occupational_profile": prog["profile"],
                "study_plan": prog["plan"]
            }
        )
        if created:
            print(f"Programa creado: {prog['name']}")
    
    print("--- Inicialización Completada ---")

if __name__ == "__main__":
    try:
        initialize()
    except Exception as e:
        print(f"[ERROR] No se pudo inicializar la base de datos: {e}")
