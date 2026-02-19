from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.forms import SetPasswordForm
import io, json
from reportlab.pdfgen import canvas
from openpyxl import Workbook

from .models import Ticket, EstadoTicket, Prioridad, Seguimiento, Equipo, Area, PerfilUsuario
from .forms import (
    TicketFormUsuario, TicketFormSoporte, SeguimientoForm, 
    RegistroUsuarioForm, EquipoForm, TicketFormSoporteCrear
)

# --- HELPER: Obtener cargo seguro ---
def obtener_cargo_seguro(user):
    if hasattr(user, 'perfilusuario'): return user.perfilusuario.cargo
    return 'Funcionario'

# --- 1. GESTIÓN DE USUARIOS ---

@login_required
def listar_usuarios(request):
    cargo_actual = obtener_cargo_seguro(request.user)
    # Validación inicial: Solo personal autorizado entra al directorio
    if cargo_actual not in ['Administrador', 'Soporte'] and not request.user.is_superuser: 
        messages.error(request, "⛔ Acceso no autorizado.")
        return redirect('lista_tickets')
    
    usuarios = User.objects.select_related('perfilusuario').order_by('username')

    # MODO FANTASMA: Ocultar superusuarios si no soy superusuario
    if not request.user.is_superuser:
        usuarios = usuarios.filter(is_superuser=False)
    
    return render(request, 'usuarios/lista_usuarios.html', {'usuarios': usuarios})

@login_required
def crear_usuario(request):
    cargo_actual = obtener_cargo_seguro(request.user)
    if cargo_actual not in ['Administrador', 'Soporte'] and not request.user.is_superuser: 
        messages.error(request, "⛔ No tienes permisos para crear usuarios.")
        return redirect('lista_tickets')
    
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST, user=request.user)
        if form.is_valid(): 
            form.save()
            messages.success(request, "Usuario creado exitosamente.")
            return redirect('listar_usuarios')
    else: 
        form = RegistroUsuarioForm(user=request.user)
    return render(request, 'usuarios/crear_usuario.html', {'form': form})

@login_required
def editar_usuario(request, user_id):
    usuario_a_editar = get_object_or_404(User, pk=user_id)
    cargo_operador = obtener_cargo_seguro(request.user)
    cargo_objetivo = obtener_cargo_seguro(usuario_a_editar)
    
    # REGLAS DE JERARQUÍA (Con mensajes amigables)
    
    # 1. Nadie edita al Superusuario (salvo él mismo)
    if usuario_a_editar.is_superuser and request.user != usuario_a_editar:
        messages.error(request, "⛔ No tienes permiso para modificar al Superusuario.")
        return redirect('listar_usuarios')

    # 2. SOPORTE no puede editar a ADMINISTRADOR
    if cargo_operador == 'Soporte' and (cargo_objetivo == 'Administrador' or usuario_a_editar.is_superuser):
        messages.error(request, "⛔ Acceso Denegado: No tienes permisos para editar a un nivel superior.")
        return redirect('listar_usuarios')

    # --- Lógica de Edición ---
    if request.method == 'POST':
        usuario_a_editar.first_name = request.POST.get('first_name')
        usuario_a_editar.last_name = request.POST.get('last_name')
        usuario_a_editar.email = request.POST.get('email')
        usuario_a_editar.save()
        
        perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario_a_editar)
        perfil.cargo = request.POST.get('cargo')
        perfil.area_id = request.POST.get('area')
        perfil.save()
        
        messages.success(request, f"Datos de {usuario_a_editar.username} actualizados.")
        return redirect('listar_usuarios')
        
    return render(request, 'usuarios/editar_usuario.html', {'usuario': usuario_a_editar, 'coordinaciones': Area.objects.all()})

@login_required
def cambiar_password_administrador(request, user_id):
    cargo_actual = obtener_cargo_seguro(request.user)
    
    # Validación inicial
    if cargo_actual not in ['Administrador', 'Soporte'] and not request.user.is_superuser:
        messages.error(request, "⛔ Acción no permitida.")
        return redirect('lista_tickets')

    usuario_objetivo = get_object_or_404(User, pk=user_id)
    cargo_objetivo = obtener_cargo_seguro(usuario_objetivo)

    # REGLAS DE JERARQUÍA (Con mensajes amigables)

    # 1. Nadie toca al Superusuario
    if usuario_objetivo.is_superuser and not request.user.is_superuser:
        messages.error(request, "⛔ Solo el Dueño del Sistema puede modificar a otros Superusuarios.")
        return redirect('listar_usuarios')

    # 2. SOPORTE solo toca a FUNCIONARIOS
    if cargo_actual == 'Soporte':
        if cargo_objetivo in ['Administrador', 'Soporte'] or usuario_objetivo.is_superuser:
            messages.error(request, "⛔ Acceso Denegado: Solo puedes gestionar contraseñas de Funcionarios.")
            return redirect('listar_usuarios')

    # --- Lógica del Formulario ---
    if request.method == 'POST':
        form = SetPasswordForm(usuario_objetivo, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f"✅ Contraseña actualizada para {usuario_objetivo.username}.")
            return redirect('listar_usuarios')
    else:
        form = SetPasswordForm(usuario_objetivo)

    return render(request, 'usuarios/cambiar_password_admin.html', {
        'form': form,
        'usuario_objetivo': usuario_objetivo
    })

