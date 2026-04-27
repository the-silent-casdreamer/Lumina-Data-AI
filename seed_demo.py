import os
import django
import json

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from web_core.models import AIDatasetReport, AIDatasetRow
from django.contrib.auth.models import User

def seed():
    user = User.objects.first()
    if not user:
        print("No user found")
        return

    # Create or Get Report
    report, created = AIDatasetReport.objects.get_or_create(
        id=1,
        defaults={
            'uploaded_by': user,
            'filename': 'DEMO_IMPACTO_2026.xlsx',
            'columns': ['Mes', 'Estudiantes', 'Cursos', 'Satisfaccion'],
            'ai_analysis_json': {
                'tema': 'Impacto Educativo 2026',
                'estadísticas': ['95% Asistencia', '40 nuevos cursos', '4.8/5 Satisfacción'],
                'conclusion': 'La tendencia muestra un crecimiento sostenido en la zona de Robledo.',
                'grafica_sugerida': {'eje_x': 'Mes', 'eje_y': 'Estudiantes', 'tipo': 'line'},
                'provider': 'Gemini (Semilla de Datos)'
            }
        }
    )
    
    if not created:
        report.columns = ['Mes', 'Estudiantes', 'Cursos', 'Satisfaccion']
        report.save()

    # Clear old rows
    report.rows.all().delete()

    # Add dummy rows
    data = [
        {'Mes': 'Enero', 'Estudiantes': 450, 'Cursos': 12, 'Satisfaccion': 4.5},
        {'Mes': 'Febrero', 'Estudiantes': 480, 'Cursos': 15, 'Satisfaccion': 4.6},
        {'Mes': 'Marzo', 'Estudiantes': 520, 'Cursos': 18, 'Satisfaccion': 4.8},
        {'Mes': 'Abril', 'Estudiantes': 600, 'Cursos': 22, 'Satisfaccion': 4.9},
    ]

    for d in data:
        AIDatasetRow.objects.create(report=report, row_data=d)

    print(f"Seeding completed. Report ID: {report.id} now has {report.rows.count()} rows.")

if __name__ == "__main__":
    seed()
