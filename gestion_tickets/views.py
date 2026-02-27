from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Q
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.forms import SetPasswordForm
from django.core.exceptions import PermissionDenied
import io, json, os
import locale
# Herramientas para reportes
from openpyxl import Workbook
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from datetime import datetime, timedelta
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.db.models import Q
from .models import Ticket, Equipo, Area, PerfilUsuario
from .forms import (
    RegistroUsuarioForm, TicketFormUsuario, TicketFormSoporte, 
    EquipoForm, TicketFormSoporteCrear,
)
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

# --- GESTIÓN DE USUARIOS ---
@login_required
def listar_usuarios(request):
    if obtener_cargo_seguro(request.user) not in ['Administrador', 'Supervisor', 'Soporte']: 
        return redirect('lista_tickets')
    
    # 1. Consulta base
    usuarios = User.objects.select_related('perfilusuario').all().order_by('username')
    
    #  REGLA DE SEGURIDAD: Ocultar superusuarios a los que no son superusuarios
    if not request.user.is_superuser:
        usuarios = usuarios.filter(is_superuser=False)
    
    # 2. Capturar parámetros del filtro
    rol_sel = request.GET.get('rol', '')
    area_sel = request.GET.get('area', '')

    # 3. Aplicar los filtros de búsqueda
    if rol_sel:
        usuarios = usuarios.filter(perfilusuario__cargo=rol_sel)
    if area_sel:
        usuarios = usuarios.filter(perfilusuario__area_id=area_sel)

    # 4. Opciones para los menús desplegables

    areas = Area.objects.all()
    cargos = ['Administrador', 'Supervisor', 'Soporte', 'Funcionario']

    return render(request, 'usuarios/lista_usuarios.html', {
        'usuarios': usuarios,
        'areas': areas,
        'cargos': cargos,
        'rol_sel': rol_sel,
        'area_sel': area_sel
    })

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
    

    if request.user == u: 
        return redirect('listar_usuarios')  
  
    if hasattr(u, 'perfilusuario') and u.perfilusuario.cargo == 'Administrador' and not request.user.is_superuser:
        messages.error(request, "⛔ Acceso denegado: No tienes nivel suficiente para eliminar a un Administrador.")
        return redirect('listar_usuarios')

    if request.method == 'POST': 
        u.delete()
        messages.success(request, "🗑️ Usuario eliminado correctamente.")
        return redirect('listar_usuarios')
        
    return render(request, 'usuarios/eliminar_usuario.html', {'usuario': u})

@login_required
def cambiar_password_administrador(request, user_id):
    u = get_object_or_404(User, pk=user_id)
    if request.method == 'POST':
        form = SetPasswordForm(u, request.POST)
        if form.is_valid(): form.save(); messages.success(request, "🔑 Clave actualizada."); return redirect('listar_usuarios')
    else: form = SetPasswordForm(u)
    return render(request, 'usuarios/cambiar_password_admin.html', {'form': form, 'usuario_objetivo': u})
@login_required
def cambiar_mi_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            # Esto es mágico: evita que Django le cierre la sesión al usuario después de cambiar la clave
            update_session_auth_hash(request, user) 
            messages.success(request, '✅ ¡Tu contraseña ha sido actualizada con éxito!')
            return redirect('mi_perfil')
        else:
            messages.error(request, '❌ Por favor corrige los errores indicados en el formulario.')
    else:
        form = PasswordChangeForm(request.user)
    
    return render(request, 'usuarios/cambiar_mi_password.html', {'form': form})
@login_required
def mi_perfil(request):
    u = request.user
    if request.method == 'POST':
        # Guardamos los nuevos datos que escriba el usuario
        u.first_name = request.POST.get('first_name', u.first_name)
        u.last_name = request.POST.get('last_name', u.last_name)
        u.email = request.POST.get('email', u.email)
        u.save()
        
        messages.success(request, "✅ ¡Tus datos personales han sido actualizados!")
        return redirect('mi_perfil')
        
    return render(request, 'usuarios/mi_perfil.html')
