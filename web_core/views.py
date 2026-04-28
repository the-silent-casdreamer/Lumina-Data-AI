from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponseForbidden
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
import pandas as pd
import io
import json
from .forms import CustomSignUpForm, CustomUserEditForm
from .models import SystemMessage, AIDatasetReport, AIDatasetRow
from .ai_engine import AIEngine
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.urls import reverse

import os

# Configuración del Ejército de IA
AI_ARMY = AIEngine(
    gemini_key=os.environ.get("GEMINI_API_KEY", ""),
    cohere_key=os.environ.get("COHERE_API_KEY", ""),
    groq_key=os.environ.get("GROQ_API_KEY", ""),
    xai_key=os.environ.get("XAI_API_KEY", "")
)

def get_col_letter(n):
    """Helper para letras de columnas tipo Excel (1 -> A, 2 -> B...)"""
    string = ""
    while n > 0:
        n, remainder = divmod(n - 1, 26)
        string = chr(65 + remainder) + string
    return string

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    messages.success(request, f"¡Sesión iniciada con éxito! Bienvenido(a) {user.username}")

def home_view(request):
    """Renderiza la página principal o te lleva al dashboard si estás logueado"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'home.html')

def api_status_view(request):
    """Devuelve el estado del sistema en formato JSON."""
    return JsonResponse({'status': 'online'})

def signup_view(request):
    """Maneja el registro de nuevos usuarios con el formulario extendido."""
    if request.method == 'POST':
        form = CustomSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user) # Auto-login tras registro
            messages.success(request, "¡Registro Exitoso! Has ingresado al portal.")
            return redirect('/dashboard/')
    else:
        form = CustomSignUpForm()
    return render(request, 'registration/signup.html', {'form': form})

@login_required
def dashboard_router(request):
    """Redirige al usuario logueado según su rol y carga la info de base de datos."""
    if request.GET.get('password_changed'):
        messages.success(request, "¡Tu contraseña de seguridad ha sido actualizada exitosamente!")
        return redirect('dashboard')
        
    # Instanciamos o recuperamos el mensaje global
    message_obj, created = SystemMessage.objects.get_or_create(id=1)
    edit_form = CustomUserEditForm(instance=request.user)
    
    if request.user.is_staff or request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.hierarchy in ['ADMIN', 'ADMINISTRATIVO']):
        # Optimizamos el acceso a perfiles
        users = User.objects.all().select_related('profile').order_by('-date_joined')
        
        estudiantes = []
        administrativos = []
        for u in users:
            if hasattr(u, 'profile') and u.profile and u.profile.hierarchy == 'ESTUDIANTE':
                estudiantes.append(u)
            else:
                administrativos.append(u)
                
        ai_reports = AIDatasetReport.objects.all().order_by('-uploaded_at')
        
        # Recuperamos todas las CVs ordenadas por programa para agruparlas
        from .models import StudentResume, CareerTemplate
        resumes = StudentResume.objects.all().select_related('student', 'career').order_by('career__name', '-created_at')
        careers = CareerTemplate.objects.all().order_by('name')
        
        return render(request, 'dashboard/admin_dashboard.html', {
            'users': users, 
            'estudiantes': estudiantes,
            'administrativos': administrativos,
            'sys_message': message_obj,
            'edit_form': edit_form,
            'ai_reports': ai_reports,
            'resumes': resumes,
            'careers': careers
        })
    else:
        # Check system message target
        show_message = True
        if message_obj.target_rank != 'ALL':
            if hasattr(request.user, 'profile'):
                if request.user.profile.hierarchy != message_obj.target_rank:
                    show_message = False
            else:
                show_message = False
                
        return render(request, 'dashboard/user_dashboard.html', {
            'sys_message': message_obj if show_message else None,
            'edit_form': edit_form
        })

@login_required
def analyze_excel_view(request):
    """Motor de Ingestión 1000% Original: Captura todas las hojas y mantiene formato exacto A-Z."""
    if not request.user.is_staff and not request.user.is_superuser:
        return HttpResponseForbidden("Acceso denegado")
        
    if request.method == 'POST' and request.FILES.get('excel_file'):
        file = request.FILES['excel_file']
        file_name = file.name
        
        try:
            # 1. Motor de Ingestión Optimizado: Carga secuencial por hoja (Evita congelamientos)
            file.seek(0)
            if file_name.endswith('.csv'):
                sheets_dict = {file_name: pd.read_csv(file, header=None)}
                wb = None
            else:
                wb = pd.ExcelFile(file)
                sheets_dict = {name: None for name in wb.sheet_names} # Placeholder para iterar

            # 2. Re-estructurar Reporte
            report = AIDatasetReport.objects.create(
                uploaded_by=request.user,
                filename=file_name
            )

            sheets_metadata = {}
            total_processed = 0

            # Procesamos hoja por hoja para liberar RAM instantáneamente
            for sheet_name in sheets_dict.keys():
                if wb:
                    df_raw = wb.parse(sheet_name, header=None)
                else:
                    df_raw = sheets_dict[sheet_name]
                
                sheet_name_clean = str(sheet_name).strip()
                
                # Determinar columnas A, B, C...
                max_cols = len(df_raw.columns)
                col_letters = [get_col_letter(i+1) for i in range(max_cols)]
                
                sheets_metadata[sheet_name_clean] = {
                    "columns": col_letters,
                    "row_count": len(df_raw)
                }

                # Ingestión de Filas en Lotes por Hoja
                rows_to_create_sheet = []
                for idx, row in df_raw.iterrows():
                    row_dict = {}
                    for col_idx, val in enumerate(row):
                        key = col_letters[col_idx]
                        
                        # ── LIMPIEZA Y SERIALIZACIÓN PARA JSON (Preservando Tipos) ──
                        if pd.isna(val):
                            val = None
                        elif isinstance(val, str):
                            val = val.strip()
                        elif hasattr(val, 'isoformat'): # Maneja Timestamps y Datetime
                            val = val.isoformat()
                        elif hasattr(val, 'item'): # Maneja tipos de NumPy (int64, float64)
                            val = val.item()
                        elif isinstance(val, (pd.Timestamp, pd.Period)):
                            val = str(val)
                            
                        row_dict[key] = val
                    
                    rows_to_create_sheet.append(AIDatasetRow(
                        report=report,
                        sheet_name=sheet_name_clean,
                        row_data=row_dict,
                        excel_row_index=idx
                    ))
                    
                    # Guardado parcial si la hoja es gigantesca (Nitro-Flush)
                    if len(rows_to_create_sheet) >= 2000:
                        AIDatasetRow.objects.bulk_create(rows_to_create_sheet, batch_size=500)
                        total_processed += len(rows_to_create_sheet)
                        rows_to_create_sheet = []

                if rows_to_create_sheet:
                    AIDatasetRow.objects.bulk_create(rows_to_create_sheet, batch_size=500)
                    total_processed += len(rows_to_create_sheet)
                
                # Liberar memoria de la hoja actual
                del df_raw

            # 3. Finalizar Reporte
            first_sheet = list(sheets_metadata.keys())[0] if sheets_metadata else "Sheet1"
            report.columns = sheets_metadata.get(first_sheet, {}).get("columns", [])
            report.sheets_metadata = sheets_metadata
            report.save()

            messages.success(request, f"💎 Ingestión de '{file_name}' Exitosa con PUREZA TOTAL. {len(sheets_metadata)} hojas y {total_processed} registros indexados.")
            return redirect('report_detail', report_id=report.id)

        except Exception as e:
            messages.error(request, f"Error en motor de pureza: {str(e)[:400]}")

    return redirect('dashboard')




@login_required
def toggle_admin_view(request, user_id):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Solo el Superusuario puede otorgar roles de administrador.")
    
    target_user = get_object_or_404(User, id=user_id)
    if target_user != request.user:
        target_user.is_staff = not target_user.is_staff
        target_user.save()
        messages.success(request, f"Permisos administrativos de {target_user.username} modificados.")
    return redirect('dashboard')

@login_required
def toggle_super_view(request, user_id):
    if not request.user.is_superuser:
        return redirect('dashboard')
    target = get_object_or_404(User, id=user_id)
    if target != request.user:
        target.is_superuser = not target.is_superuser
        if target.is_superuser:
            target.is_staff = True
        target.save()
        status = "Párametros de Súper Administrador concedidos" if target.is_superuser else "Poder absoluto retirado"
        messages.warning(request, f"{status} para {target.username}")
    return redirect('dashboard')

@login_required
def soft_delete_view(request, user_id):
    if not request.user.is_superuser:
        return redirect('dashboard')
    target = get_object_or_404(User, id=user_id)
    if target != request.user:
        target.is_active = False
        target.save()
        messages.error(request, f"La cuenta de {target.username} ha sido borrada.")
    return redirect('dashboard')

@login_required
def restore_user_view(request, user_id):
    if not request.user.is_superuser:
        return redirect('dashboard')
    target = get_object_or_404(User, id=user_id)
    target.is_active = True
    target.save()
    messages.success(request, f"La cuenta de {target.username} ha sido restaurada con éxito.")
    return redirect('dashboard')

@login_required
def hard_delete_user_view(request, user_id):
    if not request.user.is_superuser:
        return redirect('dashboard')
    target = get_object_or_404(User, id=user_id)
    if target != request.user:
        target.delete()
        messages.error(request, "Cuenta ELIMINADA Definitivamente (Hard Delete).")
    return redirect('dashboard')

@login_required
def update_hierarchy_view(request, user_id):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Solo el Superusuario puede modificar jerarquías.")
    
    if request.method == 'POST':
        hierarchy = request.POST.get('hierarchy')
        target_user = get_object_or_404(User, id=user_id)
        if hasattr(target_user, 'profile'):
            # Validate choice
            if any(hierarchy == choice[0] for choice in target_user.profile.HIERARCHY_CHOICES):
                target_user.profile.hierarchy = hierarchy
                target_user.profile.save()
                messages.success(request, f"Cargo de {target_user.username} actualizado a {target_user.profile.get_hierarchy_display()}.")
    return redirect('dashboard')

@login_required
def update_message_view(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("Solo administradores pueden modificar el mensaje del sistema.")
    
    if request.method == 'POST':
        content = request.POST.get('content', '')
        target_rank = request.POST.get('target_rank', 'ALL')
        message_obj, created = SystemMessage.objects.get_or_create(id=1)
        message_obj.content = content
        message_obj.target_rank = target_rank
        message_obj.save()
        messages.success(request, "¡Anuncio Oficial Actualizado y Destinado a " + target_rank + "!")
        return redirect('dashboard')
    return redirect('dashboard')

@login_required
def report_detail_view(request, report_id):
    """Muestra el dashboard interactivo de un dataset específico."""
    if not request.user.is_staff and not request.user.is_superuser:
        return HttpResponseForbidden("Acceso denegado")
    
    report = get_object_or_404(AIDatasetReport, id=report_id)
    
    # Manejar Pestañas (Hoja activa)
    sheets = list(report.sheets_metadata.keys()) if report.sheets_metadata else ['Sheet1']
    active_sheet = request.GET.get('sheet', sheets[0])
    if active_sheet not in sheets: active_sheet = sheets[0]
    
    # Columnas de la hoja activa
    active_columns = report.sheets_metadata.get(active_sheet, {}).get('columns', report.columns)

    # ── Identificar etiquetas de cabecera (Fila 1 del Excel) ──
    header_row = report.rows.filter(sheet_name=active_sheet, excel_row_index=0).first()
    header_labels = header_row.row_data if header_row else {}

    # ── Sistema de Filtrado Avanzado (Server-Side) ──
    query = request.GET.get('q', '').strip()
    
    # ── Nitro-Query: Optimización de nivel base para 10,000+ registros ──
    base_queryset = report.rows.filter(is_active=True, sheet_name=active_sheet).only('id', 'excel_row_index', 'row_data').order_by('excel_row_index')
    
    active_qs = base_queryset
    if query:
        active_qs = base_queryset.filter(row_data__icontains=query)

    # ── Paginación de Alto Volumen (Capacidad 10,000+ registros) ──
    page = request.GET.get('page', 1)
    page_size = int(request.GET.get('size', 100))
    paginator = Paginator(active_qs, page_size)
    
    try:
        active_rows = paginator.page(page)
    except PageNotAnInteger:
        active_rows = paginator.page(1)
    except EmptyPage:
        active_rows = paginator.page(paginator.num_pages)
    
    # Limitamos la carga de eliminados y sugerencias para no saturar la RAM del navegador
    deleted_rows = report.rows.filter(is_active=False, sheet_name=active_sheet).only('id', 'excel_row_index', 'row_data').order_by('excel_row_index')[:50]
    
    # Salvaguarda para el JSON de IA (evita archivos de cientos de MB)
    suggestion = report.ai_analysis_json.get('grafica_sugerida', None)
    ai_suggestion_json = json.dumps(suggestion) if suggestion else "{}"

    # Optimizamos la obtención del header para la tabla principal
    first_row = report.rows.filter(sheet_name=active_sheet, excel_row_index=0).values('row_data').first()
    header_labels = first_row['row_data'] if first_row else {}

    return render(request, 'dashboard/report_detail.html', {
        'report': report,
        'active_rows': active_rows,
        'deleted_rows': deleted_rows,
        'ai_suggestion_json': ai_suggestion_json,
        'sheets': sheets,
        'active_sheet': active_sheet,
        'active_columns': active_columns,
        'header_labels': header_labels
    })

@login_required
def export_report_excel(request, report_id):
    """Exporta el dataset editado de vuelta a un archivo Excel (.xlsx) con pureza total."""
    if not request.user.is_staff and not request.user.is_superuser:
        return HttpResponseForbidden()
    
    report = get_object_or_404(AIDatasetReport, id=report_id)
    sheets = list(report.sheets_metadata.keys()) if report.sheets_metadata else ['Sheet1']
    
    output = io.BytesIO()
    # Usamos pd.ExcelWriter con openpyxl para crear múltiples hojas
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        for sheet_name in sheets:
            # Recuperamos todas las filas de esta hoja ordenadas
            rows_queryset = report.rows.filter(is_active=True, sheet_name=sheet_name).order_by('excel_row_index')
            
            data = []
            cols = report.sheets_metadata.get(sheet_name, {}).get('columns', report.columns)
            
            for r in rows_queryset:
                # Reconstruimos la fila asegurando el orden de las columnas
                row_dict = {c: r.row_data.get(c) for c in cols}
                data.append(row_dict)
            
            if data:
                df = pd.DataFrame(data)
                # Exportamos SIN cabeceras (header=False) porque la Fila 1 ya está en los datos
                # y SIN el índice de pandas.
                df.to_excel(writer, sheet_name=sheet_name[:31], index=False, header=False)
            else:
                # Si no hay datos, creamos una hoja vacía
                pd.DataFrame().to_excel(writer, sheet_name=sheet_name[:31])
                
    output.seek(0)
    from django.http import HttpResponse
    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    # Sanitizar nombre de archivo para la descarga
    clean_filename = report.filename.replace(' ', '_')
    response['Content-Disposition'] = f'attachment; filename="EDITADO_{clean_filename}"'
    return response

@login_required
def edit_dataset_row(request, row_id):
    """Edición inline AJAX de una celda de fila."""
    if not request.user.is_staff and not request.user.is_superuser:
        return JsonResponse({'error': 'Acceso denegado'}, status=403)
    if request.method == 'POST':
        row = get_object_or_404(AIDatasetRow, id=row_id)
        try:
            data = json.loads(request.body)
            field = data.get('field')
            value = data.get('value', '')
            if field is not None:
                row.row_data[field] = value if value != '' else None
                row.save()
                return JsonResponse({'success': True, 'value': value})
            return JsonResponse({'error': 'Campo no especificado'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Método no permitido'}, status=405)

@login_required
def add_dataset_row(request, report_id):
    """Agrega una fila manual respetando la hoja activa y el orden secuencial."""
    if not request.user.is_staff and not request.user.is_superuser:
        return HttpResponseForbidden()
    
    report = get_object_or_404(AIDatasetReport, id=report_id)
    sheet_name = request.POST.get('sheet_name', 'Sheet1')
    
    if request.method == 'POST':
        active_columns = report.sheets_metadata.get(sheet_name, {}).get('columns', report.columns)
        new_row_data = {}
        for col in active_columns:
            new_row_data[col] = request.POST.get(col) or None
        
        # Determinamos el siguiente índice de fila
        last_row = report.rows.filter(sheet_name=sheet_name).order_by('-excel_row_index').first()
        new_index = (last_row.excel_row_index + 1) if last_row else 0
        
        AIDatasetRow.objects.create(
            report=report,
            sheet_name=sheet_name,
            row_data=new_row_data,
            excel_row_index=new_index
        )
        messages.success(request, f"¡Nuevo registro añadido a la hoja '{sheet_name}'!")
    
    return redirect(f"{reverse('report_detail', args=[report.id])}?sheet={sheet_name}")

@login_required
def delete_dataset_row(request, row_id):
    """Soft-delete de una fila."""
    row = get_object_or_404(AIDatasetRow, id=row_id)
    report_id = row.report.id
    row.is_active = False
    row.save()
    messages.warning(request, "Fila movida a la papelera del reporte.")
    return redirect('report_detail', report_id=report_id)

@login_required
def restore_dataset_row(request, row_id):
    """Restaura una fila de la papelera."""
    row = get_object_or_404(AIDatasetRow, id=row_id)
    report_id = row.report.id
    row.is_active = True
    row.save()
    messages.success(request, "Fila restaurada exitosamente.")
    return redirect('report_detail', report_id=report_id)

@login_required
def hard_delete_dataset_row(request, row_id):
    """Eliminado definitivo de una fila."""
    row = get_object_or_404(AIDatasetRow, id=row_id)
    report_id = row.report.id
    row.delete()
    messages.error(request, "Fila eliminada permanentemente.")
    return redirect('report_detail', report_id=report_id)

@login_required
def manual_report_view(request):
    """Permite al admin registrar un reporte con datos manuales sin Excel."""
    if not request.user.is_staff and not request.user.is_superuser:
        return HttpResponseForbidden("Acceso denegado")
        
    if request.method == 'POST':
        tema = request.POST.get('tema', 'Reporte Sin Título')
        campos = request.POST.get('campos', '').split(',')
        stats = [
            request.POST.get('stat1', ''),
            request.POST.get('stat2', ''),
            request.POST.get('stat3', '')
        ]
        filtros = request.POST.get('filtros', 'N/A')
        conclusion = request.POST.get('conclusion', 'N/A')
        
        # Limpiar listas
        campos = [c.strip() for c in campos if c.strip()]
        stats = [s.strip() for s in stats if s.strip()]
        
        # Estructura JSON igual a la de IA
        ai_data = {
            "tema": tema,
            "campos": campos,
            "estadisticas": stats,
            "filtros_sugeridos": filtros,
            "conclusion": conclusion
        }
        
        AIDatasetReport.objects.create(
            uploaded_by=request.user,
            filename="[Registro Manual]",
            ai_analysis_json=ai_data
        )
        messages.success(request, "¡Reporte Registrado Manualmente con Éxito!")
        
    return redirect('dashboard')

@login_required
def edit_profile_view(request):
    if request.method == 'POST':
        form = CustomUserEditForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "¡Tus datos personales han sido actualizados!")
        else:
            messages.error(request, "Error al actualizar perfil. Verifica los formatos.")
    return redirect('dashboard')

from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash

@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # Importante para mantener la sesión activa
            messages.success(request, "¡Tu contraseña ha sido actualizada con éxito!")
            return redirect('/dashboard/?password_changed=1')
        else:
            messages.error(request, "Por favor corrige los errores abajo.")
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'dashboard/change_password.html', {'form': form})

@login_required
def delete_report_view(request, report_id):
    """Elimina un reporte completo y sus filas asociadas."""
    if not request.user.is_superuser:
        return HttpResponseForbidden("Solo el Superusuario puede eliminar reportes completos.")
    
    report = get_object_or_404(AIDatasetReport, id=report_id)
    filename = report.filename
    report.delete()
    messages.error(request, f"El reporte '{filename}' ha sido eliminado definitivamente del sistema.")
    return redirect('dashboard')

@login_required
def refine_analysis_view(request, report_id):
    """Funcionalidad RESTAURADA: Permite a la IA profundizar o reparar el análisis."""
    if not request.user.is_staff and not request.user.is_superuser:
        return HttpResponseForbidden()
    
    report = get_object_or_404(AIDatasetReport, id=report_id)
    feedback = request.POST.get('feedback', '')
    
    try:
        # Preparar contexto para la IA
        active_rows = report.rows.filter(is_active=True).order_by('-created_at')[:20]
        buffer = io.StringIO()
        pd.DataFrame([r.row_data for r in active_rows]).to_csv(buffer, index=False)
        sample_data = buffer.getvalue()
        
        # Llamar a la IA Army para refinamiento
        new_analysis, provider = AI_ARMY.analyze_dataset(
            filename=report.filename,
            columns=report.columns,
            rows_sample=sample_data,
            stats_summary=f"REINFORCEMENT REQUEST: {feedback}"
        )
        
        # Mezclar o reemplazar según sea necesario
        report.ai_analysis_json.update(new_analysis)
        report.ai_analysis_json['provider'] = f"{provider} (Refined)"
        report.status = "REFINADO"
        report.save()
        
        messages.success(request, f"✨ El análisis ha sido refinado por la IA siguiendo tus instrucciones: '{feedback}'")
    except Exception as e:
        messages.error(request, f"Error en refinamiento: {str(e)}")
        
    return redirect('report_detail', report_id=report.id)

# ═════════════════════════════════════════════════════════════════════════════
#  MÓDULO DE HOJAS DE VIDA (RESUMES)
# ═════════════════════════════════════════════════════════════════════════════

def get_sheet_stats_optimized(report, sheet):
    """Calcula estadísticas globales de una hoja sin saturar la RAM."""
    from collections import Counter
    rows_qs = report.rows.filter(is_active=True, sheet_name=sheet)
    col_names = report.sheets_metadata.get(sheet, {}).get('columns', report.columns)
    
    total_rows = 0
    col_counters = {}
    col_numeric_stats = {}
    
    # Streaming de registros
    for row_data in rows_qs.values_list('row_data', flat=True).iterator(chunk_size=1000):
        total_rows += 1
        for col in col_names:
            val = row_data.get(col)
            if val is None or val == '': continue
            try:
                num_val = float(val)
                if col not in col_numeric_stats:
                    col_numeric_stats[col] = {'min': num_val, 'max': num_val, 'sum': num_val, 'count': 1}
                else:
                    s = col_numeric_stats[col]
                    s['min'] = min(s['min'], num_val)
                    s['max'] = max(s['max'], num_val)
                    s['sum'] += num_val
                    s['count'] += 1
            except (ValueError, TypeError):
                if col not in col_counters: col_counters[col] = Counter()
                col_counters[col][str(val)] += 1
    
    # Formatear para resumen de IA o API
    summary = []
    columns_data = {}
    for col in col_names:
        if col in col_numeric_stats:
            s = col_numeric_stats[col]
            avg = s['sum'] / s['count']
            summary.append(f"Columna {col} (Numérica): Rango [{s['min']} a {s['max']}], Promedio {avg:.2f}")
            columns_data[col] = {'type': 'numeric', 'min': s['min'], 'max': s['max'], 'avg': avg}
        elif col in col_counters:
            top = dict(col_counters[col].most_common(5))
            summary.append(f"Columna {col} (Categórica): Valores frecuentes {top}")
            columns_data[col] = {'type': 'categorical', 'top_values': top}
            
    return {
        'total_rows': total_rows,
        'summary_text': "\n".join(summary),
        'columns_summary': columns_data
    }

@login_required
def ai_chat_view(request, report_id):
    """Procesador de Chat Interactivo con IA sobre el dataset."""
    if not request.user.is_staff and not request.user.is_superuser:
        return JsonResponse({'error': 'No autorizado'}, status=403)
        
    if request.method == 'POST':
        try:
            report = get_object_or_404(AIDatasetReport, id=report_id)
            data = json.loads(request.body)
            user_query = data.get('query', '')
            sheet = data.get('sheet', 'Sheet1')
            
            # ── SMART SAMPLING: Obtener una muestra con CONTENIDO REAL (Ignorar filas vacías iniciales) ──
            # Buscamos las primeras 50 filas y filtramos las que tengan datos sustanciales
            potential_rows = report.rows.filter(is_active=True, sheet_name=sheet).order_by('excel_row_index')[:50]
            valid_rows = []
            for r in potential_rows:
                # Una fila es válida si tiene al menos 3 columnas con datos o el 30% de las columnas
                filled_cols = [v for v in r.row_data.values() if v is not None and str(v).strip() != '']
                if len(filled_cols) >= 3:
                    valid_rows.append(r.row_data)
                if len(valid_rows) >= 20: break
            
            buffer = io.StringIO()
            pd.DataFrame(valid_rows if valid_rows else [r.row_data for r in potential_rows[:20]]).to_csv(buffer, index=False)
            sample_data = buffer.getvalue()
            
            # ── CONTEXTO GLOBAL: Resumen estadístico OPTIMIZADO ──
            stats = get_sheet_stats_optimized(report, sheet)
            stats_summary = stats['summary_text']

            # ── SMART HEADER DETECTION: Encontrar la fila que parece ser la cabecera ──
            # Buscamos la primera fila que tenga más del 50% de sus columnas llenas
            header_aliases = {}
            for r in potential_rows[:10]:
                filled = [v for v in r.row_data.values() if v is not None and str(v).strip() != '']
                if len(filled) >= (len(r.row_data) * 0.4):
                    header_aliases = r.row_data
                    break
            
            if not header_aliases:
                first_row = report.rows.filter(sheet_name=sheet, excel_row_index=0).values('row_data').first()
                header_aliases = first_row['row_data'] if first_row else {}

            # Consultar al cerebro de la IA con contexto de todas las hojas y estadísticas globales
            all_sheets = list(report.sheets_metadata.keys()) if report.sheets_metadata else [sheet]
            response_text, provider = AI_ARMY.chat_query(
                filename=report.filename,
                columns=report.sheets_metadata.get(sheet, {}).get('columns', report.columns),
                rows_sample=sample_data,
                user_query=user_query,
                all_sheets=all_sheets,
                stats_summary=stats_summary,
                column_aliases=header_aliases
            )
            
            return JsonResponse({'response': response_text, 'provider': provider})
        except Exception as e:
            # Telemetría de Error para diagnóstico profundo
            error_msg = str(e)
            with open('ai_error_log.txt', 'a', encoding='utf-8') as f:
                import datetime
                f.write(f"[{datetime.datetime.now()}] CHAT ERROR: {error_msg}\n")
            
            return JsonResponse({
                'response': f"<b>Error de Sincronización:</b> {error_msg[:200]}...",
                'provider': 'Sistema de Diagnóstico'
            })
            
    return JsonResponse({'error': 'Método no permitido'}, status=405)

@login_required
def ai_report_data_api(request, report_id):
    """API Nitro-Data: Recuperación ultra-veloz de registros usando .values() y optimización de índices."""
    report = get_object_or_404(AIDatasetReport, id=report_id)
    
    # Aseguramos que existan sheets_metadata
    meta = report.sheets_metadata or {}
    sheets = list(meta.keys()) if meta else ['Sheet1']
    
    raw_sheet = request.GET.get('sheet', sheets[0])
    active_sheet = raw_sheet.strip() if raw_sheet else sheets[0]
    
    page = int(request.GET.get('page', 1))
    size = int(request.GET.get('size', 100))
    query = request.GET.get('q', '').strip()
    
    # Usamos .values() para no instanciar objetos Django (mucho más rápido)
    rows_qs = report.rows.filter(is_active=True, sheet_name=active_sheet).order_by('excel_row_index')
    
    if query:
        rows_qs = rows_qs.filter(row_data__icontains=query)
        
    paginator = Paginator(rows_qs, size)
    
    try:
        page_obj = paginator.page(page)
    except:
        page_obj = paginator.page(1)
    
    # ── MÓDULO NITRO-STATS: Análisis global OPTIMIZADO para 10,000+ registros ──
    if request.GET.get('task') == 'stats':
        stats = get_sheet_stats_optimized(report, sheet)
        return JsonResponse({
            'total_rows': stats['total_rows'],
            'columns_summary': stats['columns_summary']
        })

    data = []
    for r in page_obj:
        row_dict = {
            'row_id': r.id,
            'excel_index': r.excel_row_index + 1,
        }
        # Purificamos los datos para el puente de gráficas (Nitro-Bridge)
        if isinstance(r.row_data, dict):
            for k, v in r.row_data.items():
                # Truncamos valores para que el JSON del bridge no sea masivo
                str_v = str(v)
                row_dict[k] = str_v[:150] + "..." if len(str_v) > 150 else v
        data.append(row_dict)
    
    columns = report.sheets_metadata.get(active_sheet, {}).get('columns', report.columns)
    
    # Optimizamos la obtención del header (una sola consulta)
    first_row = report.rows.filter(sheet_name=active_sheet, excel_row_index=0).values('row_data').first()
    header_labels = first_row['row_data'] if first_row else {}

    return render(request, 'dashboard/report_table_partial.html', {
        'report_id': report_id,
        'data': data,
        'columns': columns,
        'header_labels': header_labels,
        'current_page': page_obj.number,
        'last_page': paginator.num_pages,
        'total_count': paginator.count,
        'active_sheet': active_sheet
    })

@login_required
def resume_welcome_view(request):
    return render(request, 'dashboard/resume_welcome.html')

@login_required
def resume_builder_view(request):
    from .models import CareerTemplate
    careers = CareerTemplate.objects.all()
    careers_data = {
        c.id: {
            'occupational_profile': c.occupational_profile or "Pre-requisitos completados.",
            'study_plan': c.study_plan or "Malla curricular en curso."
        } for c in careers
    }
    
    return render(request, 'dashboard/resume_builder.html', {
        'careers': careers,
        'careers_json': json.dumps(careers_data)
    })

@login_required
def resume_save_view(request):
    from .models import StudentResume, CareerTemplate
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            career_id = data.get('career_id')
            career = CareerTemplate.objects.get(id=career_id) if career_id else None
            
            # Instanciar nueva hoja de vida interactiva
            cv = StudentResume.objects.create(
                student=request.user,
                career=career,
                resume_data=data.get('resume_data', {})
            )
            return JsonResponse({'status': 'success', 'cv_id': cv.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)

@login_required
def resume_print_view(request, cv_id):
    from .models import StudentResume
    resume = get_object_or_404(StudentResume, id=cv_id)
    # The template prints the A4 design using the resume.resume_data dictionary
    return render(request, 'dashboard/resume_print.html', {'resume': resume})

@login_required
def career_manage_view(request):
    """Interfaz administrativa para gestionar programas técnicos."""
    if not request.user.is_staff and not request.user.is_superuser:
        return HttpResponseForbidden()
    
    from .models import CareerTemplate
    careers = CareerTemplate.objects.all().order_by('name')
    return render(request, 'dashboard/career_management.html', {'careers': careers})

@login_required
def career_save_view(request):
    """Crea o actualiza un programa técnico."""
    if not request.user.is_staff and not request.user.is_superuser:
        return JsonResponse({'error': 'No autorizado'}, status=403)
        
    if request.method == 'POST':
        try:
            from .models import CareerTemplate
            data = json.loads(request.body)
            career_id = data.get('id')
            name = data.get('name')
            profile = data.get('occupational_profile', '')
            plan = data.get('study_plan', '')
            
            if not name: return JsonResponse({'error': 'El nombre es obligatorio'}, status=400)

            if career_id:
                career = get_object_or_404(CareerTemplate, id=career_id)
                career.name = name
                career.occupational_profile = profile
                career.study_plan = plan
                career.save()
            else:
                CareerTemplate.objects.create(
                    name=name,
                    occupational_profile=profile,
                    study_plan=plan
                )
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Método no permitido'}, status=405)

@login_required
def career_delete_view(request, career_id):
    """Elimina un programa técnico."""
    if not request.user.is_staff and not request.user.is_superuser:
        return HttpResponseForbidden()
    
    from .models import CareerTemplate
    career = get_object_or_404(CareerTemplate, id=career_id)
    name = career.name
    career.delete()
    messages.error(request, f"Programa '{name}' eliminado del sistema.")
    return redirect('career_manage')

@login_required
def resume_delete_view(request, cv_id):
    if not (request.user.is_staff or request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.hierarchy in ['ADMIN', 'ADMINISTRATIVO'])):
        return JsonResponse({'status': 'error', 'message': 'Acceso denegado'}, status=403)
    
    if request.method == 'POST':
        from .models import StudentResume
        resume = get_object_or_404(StudentResume, id=cv_id)
        resume.delete()
        return JsonResponse({'status': 'success'})
    
    return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)
