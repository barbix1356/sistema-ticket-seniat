from django.contrib import admin
from .models import Ticket, PerfilUsuario, Area, Equipo

# --- CONFIGURACIÓN DEL PANEL DE ADMINISTRACIÓN ---

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('id', 'usuario', 'area', 'equipo', 'prioridad', 'estado', 'asignado_a', 'fecha_creacion')
    list_filter = ('estado', 'prioridad', 'area', 'asignado_a')
    search_fields = ('descripcion_incidente', 'usuario__username')
    readonly_fields = ('fecha_creacion',)
    ordering = ('-fecha_creacion',)

@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'cargo', 'area')
    list_filter = ('cargo', 'area')
    search_fields = ('usuario__username', 'usuario__email')

@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):
    list_display = ('numero_bien', 'tipo_equipo', 'marca', 'modelo')
    list_filter = ('tipo_equipo', 'marca')
    search_fields = ('numero_bien', 'marca', 'modelo')

# Solo registramos el Área, porque las demás tablas ya no son necesarias
admin.site.register(Area)