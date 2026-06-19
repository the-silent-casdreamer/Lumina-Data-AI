from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('api/status/', views.api_status_view, name='api-status'),
    path('signup/', views.signup_view, name='signup'),
    path('dashboard/', views.dashboard_router, name='dashboard'),
    path('dashboard/toggle-admin/<int:user_id>/', views.toggle_admin_view, name='toggle_admin'),
    path('dashboard/toggle-super/<int:user_id>/', views.toggle_super_view, name='toggle_super'),
    path('dashboard/soft-delete/<int:user_id>/', views.soft_delete_view, name='soft_delete'),
    path('dashboard/restore/<int:user_id>/', views.restore_user_view, name='restore_user'),
    path('dashboard/hard-delete/<int:user_id>/', views.hard_delete_user_view, name='hard_delete'),
    path('dashboard/update-hierarchy/<int:user_id>/', views.update_hierarchy_view, name='update_hierarchy'),
    path('dashboard/analyze/', views.analyze_excel_view, name='analyze_excel'),
    path('dashboard/report/<int:report_id>/', views.report_detail_view, name='report_detail'),
    path('dashboard/report/<int:report_id>/add-row/', views.add_dataset_row, name='add_dataset_row'),
    path('dashboard/row/edit/<int:row_id>/', views.edit_dataset_row, name='edit_dataset_row'),
    path('dashboard/row/delete/<int:row_id>/', views.delete_dataset_row, name='delete_dataset_row'),
    path('dashboard/row/restore/<int:row_id>/', views.restore_dataset_row, name='restore_dataset_row'),
    path('dashboard/row/hard-delete/<int:row_id>/', views.hard_delete_dataset_row, name='hard_delete_dataset_row'),
    path('dashboard/manual-report/', views.manual_report_view, name='manual_report'),
    path('dashboard/update-message/', views.update_message_view, name='update_message'),
    path('dashboard/send-direct-message/', views.send_direct_message_view, name='send_direct_message'),
    path('dashboard/mark-message-read/<int:msg_id>/', views.mark_message_read_view, name='mark_message_read'),
    path('dashboard/delete-message/<int:msg_id>/', views.delete_message_view, name='delete_message'),
    path('dashboard/edit-profile/', views.edit_profile_view, name='edit_profile'),
    path('dashboard/report/<int:report_id>/delete/', views.delete_report_view, name='delete_report'),
    path('dashboard/report/<int:report_id>/refine/', views.refine_analysis_view, name='refine_analysis'),
    path('dashboard/report/<int:report_id>/export/', views.export_report_excel, name='export_report'),
    path('dashboard/report/<int:report_id>/chat/', views.ai_chat_view, name='ai_chat'),
    path('dashboard/report/<int:report_id>/api/data/', views.ai_report_data_api, name='report_data_api'),
    
    # ── MÓDULO HOJAS DE VIDA ──
    path('dashboard/resume/welcome/', views.resume_welcome_view, name='resume_welcome'),
    path('dashboard/resume/builder/', views.resume_builder_view, name='resume_builder'),
    path('dashboard/resume/save/', views.resume_save_view, name='resume_save'),
    path('dashboard/resume/<int:cv_id>/print/', views.resume_print_view, name='resume_print'),
    path('dashboard/resume/<int:cv_id>/delete/', views.resume_delete_view, name='resume_delete'),
    path('dashboard/resume/<int:cv_id>/approve/', views.resume_approve_view, name='resume_approve'),
    path('dashboard/instructivo/upload/', views.upload_instructivo_view, name='upload_instructivo'),
    
    # ── MÓDULO PROGRAMAS TÉCNICOS (CAREERS) ──
    path('dashboard/careers/', views.career_manage_view, name='career_manage'),
    path('dashboard/careers/save/', views.career_save_view, name='career_save'),
    path('dashboard/careers/delete/<int:career_id>/', views.career_delete_view, name='career_delete'),
    
    path('dashboard/change-password/', views.change_password_view, name='change_password'),
]
