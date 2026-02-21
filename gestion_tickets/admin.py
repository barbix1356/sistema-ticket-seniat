from django.contrib import admin
from .models import Ticket, PerfilUsuario, Area, Equipo

# --- CONFIGURACIÓN DEL PANEL DE ADMINISTRACIÓN ---

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    # Mostramos los campos reales de tu modelo actual
    list_display = ('id', 'usuario', 'area', 'equipo', 'prioridad', 'estado', 'fecha_creacion')
    
    # Filtros laterales para búsqueda rápida
    list_filter = ('estado', 'prioridad', 'area')
    
    # Buscador por descripción o nombre de usuario
    search_fields = ('descripcion_incidente', 'usuario__username')
    
    # Hacemos que las fechas sean de solo lectura para evitar alteraciones
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion')
    
    # CRÍTICO: Aquí aseguramos el orden lógico (Alta primero) y luego por fecha reciente
    ordering = ('prioridad', '-fecha_creacion')

@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'cargo', 'area')
    list_filter = ('cargo', 'area')
    search_fields = ('usuario__username', 'usuario__email')

@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):
    # Mostramos el número de bien y el TIPO (Laptop, Monitor, etc.)
    list_display = ('numero_bien', 'tipo_equipo', 'marca', 'modelo')
    list_filter = ('tipo_equipo', 'marca')
    search_fields = ('numero_bien', 'marca', 'modelo')

# Registramos solo Area, ya que Prioridad y Estado ahora son listas internas (Choices)
admin.site.register(Area)