from .models import Ticket

def notificaciones_tickets(request):
    if request.user.is_authenticated:
        # Contamos tickets abiertos que no tienen informe técnico todavía
        conteo = Ticket.objects.filter(estado='Abierto', comentario_tecnico__isnull=True).count()
        return {'tickets_pendientes_global': conteo}
    return {'tickets_pendientes_global': 0}