# --- GESTIÓN DE TICKETS ---
@login_required
def lista_tickets(request):
    cargo = obtener_cargo_seguro(request.user)
    
    # --- 1. VISTA PARA PERSONAL TÉCNICO Y SUPERVISORES ---
    if cargo in ['Soporte', 'Administrador', 'Supervisor'] or request.user.is_superuser:
        tickets = Ticket.objects.all()
        
        # 🔔 Notificación Soporte
        if cargo == 'Soporte':
            tickets_pendientes = Ticket.objects.filter(asignado_a=request.user).exclude(estado='Cerrado').count()
            if tickets_pendientes > 0 and request.session.get('notificado_soporte') != tickets_pendientes:
                messages.warning(request, f"🔔 ¡Hola {request.user.first_name}! Tienes {tickets_pendientes} ticket(s) asignado(s) por resolver.")
                request.session['notificado_soporte'] = tickets_pendientes

    # --- 2. VISTA PARA FUNCIONARIOS NORMALES ---
    else:
        tickets = Ticket.objects.filter(usuario=request.user)
        
        # 🔔 Notificación Funcionario
        resueltos = tickets.filter(estado='Cerrado').count()
        if resueltos > 0 and request.session.get('notificado_funcionario') != resueltos:
            messages.success(request, f"✅ ¡Aviso para {request.user.first_name}! Tienes {resueltos} reporte(s) que ya fueron solucionados y cerrados.")
            request.session['notificado_funcionario'] = resueltos

    # --- 3. OBTENER VALORES DE LOS FILTROS ---
    area_id = request.GET.get('area')
    prio_id = request.GET.get('prioridad')
    est_id = request.GET.get('estado')
    fecha_desde = request.GET.get('desde')
    fecha_hasta = request.GET.get('hasta')
    mis_tickets = request.GET.get('mis_tickets') 

    # --- 4. APLICAR FILTROS BÁSICOS ---
    if area_id: tickets = tickets.filter(area_id=area_id)
    if prio_id: tickets = tickets.filter(prioridad=prio_id) 
    if est_id: tickets = tickets.filter(estado=est_id) 
    
    # <--- BLOQUE NUEVO PARA FILTRAR TUS TICKETS --->
    if mis_tickets == '1':
        if cargo in ['Soporte', 'Administrador', 'Supervisor']:
            # Si eres técnico, muestra solo los que te asignaron
            tickets = tickets.filter(asignado_a=request.user)

    # --- 5. 🗓️ FILTRADO POR FECHAS ---
    if fecha_desde and fecha_hasta:
        try:
            inicio = timezone.make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
            fin = timezone.make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d')).replace(hour=23, minute=59, second=59)
            tickets = tickets.filter(fecha_creacion__range=(inicio, fin))
        except ValueError:
            pass 

    # Retornamos a la plantilla con todo configurado
    return render(request, 'lista_tickets.html', {
        'tickets': tickets.order_by('-fecha_creacion'), 
        'areas': Area.objects.all(), 
        'cargo_usuario': cargo,
        'estados': [{'id': e[0], 'nombre_estado': e[1]} for e in Ticket.ESTADOS],
        'area_sel': area_id, 
        'prio_sel': prio_id, 
        'est_sel': est_id,
        'fecha_desde_val': fecha_desde,
        'fecha_hasta_val': fecha_hasta,
    })
@login_required
def crear_ticket(request):
    cargo = obtener_cargo_seguro(request.user)
    f_class = TicketFormSoporteCrear if (cargo in ['Soporte', 'Administrador']) else TicketFormUsuario
    if request.method == 'POST':
        form = f_class(request.POST)
        if form.is_valid():
            t = form.save(commit=False)
            if cargo == 'Funcionario':
                t.usuario = request.user
                if hasattr(request.user, 'perfilusuario'): t.area = request.user.perfilusuario.area
            t.save()
            messages.success(request, "✅ Reporte enviado exitosamente.")
            return redirect('lista_tickets')
    else: form = f_class()
    return render(request, 'crear_ticket.html', {'form': form, 'cargo': cargo})

