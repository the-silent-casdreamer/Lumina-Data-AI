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
    
    # 2. Sembrar Programas (CareerTemplate) - Datos extraídos de capturas locales
    programas_data = [
        {
            "name": "ANÁLISIS Y DESARROLLO DE SOFTWARE",
            "profile": "El egresado está capacitado para analizar, diseñar, desarrollar e implementar soluciones de software siguiendo estándares internacionales.",
            "plan": "Módulo 1: Lógica de Programación, Módulo 2: Bases de Datos, Módulo 3: Desarrollo Web y Móvil."
        },
        {
            "name": "ASISTENCIA ADMINISTRATIVA",
            "profile": "El egresado como Auxiliar Administrativo elabora documentos conforme a la normatividad, aplica ergonomía laboral, organiza reuniones y atiende clientes eficientemente.",
            "plan": "COMPETENCIAS ESPECÍFICAS: -Elaborar documentos de acuerdo con normas técnicas -Organizar reuniones administrativas de acuerdo con técnicas de planeación."
        },
        {
            "name": "COCINA Y GASTRONOMÍA",
            "profile": "El egresado del Técnico Laboral en Cocina posee competencias para preparar y planear menús, supervisar personal y gestionar recursos.",
            "plan": "COMPETENCIAS ESPECÍFICAS -Administrar la producción de alimentos de acuerdo con procedimientos técnicos. -Preparar alimentos según receta estándar."
        },
        {
            "name": "CONTABILIDAD Y FINANZAS",
            "profile": "El egresado en Auxiliar Contable identifica tipos de sociedad legalmente constituidas y responsabilidades tributarias en Colombia, elabora estados financieros aplicando el PUC.",
            "plan": "COMPETENCIAS ESPECÍFICAS: -Manejar recursos financieros de acuerdo con normativa y manual operativo. -Elaborar informes financieros."
        },
        {
            "name": "FABRICACIÓN DE MOBILIARIO",
            "profile": "El egresado del programa Técnico Laboral por Competencias en Producción de Mobiliario opera maquinaria para el mecanizado de madera, realiza enchapado.",
            "plan": "COMPETENCIAS ESPECÍFICAS: -Operar máquinas de carpintería de acuerdo con técnicas de mecanizado. -Preparar superficies de Madera."
        },
        {
            "name": "LOGÍSTICA",
            "profile": "El egresado del programa Técnico Laboral en Auxiliar Logístico de Almacén y Bodega está capacitado para aplicar procesos de recibo y despacho, inspeccionar y registrar mercancías.",
            "plan": "COMPETENCIAS ESPECÍFICAS: -Despachar mercancía según métodos de preparación de pedidos y sistema de gestión."
        },
        {
            "name": "MECÁNICA AUTOMOTRIZ",
            "profile": "El egresado del programa Técnico Laboral como Mecánico de Vehículos Automotores está capacitado para inspeccionar, sincronizar, ajustar, instalar, reparar y reemplazar componentes.",
            "plan": "COMPETENCIAS ESPECÍFICAS: -Acondicionar vehículos de acuerdo con procedimientos de mantenimiento preventivo y normativas."
        },
        {
            "name": "MERCADEO Y VENTAS",
            "profile": "El egresado del programa Técnico Laboral en Auxiliar de Mercadeo y Ventas analiza y proyecta mercados según categorías de producto y comportamiento del consumidor.",
            "plan": "COMPETENCIAS ESPECÍFICAS: -Proyectar el mercado según segmentos y métodos de pronóstico."
        },
        {
            "name": "TÉCNICO LABORAL DE MÁQUINAS Y HERRAMIENTAS",
            "profile": "El egresado del programa Técnico Laboral por Competencias en Operación de Máquinas y Herramientas está capacitado para interpretar planos, operar máquinas y herramientas.",
            "plan": "COMPETENCIAS ESPECÍFICAS - Operar equipos de magnitud dimensional de acuerdo con los procedimientos medición."
        },
        {
            "name": "COCINA",
            "profile": "Experto en artes culinarias y gestión de cocina.",
            "plan": "Módulo 1: Higiene, Módulo 2: Técnicas de Corte, Módulo 3: Cocina Internacional"
        },
        {
            "name": "SISTEMAS",
            "profile": "Técnico en mantenimiento y desarrollo de software.",
            "plan": "Módulo 1: Hardware, Módulo 2: Redes, Módulo 3: Programación"
        },
        {
            "name": "CONFECCIÓN",
            "profile": "Experto en diseño y producción textil.",
            "plan": "Módulo 1: Patronaje, Módulo 2: Costura, Módulo 3: Acabados"
        }
    ]

    print("Verificando programas técnicos...")
    for prog in programas_data:
        obj, created = CareerTemplate.objects.update_or_create(
            name=prog["name"],
            defaults={
                "occupational_profile": prog["profile"],
                "study_plan": prog["plan"]
            }
        )
        if created:
            print(f"Programa creado: {prog['name']}")
        else:
            print(f"Programa actualizado: {prog['name']}")
    
    print("--- Inicialización Completada ---")

if __name__ == "__main__":
    try:
        initialize()
    except Exception as e:
        print(f"[ERROR] No se pudo inicializar la base de datos: {e}")