@login_required
def eliminar_usuario(request, user_id):
    usuario_a_eliminar = get_object_or_404(User, pk=user_id)
    cargo_operador = obtener_cargo_seguro(request.user)
    cargo_objetivo = obtener_cargo_seguro(usuario_a_eliminar)
    
    # REGLAS DE JERARQUÍA (Con mensajes amigables)

    if request.user == usuario_a_eliminar:
        messages.error(request, "⛔ No puedes eliminar tu propia cuenta.")
        return redirect('listar_usuarios')

    if usuario_a_eliminar.is_superuser and not request.user.is_superuser:
        messages.error(request, "⛔ Solo el Dueño del Sistema puede eliminar a otros Superusuarios.")
        return redirect('listar_usuarios')

    # SOPORTE no elimina a ADMINISTRADOR
    if cargo_operador == 'Soporte' and cargo_objetivo == 'Administrador':
        messages.error(request, "⛔ Acceso Denegado: No tienes permisos para eliminar a un Administrador.")
        return redirect('listar_usuarios')

    # --- Lógica de Eliminación ---
    if request.method == 'POST':
        usuario_a_eliminar.delete()
        messages.success(request, "Usuario eliminado permanentemente.")
        return redirect('listar_usuarios')
        
    return render(request, 'usuarios/eliminar_usuario.html', {'usuario': usuario_a_eliminar})

# --- 2. GESTIÓN DE TICKETS ---

@login_required
def obtener_area_usuario(request):
    try:
        u = User.objects.get(pk=request.GET.get('user_id'))
        return JsonResponse({'area_id': u.perfilusuario.area.id if hasattr(u, 'perfilusuario') and u.perfilusuario.area else None})
    except: return JsonResponse({'area_id': None})

