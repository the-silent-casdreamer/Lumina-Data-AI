from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):
    DOC_TYPES = [
        ('TI', 'Tarjeta de Identidad'),
        ('CC', 'Cédula de Ciudadanía'),
        ('CE', 'Cédula de Extranjería'),
    ]
    HIERARCHY_CHOICES = [
        ('ADMIN', 'Admin'),
        ('ADMINISTRATIVO', 'Administrativo'),
        ('ESTUDIANTE', 'Estudiante'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    document_type = models.CharField(max_length=2, choices=DOC_TYPES, default='CC')
    document_number = models.CharField(max_length=20)
    hierarchy = models.CharField(max_length=20, choices=HIERARCHY_CHOICES, default='ESTUDIANTE')

    def __str__(self):
        return f"{self.user.username} - {self.document_type} {self.document_number}"

class SystemMessage(models.Model):
    TARGET_RANKS = [
        ('ALL', 'Para Todos los Rangos'),
        ('ESTUDIANTE', 'Solo Estudiantes'),
        ('ADMINISTRATIVO', 'Solo Administrativos'),
        ('ADMIN', 'Solo Administradores'),
    ]
    content = models.TextField(default="Bienvenido a Ciudad Don Bosco. Actualmente no hay comunicados.")
    target_rank = models.CharField(max_length=20, choices=TARGET_RANKS, default='ALL')
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Mensaje Global del Sistema"

class DirectMessage(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='direct_messages')
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Mensaje de {self.sender.username} para {self.target_user.username}"


class AIDatasetReport(models.Model):
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    filename = models.CharField(max_length=255)
    columns = models.JSONField(default=list, help_text="Lista de nombres de las columnas")
    sheets_metadata = models.JSONField(default=dict, help_text="Información de pestañas (hojas) del Excel")
    ai_analysis_json = models.JSONField(default=dict, help_text="Configuración sugerida y estadísticas")
    status = models.CharField(max_length=20, default='COMPLETO', help_text="Estado del análisis (PENDIENTE, ERROR, COMPLETO)")

    def __str__(self):
        return f"Reporte IA - {self.filename} ({self.uploaded_at.strftime('%Y-%m-%d %H:%M')})"

class AIDatasetRow(models.Model):
    report = models.ForeignKey(AIDatasetReport, on_delete=models.CASCADE, related_name='rows')
    row_data = models.JSONField(default=dict)
    sheet_name = models.CharField(max_length=150, default='Sheet1', db_index=True)
    excel_row_index = models.IntegerField(default=0, db_index=True, help_text="Índice de la fila original en el Excel")
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['excel_row_index', 'id']
        indexes = [
            models.Index(fields=['report', 'sheet_name', 'is_active', 'excel_row_index']),
        ]

    def __str__(self):
        return f"Fila {self.excel_row_index} en {self.report.filename} - ID {self.id}"


class CareerTemplate(models.Model):
    name = models.CharField(max_length=150, unique=True, help_text="Ejemplo: COCINA, LOGÍSTICA, SISTEMAS")
    occupational_profile = models.TextField(help_text="Perfil ocupacional estándar de esta carrera", blank=True, null=True)
    study_plan = models.TextField(help_text="Plan de estudios estándar para esta carrera", blank=True, null=True)
    
    def __str__(self):
        return self.name

class StudentResume(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='resumes')
    career = models.ForeignKey(CareerTemplate, on_delete=models.SET_NULL, null=True, blank=True)
    resume_data = models.JSONField(default=dict, help_text="Todos los datos de la hoja de vida (experiencia, etc)")
    is_approved = models.BooleanField(default=False, help_text="Aprobado por el administrador")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"CV de {self.student.username} ({self.created_at.strftime('%Y-%m-%d')})"