@login_required
def atender_ticket(request, ticket_id):
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    cargo = obtener_cargo_seguro(request.user)
    es_tecnico = (cargo in ['Soporte', 'Administrador', 'Supervisor'] or request.user.is_superuser)
    
    if not (ticket.usuario == request.user or es_tecnico): raise PermissionDenied
    solo_lectura = not es_tecnico

    if request.method == 'POST' and es_tecnico:
        accion = request.POST.get('action')
        form = TicketFormSoporte(request.POST, instance=ticket)

        if accion == 'clasificar':
            if form.is_valid():
                form.save()
                messages.success(request, "💾 Prioridad y asignación actualizadas.")
                return redirect('atender_ticket', ticket_id=ticket.id)
            else:
                messages.error(request, "❌ Error: Revisa los campos ingresados.")
                # Aquí QUITÉ el redirect para que la página te muestre cuál es el error

        elif accion == 'cerrar':
            if form.is_valid():
                if not form.cleaned_data.get('comentario_tecnico'):
                    messages.warning(request, "⚠️ Para cerrar, el informe es obligatorio.")
                else:
                    t = form.save(commit=False)
                    t.estado = 'Cerrado' 
                    t.save()
                    messages.success(request, "✅ Ticket cerrado exitosamente.")
                    return redirect('lista_tickets')
            else:
                messages.error(request, "❌ No se pudo guardar. Revisa que no falten campos.")
    else:
        form = TicketFormSoporte(instance=ticket)
        
    return render(request, 'atender_ticket.html', {
        'ticket': ticket, 
        'form': form, 
        'solo_lectura': solo_lectura, 
        'cargo': cargo
    })
@login_required
def eliminar_ticket(request, ticket_id):
    t = get_object_or_404(Ticket, pk=ticket_id)
    if request.method == 'POST': t.delete(); messages.success(request, "🗑️ Ticket borrado."); return redirect('lista_tickets')
    return render(request, 'eliminar_ticket.html', {'ticket': t})

@login_required
def inicio(request):
    cargo = obtener_cargo_seguro(request.user)
    
    # --- 🔔 SISTEMA DE NOTIFICACIONES PARA EL INICIO ---
    if cargo == 'Soporte':
        pendientes = Ticket.objects.filter(asignado_a=request.user).exclude(estado='Cerrado').count()
        if pendientes > 0 and request.session.get('notificado_soporte') != pendientes:
            messages.warning(request, f"🔔 ¡Hola {request.user.first_name}! Tienes {pendientes} ticket(s) asignado(s) por resolver.")
            request.session['notificado_soporte'] = pendientes

    elif cargo == 'Funcionario':
        resueltos = Ticket.objects.filter(usuario=request.user, estado='Cerrado').count()
        if resueltos > 0 and request.session.get('notificado_funcionario') != resueltos:
            messages.success(request, f"✅ ¡Notificación! Tienes {resueltos} reporte(s) solucionado(s) y cerrado(s).")
            request.session['notificado_funcionario'] = resueltos

    # Contadores para las tarjetas
    abiertos_count = Ticket.objects.filter(estado='Abierto').filter(Q(comentario_tecnico__isnull=True) | Q(comentario_tecnico='')).count()
    en_proceso_count = Ticket.objects.filter(estado='Abierto').exclude(Q(comentario_tecnico__isnull=True) | Q(comentario_tecnico='')).count()
    cerrados_count = Ticket.objects.filter(estado='Cerrado').count()
    
    return render(request, 'inicio.html', {
        'tickets_nuevos_count': abiertos_count,
        'abiertos': abiertos_count,
        'proceso': en_proceso_count,
        'cerrados': cerrados_count,
    })

# --- GESTIÓN DE EQUIPOS  ---
@login_required
def listar_equipos(request):
    equipos = Equipo.objects.all().order_by('-id')
    
    # Capturar parámetros del formulario
    q = request.GET.get('q', '')
    tipo_sel = request.GET.get('tipo', '')

    # Filtrar por texto (N° Bien o Marca)
    if q:
        equipos = equipos.filter(Q(numero_bien__icontains=q) | Q(marca__icontains=q))
        
    # Filtrar por Tipo de Equipo (AQUÍ ESTÁ LA CORRECCIÓN)
    if tipo_sel:
        equipos = equipos.filter(tipo_equipo=tipo_sel)

    # Obtener los tipos únicos registrados en la BD para el <select> (AQUÍ TAMBIÉN)
    tipos_disponibles = Equipo.objects.values_list('tipo_equipo', flat=True).distinct().exclude(tipo_equipo__isnull=True).exclude(tipo_equipo__exact='')

    return render(request, 'equipos/lista_equipos.html', {
        'equipos': equipos,
        'q': q,
        'tipo_sel': tipo_sel,
        'tipos': tipos_disponibles
    })

