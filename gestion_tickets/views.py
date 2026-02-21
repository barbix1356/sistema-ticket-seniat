from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Count, Q
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.forms import SetPasswordForm
from django.core.exceptions import PermissionDenied
from django.contrib.staticfiles import finders
import io, json, os
from reportlab.pdfgen import canvas
from openpyxl import Workbook

from .models import Ticket, Equipo, Area, PerfilUsuario
from .forms import RegistroUsuarioForm, TicketFormUsuario, TicketFormSoporte, EquipoForm, TicketFormSoporteCrear

def obtener_cargo_seguro(user):
    if hasattr(user, 'perfilusuario'): return user.perfilusuario.cargo
    return 'Administrador' if user.is_superuser else 'Funcionario'

# --- AJAX ---
@login_required
def obtener_area_usuario(request):
    try:
        u = User.objects.get(pk=request.GET.get('user_id'))
        return JsonResponse({'area_id': u.perfilusuario.area.id if hasattr(u, 'perfilusuario') and u.perfilusuario.area else None})
    except: return JsonResponse({'area_id': None})

# --- USUARIOS ---
@login_required
def listar_usuarios(request):
    if obtener_cargo_seguro(request.user) not in ['Administrador', 'Soporte']: return redirect('lista_tickets')
    usuarios = User.objects.select_related('perfilusuario').all().order_by('username')
    return render(request, 'usuarios/lista_usuarios.html', {'usuarios': usuarios})

@login_required
def crear_usuario(request):
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid(): form.save(); messages.success(request, "✅ Usuario creado."); return redirect('listar_usuarios')
    else: form = RegistroUsuarioForm()
    return render(request, 'usuarios/crear_usuario.html', {'form': form})

@login_required
def editar_usuario(request, user_id):
    u = get_object_or_404(User, pk=user_id)
    if request.method == 'POST':
        u.first_name, u.last_name, u.email = request.POST.get('first_name'), request.POST.get('last_name'), request.POST.get('email')
        u.save()
        p, _ = PerfilUsuario.objects.get_or_create(usuario=u)
        p.cargo, p.area_id = request.POST.get('cargo'), request.POST.get('area')
        p.save()
        messages.success(request, "✅ Perfil actualizado."); return redirect('listar_usuarios')
    return render(request, 'usuarios/editar_usuario.html', {'usuario': u, 'coordinaciones': Area.objects.all()})

@login_required
def eliminar_usuario(request, user_id):
    u = get_object_or_404(User, pk=user_id)
    if request.user == u: return redirect('listar_usuarios')
    if request.method == 'POST': u.delete(); messages.success(request, "🗑️ Usuario eliminado."); return redirect('listar_usuarios')
    return render(request, 'usuarios/eliminar_usuario.html', {'usuario': u})

@login_required
def cambiar_password_administrador(request, user_id):
    u = get_object_or_404(User, pk=user_id)
    if request.method == 'POST':
        form = SetPasswordForm(u, request.POST)
        if form.is_valid(): form.save(); messages.success(request, "🔑 Clave actualizada."); return redirect('listar_usuarios')
    else: form = SetPasswordForm(u)
    return render(request, 'usuarios/cambiar_password_admin.html', {'form': form, 'usuario_objetivo': u})

# --- TICKETS ---
@login_required
def lista_tickets(request):
    cargo = obtener_cargo_seguro(request.user)
    tickets = Ticket.objects.all() if cargo in ['Soporte', 'Administrador'] else Ticket.objects.filter(usuario=request.user)
    
    # Filtros para el HTML viejo
    area_id, prio_id, est_id = request.GET.get('area'), request.GET.get('prioridad'), request.GET.get('estado')
    if area_id: tickets = tickets.filter(area_id=area_id)
    if prio_id: tickets = tickets.filter(prioridad=prio_id)
    if est_id: tickets = tickets.filter(estado=est_id)

    return render(request, 'lista_tickets.html', {
        'tickets': tickets.order_by('prioridad', '-fecha_creacion'), 
        'cargo_usuario': cargo,
        'areas': Area.objects.all(),
        'prioridades': [{'id': p[0], 'nivel_prioridad': p[1]} for p in Ticket.PRIORIDADES],
        'estados': [{'id': e[0], 'nombre_estado': e[1]} for e in Ticket.ESTADOS],
    })

@login_required
def crear_ticket(request):
    cargo = obtener_cargo_seguro(request.user)
    f_class = TicketFormSoporteCrear if (cargo in ['Soporte', 'Administrador']) else TicketFormUsuario
    if request.method == 'POST':
        form = f_class(request.POST)
        if form.is_valid():
            t = form.save(commit=False)
            # ASIGNACIÓN AUTOMÁTICA
            if cargo == 'Funcionario':
                t.usuario = request.user
                if hasattr(request.user, 'perfilusuario'): t.area = request.user.perfilusuario.area
            t.save()
            messages.success(request, "✅ Su reporte ha sido enviado exitosamente.")
            return redirect('lista_tickets')
    else: form = f_class()
    return render(request, 'crear_ticket.html', {'form': form, 'cargo': cargo})