@login_required
def crear_ticket(request):
    cargo = obtener_cargo_seguro(request.user)
    form_class = TicketFormSoporteCrear if (cargo in ['Soporte', 'Administrador'] or request.user.is_superuser) else TicketFormUsuario

    if request.method == 'POST':
        form = form_class(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            if cargo == 'Funcionario':
                ticket.usuario = request.user
                if hasattr(request.user, 'perfilusuario'): ticket.area = request.user.perfilusuario.area
            
            ticket.estado, _ = EstadoTicket.objects.get_or_create(nombre_estado="Abierto")
            ticket.save()
            messages.success(request, "✅ Reporte registrado correctamente.")
            return redirect('lista_tickets')
    else:
        form = form_class()
    return render(request, 'crear_ticket.html', {'form': form, 'cargo': cargo})

@login_required
def lista_tickets(request):
    cargo = obtener_cargo_seguro(request.user)
    if cargo in ['Soporte', 'Administrador'] or request.user.is_superuser:
        tickets = Ticket.objects.all()
    else:
        tickets = Ticket.objects.filter(usuario=request.user)
        resueltos = tickets.filter(estado__nombre_estado='Cerrado').count()
        if resueltos > 0 and 'notificado' not in request.session:
            messages.info(request, f"👋 Hola {request.user.first_name}, tienes {resueltos} reportes resueltos.")
            request.session['notificado'] = True

    area_id, prio_id, est_id = request.GET.get('area'), request.GET.get('prioridad'), request.GET.get('estado')
    if area_id: tickets = tickets.filter(area_id=area_id)
    if prio_id: tickets = tickets.filter(prioridad_id=prio_id)
    if est_id: tickets = tickets.filter(estado_id=est_id)

    return render(request, 'lista_tickets.html', {
        'tickets': tickets.order_by('prioridad', 'area', '-fecha_creacion'), 
        'areas': Area.objects.all(), 'prioridades': Prioridad.objects.all(),
        'estados': EstadoTicket.objects.all(), 'cargo_usuario': cargo,
        'area_sel': area_id, 'prio_sel': prio_id, 'est_sel': est_id
    })

@login_required
def atender_ticket(request, ticket_id):
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    cargo = obtener_cargo_seguro(request.user)
    es_tecnico = (cargo in ['Soporte', 'Administrador'] or request.user.is_superuser)
    
    if not (ticket.usuario == request.user or es_tecnico): raise PermissionDenied
    solo_lectura = not es_tecnico

    if request.method == 'POST' and es_tecnico:
        accion = request.POST.get('action')
        form_p = TicketFormSoporte(request.POST, instance=ticket)
        form_s = SeguimientoForm(request.POST, instance=ticket.seguimiento)

        if accion == 'clasificar' and form_p.is_valid():
            form_p.save()
            if form_s.is_valid() and form_s.cleaned_data.get('comentario_tecnico'):
                s = form_s.save(commit=False); s.save(); ticket.seguimiento = s; ticket.save()
            messages.info(request, "💾 Prioridad actualizada.")
            return redirect('atender_ticket', ticket_id=ticket.id)
        
        elif accion == 'cerrar':
            if form_p.is_valid() and form_s.is_valid():
                if not form_s.cleaned_data.get('comentario_tecnico'):
                    messages.error(request, "⚠️ Para cerrar, el informe es obligatorio.")
                else:
                    form_p.save(); s = form_s.save(commit=False); s.fecha_cierre = timezone.now(); s.save()
                    ticket.estado, _ = EstadoTicket.objects.get_or_create(nombre_estado="Cerrado")
                    ticket.seguimiento = s; ticket.save()
                    messages.success(request, "✅ Ticket cerrado.")
                    return redirect('lista_tickets')
    else:
        form_p = TicketFormSoporte(instance=ticket)
        form_s = SeguimientoForm(instance=ticket.seguimiento)
        
    return render(request, 'atender_ticket.html', {
        'ticket': ticket, 'form_prioridad': form_p, 'form_seguimiento': form_s,
        'solo_lectura': solo_lectura, 'editando_cerrado': (ticket.estado.nombre_estado == 'Cerrado'),
        'cargo': cargo
    })

@login_required
def eliminar_ticket(request, ticket_id):
    t = get_object_or_404(Ticket, pk=ticket_id); c = obtener_cargo_seguro(request.user)
    if not ((c in ['Soporte', 'Administrador'] or request.user.is_superuser) or (t.usuario == request.user and t.estado.nombre_estado == 'Abierto')): raise PermissionDenied
    if request.method == 'POST': t.delete(); messages.success(request, "Ticket eliminado."); return redirect('lista_tickets')
    return render(request, 'eliminar_ticket.html', {'ticket': t})

# --- 3. OTROS (DASHBOARD, EQUIPOS, REPORTES) ---

@login_required
def dashboard_soporte(request):
    if obtener_cargo_seguro(request.user) not in ['Soporte', 'Administrador'] and not request.user.is_superuser: raise PermissionDenied
    fa = Area.objects.annotate(total=Count('ticket')).order_by('-total')
    ec = Equipo.objects.annotate(total_fallas=Count('ticket')).order_by('-total_fallas')[:5]
    return render(request, 'soporte/dashboard.html', {'fallas_por_area': fa, 'equipos_criticos': ec, 'labels_areas': json.dumps([a.nombre_area for a in fa]), 'data_areas': json.dumps([a.total for a in fa]), 'labels_equipos': json.dumps([e.marca for e in ec]), 'data_equipos': json.dumps([e.total_fallas for e in ec])})

@login_required
def listar_equipos(request):
    if obtener_cargo_seguro(request.user) not in ['Soporte', 'Administrador'] and not request.user.is_superuser: raise PermissionDenied
    return render(request, 'equipos/lista_equipos.html', {'equipos': Equipo.objects.all().order_by('numero_bien')})

@login_required
def crear_equipo(request):
    if obtener_cargo_seguro(request.user) not in ['Soporte', 'Administrador'] and not request.user.is_superuser: raise PermissionDenied
    if request.method == 'POST':
        form = EquipoForm(request.POST)
        if form.is_valid(): form.save(); return redirect('listar_equipos')
    else: form = EquipoForm()
    return render(request, 'equipos/crear_equipo.html', {'form': form, 'editando': False})

@login_required
def editar_equipo(request, equipo_id):
    if obtener_cargo_seguro(request.user) not in ['Soporte', 'Administrador'] and not request.user.is_superuser: raise PermissionDenied
    e = get_object_or_404(Equipo, pk=equipo_id)
    if request.method == 'POST':
        form = EquipoForm(request.POST, instance=e)
        if form.is_valid(): form.save(); return redirect('listar_equipos')
    else: form = EquipoForm(instance=e)
    return render(request, 'equipos/crear_equipo.html', {'form': form, 'editando': True, 'equipo': e})

@login_required
def eliminar_equipo(request, equipo_id):
    if obtener_cargo_seguro(request.user) not in ['Soporte', 'Administrador'] and not request.user.is_superuser: raise PermissionDenied
    if request.method == 'POST': get_object_or_404(Equipo, pk=equipo_id).delete(); return redirect('listar_equipos')
    return render(request, 'equipos/eliminar_equipo.html', {'equipo': get_object_or_404(Equipo, pk=equipo_id)})

@login_required
def exportar_excel_fallas(request):
    if not request.user.is_staff: raise PermissionDenied
    wb = Workbook(); ws = wb.active; ws.append(['Coordinación', 'Total Fallas'])
    for area in Area.objects.annotate(total=Count('ticket')): ws.append([area.nombre_area, area.total])
    output = io.BytesIO(); wb.save(output); output.seek(0)
    res = HttpResponse(output.read(), content_type="application/ms-excel"); res['Content-Disposition'] = 'attachment; filename=reporte_fallas.xlsx'; return res

@login_required
def exportar_pdf_equipos(request):
    if not request.user.is_staff: raise PermissionDenied
    buffer = io.BytesIO(); p = canvas.Canvas(buffer); p.drawString(100, 800, "REPORTE DE EQUIPOS CRÍTICOS - SENIAT"); p.save(); buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')