@login_required
def crear_equipo(request):
    if request.method == 'POST':
        form = EquipoForm(request.POST)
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

# --- HISTORIAL Y EQUIPOS CON FALLA ---
@login_required
def historial_equipo(request, equipo_id):
    equipo = get_object_or_404(Equipo, pk=equipo_id)
    fallas = Ticket.objects.filter(equipo=equipo).order_by('-fecha_creacion')
    return render(request, 'equipos/historial.html', {'equipo': equipo, 'fallas': fallas})

@login_required
def equipos_con_falla(request):
    # 1. Capturamos fechas del calendario (si existen)
    fecha_desde = request.GET.get('desde')
    fecha_hasta = request.GET.get('hasta')
    rango = request.GET.get('rango', 'mes')
    hoy = timezone.now()

    # 2. Lógica de selección
    if fecha_desde and fecha_hasta:
        # Si el usuario usó el calendario
        inicio = timezone.make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
        fin = timezone.make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d'))
        periodo_nombre = f"Periodo Personalizado"
    else:
        # Si el usuario usó los botones rápidos (o es la primera carga)
        fin = hoy
        if rango == 'semana':
            inicio = hoy - timedelta(days=7)
            periodo_nombre = "Esta Semana"
        elif rango == 'año':
            inicio = hoy.replace(month=1, day=1, hour=0, minute=0)
            periodo_nombre = f"Año Fiscal {hoy.year}"
        else: # Mes actual (Predeterminado)
            inicio = hoy.replace(day=1, hour=0, minute=0)
            periodo_nombre = f"Mes de {hoy.strftime('%B %Y')}" # Ajustar a español si prefieres

    # 3. Filtrado en la Base de Datos
    equipos_ids = Ticket.objects.filter(
        fecha_creacion__range=(inicio, fin)
    ).values_list('equipo_id', flat=True).distinct()
    
    equipos = Equipo.objects.filter(id__in=equipos_ids)

    return render(request, 'equipos/lista_fallas_criticas.html', {
        'equipos': equipos,
        'rango': rango,
        'periodo_nombre': periodo_nombre,
        'fecha_inicio': inicio,
        'hoy': fin,
        'fecha_desde_val': fecha_desde, # Para mantener el valor en el input
        'fecha_hasta_val': fecha_hasta,
    })
# --- REPORTES Y EXPORTACIÓN ---

