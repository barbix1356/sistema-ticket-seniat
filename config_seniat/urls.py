from django.contrib import admin
from django.urls import path, include
from gestion_tickets import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('django.contrib.auth.urls')),

    # ---  INICIO ---
    path('', views.inicio, name='inicio'),
    
    # ---  TICKETS ---
    path('tickets/', views.lista_tickets, name='lista_tickets'),
    path('tickets/nuevo/', views.crear_ticket, name='crear_ticket'),
    path('tickets/atender/<int:ticket_id>/', views.atender_ticket, name='atender_ticket'),
    path('tickets/eliminar/<int:ticket_id>/', views.eliminar_ticket, name='eliminar_ticket'),
    
    # ---  USUARIOS ---
    path('usuarios/', views.listar_usuarios, name='listar_usuarios'),
    path('usuarios/nuevo/', views.crear_usuario, name='crear_usuario'),
    path('usuarios/editar/<int:user_id>/', views.editar_usuario, name='editar_usuario'),
    path('usuarios/eliminar/<int:user_id>/', views.eliminar_usuario, name='eliminar_usuario'),
    path('usuarios/cambiar-clave/<int:user_id>/', views.cambiar_password_administrador, name='cambiar_password_admin'),
path('mi-perfil/', views.mi_perfil, name='mi_perfil'),  
path('mi-perfil/password/', views.cambiar_mi_password, name='cambiar_mi_password'),

   
    # ---  EQUIPOS ---
    path('equipos/', views.listar_equipos, name='listar_equipos'),
    path('equipos/nuevo/', views.crear_equipo, name='crear_equipo'),
    path('equipos/editar/<int:equipo_id>/', views.editar_equipo, name='editar_equipo'),
    path('equipos/eliminar/<int:equipo_id>/', views.eliminar_equipo, name='eliminar_equipo'),
    path('equipos/historial/<int:equipo_id>/', views.historial_equipo, name='historial_equipo'),
    
    # ---  REPORTES ---
    path('reportes/', views.dashboard_reportes, name='dashboard_reportes'),
    path('reportes/equipos-con-falla/', views.equipos_con_falla, name='equipos_con_falla'),
    # CORREGIDO: Los nombres deben ser exportar_pdf_fallas y exportar_excel_fallas
    path('reportes/exportar/pdf/', views.exportar_pdf_fallas, name='exportar_pdf'),
    path('reportes/exportar/excel/', views.exportar_excel_fallas, name='exportar_excel'),

    # ---  OTROS ---
    path('ajax/obtener-area/', views.obtener_area_usuario, name='obtener_area_usuario'),
]