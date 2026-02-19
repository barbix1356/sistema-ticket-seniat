from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from gestion_tickets import views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # --- AUTENTICACIÓN ---
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # --- RECUPERACIÓN DE CONTRASEÑA (PÚBLICA) ---
    path('password-reset/', 
         auth_views.PasswordResetView.as_view(template_name='registration/password_reset_form.html'), 
         name='password_reset'),
    path('password-reset/done/', 
         auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done.html'), 
         name='password_reset_done'),
    path('reset/<uidb64>/<token>/', 
         auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_confirm.html'), 
         name='password_reset_confirm'),
    path('reset/done/', 
         auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete.html'), 
         name='password_reset_complete'),

    # --- CAMBIO DE CONTRASEÑA (PRIVADA - USUARIO LOGUEADO) ---
    path('perfil/cambiar-clave/', 
         auth_views.PasswordChangeView.as_view(template_name='registration/password_change_form.html'), 
         name='password_change'),
    path('perfil/cambiar-clave/listo/', 
         auth_views.PasswordChangeDoneView.as_view(template_name='registration/password_change_done.html'), 
         name='password_change_done'),
    
    # --- SISTEMA DE TICKETS ---
    path('', views.lista_tickets, name='lista_tickets'),
    path('nuevo/', views.crear_ticket, name='crear_ticket'),
    path('atender/<int:ticket_id>/', views.atender_ticket, name='atender_ticket'),
    path('eliminar/<int:ticket_id>/', views.eliminar_ticket, name='eliminar_ticket'),
    
    # --- AJAX ---
    path('ajax/obtener-area/', views.obtener_area_usuario, name='obtener_area_usuario'),
    
    # --- GESTIÓN DE USUARIOS ---
    path('usuarios/', views.listar_usuarios, name='listar_usuarios'),
    path('usuarios/nuevo/', views.crear_usuario, name='crear_usuario'),
    path('usuarios/editar/<int:user_id>/', views.editar_usuario, name='editar_usuario'),
    
    # ¡AQUÍ ESTABA LA RUTA QUE FALTABA! 👇
    path('usuarios/cambiar-clave-admin/<int:user_id>/', views.cambiar_password_administrador, name='cambiar_password_admin'),
    
    path('usuarios/eliminar/<int:user_id>/', views.eliminar_usuario, name='eliminar_usuario'),
    
    # --- INVENTARIO ---
    path('equipos/', views.listar_equipos, name='listar_equipos'),
    path('equipos/nuevo/', views.crear_equipo, name='crear_equipo'),
    path('equipos/editar/<int:equipo_id>/', views.editar_equipo, name='editar_equipo'),
    path('equipos/eliminar/<int:equipo_id>/', views.eliminar_equipo, name='eliminar_equipo'),
    
    # --- REPORTES ---
    path('dashboard/', views.dashboard_soporte, name='dashboard_soporte'),
    path('exportar/excel/', views.exportar_excel_fallas, name='exportar_excel'),
    path('exportar/pdf/', views.exportar_pdf_equipos, name='exportar_pdf'),
]