@login_required
def atender_ticket(request, ticket_id):
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    if request.method == 'POST':
        accion = request.POST.get('action') # 'clasificar' o 'cerrar'
        form = TicketFormSoporte(request.POST, instance=ticket)
        if form.is_valid():
            tk = form.save(commit=False)
            if accion == 'cerrar':
                if not tk.comentario_tecnico or len(tk.comentario_tecnico.strip()) < 5:
                    messages.error(request, "⚠️ El informe de reparación es obligatorio para cerrar.")
                    return render(request, 'atender_ticket.html', {'ticket': ticket, 'form_prioridad': form, 'form_seguimiento': form})
                tk.estado = 'Cerrado'
                tk.fecha_cierre = timezone.now()
                messages.success(request, "✅ Reporte finalizado y cerrado.")
            else:
                messages.info(request, "💾 Clasificación de prioridad guardada.")
            tk.save()
            return redirect('lista_tickets')
    else:
        form = TicketFormSoporte(instance=ticket)
    
    return render(request, 'atender_ticket.html', {
        'ticket': ticket, 'form_prioridad': form, 'form_seguimiento': form,
        'solo_lectura': (ticket.estado == 'Cerrado')
    })

@login_required
def eliminar_ticket(request, ticket_id):
    t = get_object_or_404(Ticket, pk=ticket_id)
    if request.method == 'POST': t.delete(); messages.success(request, "🗑️ Ticket borrado."); return redirect('lista_tickets')
    return render(request, 'eliminar_ticket.html', {'ticket': t})

# --- EQUIPOS ---
@login_required
def listar_equipos(request):
    equipos = Equipo.objects.all()
    tipo = request.GET.get('tipo'); q = request.GET.get('q')
    if tipo: equipos = equipos.filter(tipo_equipo=tipo)
    if q: equipos = equipos.filter(Q(numero_bien__icontains=q) | Q(marca__icontains=q))
    return render(request, 'equipos/lista_equipos.html', {'equipos': equipos, 'categorias': [c[0] for c in Equipo.TIPOS]})

@login_required
def crear_equipo(request):
    if request.method == 'POST':
        form = EquipoForm(request.POST); 
        if form.is_valid(): form.save(); messages.success(request, "✅ Equipo registrado."); return redirect('listar_equipos')
    else: form = EquipoForm()
    return render(request, 'equipos/crear_equipo.html', {'form': form})

@login_required
def editar_equipo(request, equipo_id):
    e = get_object_or_404(Equipo, pk=equipo_id)
    if request.method == 'POST':
        form = EquipoForm(request.POST, instance=e)
        if form.is_valid(): form.save(); messages.success(request, "✅ Equipo actualizado."); return redirect('listar_equipos')
    else: form = EquipoForm(instance=e)
    return render(request, 'equipos/crear_equipo.html', {'form': form, 'editando': True, 'equipo': e})

@login_required
def eliminar_equipo(request, equipo_id):
    e = get_object_or_404(Equipo, pk=equipo_id)
    if request.method == 'POST': e.delete(); messages.success(request, "🗑️ Equipo borrado."); return redirect('listar_equipos')
    return render(request, 'equipos/eliminar_equipo.html', {'equipo': e})

# --- REPORTES ---
@login_required
def dashboard_reportes(request):
    # Fallas por área para el gráfico de barras
    fa = Area.objects.annotate(total=Count('ticket')).order_by('-total')
    # Equipos críticos para el gráfico de torta
    ec = Equipo.objects.annotate(total_fallas=Count('ticket')).filter(total_fallas__gt=0).order_by('-total_fallas')[:5]
    
    return render(request, 'soporte/dashboard.html', {
        'fallas_por_area': fa,
        'labels_areas': json.dumps([a.nombre_area for a in fa]),
        'data_areas': json.dumps([a.total for a in fa]),
        'labels_equipos': json.dumps([e.marca for e in ec]),
        'data_equipos': json.dumps([e.total_fallas for e in ec])
    })
@login_required
def exportar_excel_fallas(request):
    wb = Workbook(); ws = wb.active; ws.append(['Área', 'Tickets'])
    for a in Area.objects.annotate(total=Count('ticket')): ws.append([a.nombre_area, a.total])
    out = io.BytesIO(); wb.save(out)
    res = HttpResponse(out.getvalue(), content_type="application/ms-excel")
    res['Content-Disposition'] = 'attachment; filename=reporte_fallas.xlsx'; return res

@login_required
def exportar_pdf_equipos(request):
    buffer = io.BytesIO(); p = canvas.Canvas(buffer)
    logo = finders.find('img/logo_seniat.png')
    if logo: p.drawImage(logo, 50, 750, width=100, height=50)
    p.drawString(150, 770, "INVENTARIO DE EQUIPOS - SENIAT")
    y = 700
    for eq in Equipo.objects.all().order_by('numero_bien'):
        p.drawString(50, y, f"{eq.numero_bien} | {eq.tipo_equipo} | {eq.marca}"); y -= 20
        if y < 50: p.showPage(); y = 750
    p.showPage(); p.save()
    res = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    res['Content-Disposition'] = 'attachment; filename=inventario.pdf'; return res