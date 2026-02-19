from django.contrib import admin
from .models import Area, Prioridad, EstadoTicket, Seguimiento, Ticket, PerfilUsuario, Equipo

# Registramos los modelos para verlos en el panel azul
admin.site.register(Area)
admin.site.register(Prioridad)
admin.site.register(EstadoTicket)
admin.site.register(Seguimiento)
admin.site.register(Ticket)
admin.site.register(PerfilUsuario)
admin.site.register(Equipo)