@login_required
def dashboard_reportes(request):
    if obtener_cargo_seguro(request.user) not in ['Administrador', 'Supervisor', 'Soporte']: 
        raise PermissionDenied

    # 1. Capturamos los parámetros de búsqueda
    fecha_desde = request.GET.get('desde')
    fecha_hasta = request.GET.get('hasta')
    rango = request.GET.get('rango', 'mes')
    hoy = timezone.now()
    
    meses_es = {1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril', 5: 'Mayo', 6: 'Junio',
                7: 'Julio', 8: 'Agosto', 9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'}

    # 2. Lógica de selección de periodo
    if fecha_desde and fecha_hasta:
        try:
            inicio = timezone.make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
            # Ajustamos el fin al último segundo del día seleccionado
            fin = timezone.make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d')).replace(hour=23, minute=59, second=59)
            periodo_nombre = "Periodo Personalizado"
        except ValueError:
            # Fallback en caso de error en formato de fecha
            inicio = hoy.replace(day=1, hour=0, minute=0)
            fin = hoy
            periodo_nombre = f"{meses_es[hoy.month]} {hoy.year}"
    else:
        fin = hoy
        if rango == 'semana':
            inicio = hoy - timedelta(days=7)
            periodo_nombre = f"Semana del {inicio.strftime('%d/%m')} al {hoy.strftime('%d/%m')}"
        elif rango == 'año':
            inicio = hoy.replace(month=1, day=1, hour=0, minute=0)
            periodo_nombre = f"Año Fiscal {hoy.year}"
        else: # Mes actual por defecto
            inicio = hoy.replace(day=1, hour=0, minute=0)
            periodo_nombre = f"{meses_es[hoy.month]} {hoy.year}"

    # 3. Filtrado de datos para los gráficos usando el rango exacto (inicio y fin)
    fa = Area.objects.annotate(
        total=Count('ticket', filter=Q(ticket__fecha_creacion__gte=inicio, ticket__fecha_creacion__lte=fin))
    ).order_by('-total')
    
    equipos_top = Equipo.objects.annotate(
        total=Count('ticket', filter=Q(ticket__fecha_creacion__gte=inicio, ticket__fecha_creacion__lte=fin))
    ).order_by('-total')[:5]

    return render(request, 'soporte/dashboard.html', {
        'fallas_por_area': fa,
        'rango_sel': rango,
        'periodo_nombre': periodo_nombre,
        'fecha_inicio': inicio,
        'hoy': fin,
        'fecha_desde_val': fecha_desde,
        'fecha_hasta_val': fecha_hasta,
        'labels_areas': json.dumps([a.nombre_area for a in fa]),
        'data_areas': json.dumps([a.total for a in fa]),
        'labels_equipos': json.dumps([e.marca for e in equipos_top]),
        'data_equipos': json.dumps([e.total for e in equipos_top]),
    })

@login_required
def equipos_con_falla(request):
    rango = request.GET.get('rango', 'mes')
    hoy = timezone.now()
    meses_es = {1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril', 5: 'Mayo', 6: 'Junio',
                7: 'Julio', 8: 'Agosto', 9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'}
    
    if rango == 'semana':
        inicio = hoy - timedelta(days=7)
        periodo_nombre = f"Semana del {inicio.strftime('%d/%m')} al {hoy.strftime('%d/%m')}"
    elif rango == 'mes':
        inicio = hoy.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        periodo_nombre = f"{meses_es[hoy.month]} {hoy.year}"
    elif rango == 'año':
        inicio = hoy.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        periodo_nombre = f"Año Fiscal {hoy.year}"
    else:
        inicio = hoy - timedelta(days=30)
        periodo_nombre = "Últimos 30 días"

    equipos_ids = Ticket.objects.filter(fecha_creacion__gte=inicio).values_list('equipo_id', flat=True).distinct()
    equipos = Equipo.objects.filter(id__in=equipos_ids)

    return render(request, 'equipos/lista_fallas_criticas.html', {
        'equipos': equipos,
        'rango': rango,
        'periodo_nombre': periodo_nombre, # <--- Importante para el título
        'fecha_inicio': inicio,
        'hoy': hoy
    })

@login_required
def exportar_excel_fallas(request):
    fecha_desde = request.GET.get('desde')
    fecha_hasta = request.GET.get('hasta')
    rango = request.GET.get('rango', 'mes')
    hoy = timezone.now()

    # 1. LÓGICA DE CALENDARIO (Exactamente igual al Dashboard)
    if fecha_desde and fecha_hasta:
        try:
            inicio = timezone.make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
            fin = timezone.make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d')).replace(hour=23, minute=59, second=59)
            etiqueta = "Personalizado"
        except ValueError:
            inicio = hoy.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            fin = hoy
            etiqueta = "Mes"
    else:
        fin = hoy
        if rango == 'semana':
            inicio = hoy - timedelta(days=7)
            etiqueta = "Semana"
        elif rango == 'año':
            inicio = hoy.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            etiqueta = "Anio"
        else:
            inicio = hoy.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            etiqueta = "Mes"

    wb = Workbook()
    ws = wb.active
    ws.title = f"Reporte {etiqueta}"
    
    ws.append(['ID Ticket', 'Fecha', 'Funcionario', 'Coordinación', 'Equipo', 'Falla', 'Estado'])
    
    # 2. FILTRO CERRADO (Rango exacto entre inicio y fin)
    tickets = Ticket.objects.filter(fecha_creacion__range=(inicio, fin)).order_by('-fecha_creacion')
    
    for t in tickets:
        ws.append([
            t.id, 
            t.fecha_creacion.strftime('%d/%m/%Y'),
            t.usuario.get_full_name() or t.usuario.username,
            t.area.nombre_area if t.area else "N/A", 
            f"{t.equipo.marca} ({t.equipo.numero_bien})", 
            t.descripcion_incidente, 
            t.estado
        ])

    out = io.BytesIO()
    wb.save(out)
    res = HttpResponse(out.getvalue(), content_type="application/ms-excel")
    res['Content-Disposition'] = f'attachment; filename=reporte_seniat_{etiqueta}_{hoy.strftime("%Y%m%d")}.xlsx'
    return res

@login_required
def exportar_pdf_fallas(request):
    fecha_desde = request.GET.get('desde')
    fecha_hasta = request.GET.get('hasta')
    rango = request.GET.get('rango', 'mes')
    hoy = timezone.now()

    # 1. LÓGICA DE CALENDARIO (Sincronizada)
    if fecha_desde and fecha_hasta:
        try:
            inicio = timezone.make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
            fin = timezone.make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d')).replace(hour=23, minute=59, second=59)
            etiqueta = f"Del {inicio.strftime('%d/%m/%Y')} al {fin.strftime('%d/%m/%Y')}"
            nombre_archivo = "Personalizado"
        except ValueError:
            inicio = hoy.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            fin = hoy
            etiqueta = "Mes Actual"
            nombre_archivo = "Mes"
    else:
        fin = hoy
        if rango == 'semana':
            inicio = hoy - timedelta(days=7)
            etiqueta = "Última Semana"
            nombre_archivo = "Semana"
        elif rango == 'año':
            inicio = hoy.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            etiqueta = f"Año Fiscal {hoy.year}"
            nombre_archivo = "Anio"
        else:
            inicio = hoy.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            etiqueta = "Mes Actual"
            nombre_archivo = "Mes"

    # 2. FILTRO CERRADO
    tickets = Ticket.objects.filter(fecha_creacion__range=(inicio, fin)).order_by('-fecha_creacion')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="reporte_seniat_{nombre_archivo}_{hoy.strftime("%Y%m%d")}.pdf"'

    p = canvas.Canvas(response, pagesize=letter)
    width, height = letter

    # --- ENCABEZADO ---
    p.setFillColor(colors.HexColor("#020117"))
    p.rect(0, height - 1*inch, width, 1*inch, fill=1)
    
    p.setFillColor(colors.white)
    p.setFont("Helvetica-Bold", 16)
    p.drawString(0.5*inch, height - 0.65*inch, "SISTEMA DE GESTIÓN DE TICKETS - SENIAT")
    
    p.setFillColor(colors.black)
    p.setFont("Helvetica-Bold", 12)
    p.drawString(0.5*inch, height - 1.3*inch, "REPORTE DE INCIDENCIAS")
    
    p.setFont("Helvetica", 10)
    p.drawString(0.5*inch, height - 1.55*inch, f"Periodo: {etiqueta}")
    p.drawString(0.5*inch, height - 1.75*inch, f"Generado por: {request.user.get_full_name() or request.user.username}")

    # --- TABLA ---
    y = height - 2.2*inch
    p.setFont("Helvetica-Bold", 9)
    p.setFillColor(colors.HexColor("#f0f0f0"))
    p.rect(0.4*inch, y - 5, 7.2*inch, 20, fill=1)
    
    p.setFillColor(colors.black)
    p.drawString(0.5*inch, y, "ID")
    p.drawString(1.0*inch, y, "FECHA")
    p.drawString(1.8*inch, y, "COORDINACIÓN")
    p.drawString(3.8*inch, y, "EQUIPO / BIEN")
    p.drawString(6.5*inch, y, "ESTADO")
    
    y -= 25
    p.setFont("Helvetica", 8)
    
    for t in tickets:
        if y < 1*inch:
            p.showPage()
            y = height - 1*inch
            p.setFont("Helvetica", 8)

        p.drawString(0.5*inch, y, str(t.id))
        p.drawString(1.0*inch, y, t.fecha_creacion.strftime('%d/%m/%Y'))
        p.drawString(1.8*inch, y, (t.area.nombre_area[:35] if t.area else "N/A"))
        p.drawString(3.8*inch, y, f"{t.equipo.marca} ({t.equipo.numero_bien})")
        
        if t.estado == 'Cerrado': p.setFillColor(colors.darkgreen)
        else: p.setFillColor(colors.red)
            
        p.drawString(6.5*inch, y, t.estado.upper())
        p.setFillColor(colors.black)
        
        p.setStrokeColor(colors.lightgrey)
        p.line(0.4*inch, y - 5, 7.6*inch, y - 5)
        y -= 20

    p.showPage()
    p.save()
    return response