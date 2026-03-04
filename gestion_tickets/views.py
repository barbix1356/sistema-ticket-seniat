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
    
    usuarios = User.objects.select_related('perfilusuario').all().order_by('username')
    
    if not request.user.is_superuser:
        usuarios = usuarios.filter(is_superuser=False)
    
    rol_sel = request.GET.get('rol', '')
    area_sel = request.GET.get('area', '')

    if rol_sel:
        usuarios = usuarios.filter(perfilusuario__cargo=rol_sel)
    if area_sel:
        usuarios = usuarios.filter(perfilusuario__area_id=area_sel)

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
    cargo_actual = obtener_cargo_seguro(request.user)
    
    #  SOLO EDITA FUNCIONARIOS ---
    if cargo_actual == 'Soporte' and hasattr(u, 'perfilusuario') and u.perfilusuario.cargo != 'Funcionario':
        messages.error(request, "❌ Acceso denegado: Solo puedes editar cuentas de funcionarios regulares.")
        return redirect('listar_usuarios')

    if request.method == 'POST':
        cargo_nuevo = request.POST.get('cargo')
        
        # SOPORTE NO ASIGNE CARGOS ALTOS ---
        if cargo_actual == 'Soporte' and cargo_nuevo in ['Administrador', 'Supervisor', 'Soporte']:
            messages.error(request, "❌ Acceso denegado: No tienes permisos para asignar este rol.")
            return redirect('listar_usuarios')

        u.first_name, u.last_name, u.email = request.POST.get('first_name'), request.POST.get('last_name'), request.POST.get('email')
        u.save()
        p, _ = PerfilUsuario.objects.get_or_create(usuario=u)
        p.cargo, p.area_id = cargo_nuevo, request.POST.get('area')
        p.save()
        messages.success(request, "✅ Perfil actualizado.")
        return redirect('listar_usuarios')
        
    return render(request, 'usuarios/editar_usuario.html', {
        'usuario': u, 
        'coordinaciones': Area.objects.all(),
        'cargo_actual': cargo_actual 
    })

@login_required
def eliminar_usuario(request, user_id):
    u = get_object_or_404(User, pk=user_id)
    cargo_actual = obtener_cargo_seguro(request.user)
    
    # -Soporte no puede eliminar usuarios
    if cargo_actual == 'Soporte':
        messages.error(request, "❌ Acceso denegado: No tienes permisos para eliminar usuarios.")
        return redirect('listar_usuarios')
    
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
    cargo_actual = obtener_cargo_seguro(request.user)
    
    if cargo_actual == 'Soporte':
        messages.error(request, "❌ Acceso denegado: Solo Supervisores y Administradores pueden resetear contraseñas.")
        return redirect('listar_usuarios')

    if request.method == 'POST':
        form = SetPasswordForm(u, request.POST)
        if form.is_valid(): 
            form.save()
            messages.success(request, "🔑 Clave actualizada.")
            return redirect('listar_usuarios')
    else: 
        form = SetPasswordForm(u)
    return render(request, 'usuarios/cambiar_password_admin.html', {'form': form, 'usuario_objetivo': u})
@login_required
def cambiar_mi_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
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
    # Por defecto, el técnico verá "mis_tickets"
    filtro_actual = request.GET.get('filtro', 'mis_tickets') 

    # --- LÓGICA DE PESTAÑAS PARA SOPORTE ---
    if cargo == 'Soporte':
        if filtro_actual == 'sin_asignar':
            # Tickets huérfanos que no están cerrados
            tickets = Ticket.objects.filter(asignado_a__isnull=True).exclude(estado='Cerrado')
        elif filtro_actual == 'todos':
            tickets = Ticket.objects.all()
        else:
            # Pestaña por defecto: Mis tickets pendientes
            tickets = Ticket.objects.filter(asignado_a=request.user).exclude(estado='Cerrado')
            
        # Notificaciones
        tickets_pendientes = Ticket.objects.filter(asignado_a=request.user).exclude(estado='Cerrado').count()
        if tickets_pendientes > 0 and request.session.get('notificado_soporte') != tickets_pendientes:
            messages.warning(request, f"🔔 ¡Hola {request.user.first_name}! Tienes {tickets_pendientes} ticket(s) asignado(s) por resolver.")
            request.session['notificado_soporte'] = tickets_pendientes

    # --- JEFATURA LO VE TODO ---
    elif cargo in ['Administrador', 'Supervisor'] or request.user.is_superuser:
        tickets = Ticket.objects.all()
        
    # --- FUNCIONARIOS SOLO VEN LOS SUYOS ---
    else:
        tickets = Ticket.objects.filter(usuario=request.user)
        resueltos = tickets.filter(estado='Cerrado').count()
        if resueltos > 0 and request.session.get('notificado_funcionario') != resueltos:
            messages.success(request, f"✅ ¡Aviso para {request.user.first_name}! Tienes {resueltos} reporte(s) solucionado(s) y cerrado(s).")
            request.session['notificado_funcionario'] = resueltos

    # --- FILTROS DE BÚSQUEDA ---
    area_id = request.GET.get('area')
    prio_id = request.GET.get('prioridad')
    est_id = request.GET.get('estado')
    fecha_desde = request.GET.get('desde')
    fecha_hasta = request.GET.get('hasta')

    if area_id: tickets = tickets.filter(area_id=area_id)
    if prio_id: tickets = tickets.filter(prioridad=prio_id) 
    if est_id: tickets = tickets.filter(estado=est_id) 

    if fecha_desde and fecha_hasta:
        try:
            inicio = timezone.make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
            fin = timezone.make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d')).replace(hour=23, minute=59, second=59)
            tickets = tickets.filter(fecha_creacion__range=(inicio, fin))
        except ValueError:
            pass 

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
        'filtro_actual': filtro_actual  # Enviamos la pestaña actual a la plantilla
    })

@login_required
def crear_ticket(request):
    cargo = obtener_cargo_seguro(request.user)
    f_class = TicketFormSoporteCrear if (cargo in ['Soporte', 'Administrador', 'Supervisor']) else TicketFormUsuario
    
    if request.method == 'POST':
        form = f_class(request.POST)
        if form.is_valid():
            t = form.save(commit=False)
            
            if cargo == 'Funcionario':
                t.usuario = request.user
                if hasattr(request.user, 'perfilusuario'): 
                    t.area = request.user.perfilusuario.area
            else:
                if not t.area and t.usuario and hasattr(t.usuario, 'perfilusuario'):
                    t.area = t.usuario.perfilusuario.area
            
            t.save()
            messages.success(request, "✅ Reporte enviado exitosamente.")
            return redirect('lista_tickets')
    else: 
        form = f_class()
        
        # --- FILTRO DE SEGURIDAD EN CASCADA ---
        if 'usuario' in form.fields:
            # 1. BASE: Nadie ve a la cuenta "Superusuario" del sistema
            usuarios_permitidos = User.objects.filter(is_superuser=False)
            
            # 2. Si es SUPERVISOR: Ocultamos a los Administradores
            if cargo == 'Supervisor':
                usuarios_permitidos = usuarios_permitidos.exclude(perfilusuario__cargo='Administrador')
                
            # 3. Si es SOPORTE: Ocultamos a Administradores y Supervisores
            elif cargo == 'Soporte':
                usuarios_permitidos = usuarios_permitidos.exclude(perfilusuario__cargo__in=['Administrador', 'Supervisor'])
            
            # 4. Asignamos la lista limpia y la ordenamos alfabéticamente
            form.fields['usuario'].queryset = usuarios_permitidos.order_by('username')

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
    
    # ---  NOTIFICACIONES ---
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

    # --- CORRECCIÓN DE CONTADORES ---
    # Ahora buscamos exactamente por el nombre del estado en la base de datos
    abiertos_count = Ticket.objects.filter(estado='Abierto').count()
    en_proceso_count = Ticket.objects.filter(estado='En Progreso').count()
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
    
    q = request.GET.get('q', '').strip()
    tipo_sel = request.GET.get('tipo', '').strip()

    if q == 'None': q = ''
    if tipo_sel == 'None': tipo_sel = ''


    if q:
        if q.isdigit():
    
            equipos = equipos.filter(
                Q(numero_bien__icontains=q) | 
                Q(marca__icontains=q) |
                Q(modelo__icontains=q)
            )
        else:
       
            equipos = equipos.filter(
                Q(marca__icontains=q) | 
                Q(modelo__icontains=q)
            )

    # --- FILTRO POR TIPO DE EQUIPO ---
    if tipo_sel:
        equipos = equipos.filter(tipo_equipo=tipo_sel)

    tipos_disponibles = Equipo.objects.exclude(tipo_equipo__isnull=True).exclude(tipo_equipo__exact='').values_list('tipo_equipo', flat=True).distinct()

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
    fecha_desde = request.GET.get('desde')
    fecha_hasta = request.GET.get('hasta')
    rango = request.GET.get('rango', 'mes')
    hoy = timezone.now()

    if fecha_desde and fecha_hasta:
        inicio = timezone.make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
        fin = timezone.make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d'))
        periodo_nombre = f"Periodo Personalizado"
    else:
        fin = hoy
        if rango == 'semana':
            inicio = hoy - timedelta(days=7)
            periodo_nombre = "Esta Semana"
        elif rango == 'año':
            inicio = hoy.replace(month=1, day=1, hour=0, minute=0)
            periodo_nombre = f"Año Fiscal {hoy.year}"
        else: 
            inicio = hoy.replace(day=1, hour=0, minute=0)
            periodo_nombre = f"Mes de {hoy.strftime('%B %Y')}" 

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
        'fecha_desde_val': fecha_desde, 
        'fecha_hasta_val': fecha_hasta,
    })

# --- REPORTES Y EXPORTACIÓN ---
@login_required
def dashboard_reportes(request):
    if obtener_cargo_seguro(request.user) not in ['Administrador', 'Supervisor']: 
        raise PermissionDenied

    fecha_desde = request.GET.get('desde')
    fecha_hasta = request.GET.get('hasta')
    rango = request.GET.get('rango', 'mes')
    hoy = timezone.now()
    
    meses_es = {1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril', 5: 'Mayo', 6: 'Junio',
                7: 'Julio', 8: 'Agosto', 9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'}

    if fecha_desde and fecha_hasta:
        try:
            inicio = timezone.make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
            fin = timezone.make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d')).replace(hour=23, minute=59, second=59)
            periodo_nombre = "Periodo Personalizado"
        except ValueError:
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
        else: 
            inicio = hoy.replace(day=1, hour=0, minute=0)
            periodo_nombre = f"{meses_es[hoy.month]} {hoy.year}"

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
def exportar_excel_fallas(request):
    if obtener_cargo_seguro(request.user) not in ['Administrador', 'Supervisor']: 
        raise PermissionDenied

    fecha_desde = request.GET.get('desde')
    fecha_hasta = request.GET.get('hasta')
    rango = request.GET.get('rango', 'mes')
    hoy = timezone.now()


    if fecha_desde in ['None', '']: fecha_desde = None
    if fecha_hasta in ['None', '']: fecha_hasta = None

    if fecha_desde and fecha_hasta:
        inicio = timezone.make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
        fin = timezone.make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d')).replace(hour=23, minute=59, second=59)
    else:
        fin = hoy
        if rango == 'semana':
            inicio = hoy - timedelta(days=7)
        elif rango == 'año':
            inicio = hoy.replace(month=1, day=1, hour=0, minute=0)
        else: 
            inicio = hoy.replace(day=1, hour=0, minute=0)


    tickets = Ticket.objects.filter(
        fecha_creacion__range=(inicio, fin),
        estado='Cerrado'
    ).order_by('-fecha_actualizacion')

    wb = Workbook()
    ws = wb.active
    ws.title = "Casos Resueltos"

    # Encabezados del Excel
    headers = ['ID', 'Fecha Reporte', 'Fecha Cierre', 'Funcionario', 'Coordinación', 'Equipo Afectado', 'N° Bien', 'Diagnóstico / Solución', 'Técnico']
    for col_num, header in enumerate(headers, 1):
        ws.cell(row=1, column=col_num, value=header)

   
    row_num = 2
    for t in tickets:
        fecha_rep = t.fecha_creacion.strftime("%d/%m/%Y") if t.fecha_creacion else "N/A"
        fecha_cierre = t.fecha_actualizacion.strftime("%d/%m/%Y") if t.fecha_actualizacion else "N/A"
        funcionario = t.usuario.get_full_name() or t.usuario.username
        tecnico = t.asignado_a.get_full_name() if t.asignado_a else "N/A"
        
        ws.cell(row=row_num, column=1, value=t.id)
        ws.cell(row=row_num, column=2, value=fecha_rep)
        ws.cell(row=row_num, column=3, value=fecha_cierre)
        ws.cell(row=row_num, column=4, value=funcionario)
        ws.cell(row=row_num, column=5, value=t.area.nombre_area)
        ws.cell(row=row_num, column=6, value=t.equipo.marca)
        ws.cell(row=row_num, column=7, value=t.equipo.numero_bien)
        ws.cell(row=row_num, column=8, value=t.comentario_tecnico or "Sin informe detallado")
        ws.cell(row=row_num, column=9, value=tecnico)
        
        row_num += 1  # ¡Súper importante! Avanza a la siguiente fila para no sobrescribir

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=Tickets_Resueltos_{inicio.strftime("%d%m%Y")}.xlsx'
    wb.save(response)
    return response


@login_required
def exportar_pdf_fallas(request):
    if obtener_cargo_seguro(request.user) not in ['Administrador', 'Supervisor']: 
        raise PermissionDenied

    fecha_desde = request.GET.get('desde')
    fecha_hasta = request.GET.get('hasta')
    rango = request.GET.get('rango', 'mes')
    hoy = timezone.now()


    if fecha_desde in ['None', '']: fecha_desde = None
    if fecha_hasta in ['None', '']: fecha_hasta = None

    if fecha_desde and fecha_hasta:
        inicio = timezone.make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
        fin = timezone.make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d')).replace(hour=23, minute=59, second=59)
        etiqueta_periodo = f"Del {inicio.strftime('%d/%m/%Y')} al {fin.strftime('%d/%m/%Y')}"
    else:
        fin = hoy
        if rango == 'semana':
            inicio = hoy - timedelta(days=7)
            etiqueta_periodo = "Últimos 7 días"
        elif rango == 'año':
            inicio = hoy.replace(month=1, day=1, hour=0, minute=0)
            etiqueta_periodo = f"Año Fiscal {hoy.year}"
        else: 
            inicio = hoy.replace(day=1, hour=0, minute=0)
            etiqueta_periodo = f"Mes de {hoy.strftime('%B %Y')}"


    tickets = Ticket.objects.filter(
        fecha_creacion__range=(inicio, fin),
        estado='Cerrado'
    ).order_by('-fecha_actualizacion')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename=Reporte_Fallas_{inicio.strftime("%d%m%Y")}.pdf'

    p = canvas.Canvas(response, pagesize=letter)
    width, height = letter
    
    # Diseño corporativo PDF
    p.setFont("Helvetica-Bold", 14)
    p.setFillColor(colors.HexColor("#020117"))
    p.drawString(0.5*inch, height - 1*inch, "Sistema de Gestión Técnica (SIGETI) - SENIAT")
    
    p.setFont("Helvetica-Bold", 11)
    p.setFillColor(colors.black)
    p.drawString(0.5*inch, height - 1.3*inch, "Reporte de Casos Técnicos Resueltos")
    
    p.setFont("Helvetica", 9)
    p.drawString(0.5*inch, height - 1.55*inch, f"Periodo: {etiqueta_periodo}")
    p.drawString(0.5*inch, height - 1.7*inch, f"Generado por: {request.user.get_full_name() or request.user.username}")

    # Tabla Header
    y = height - 2.1*inch
    p.setFont("Helvetica-Bold", 8)
    p.setFillColor(colors.HexColor("#f4f6f8"))
    p.rect(0.4*inch, y - 5, 7.2*inch, 18, fill=1)
    
    p.setFillColor(colors.black)
    p.drawString(0.5*inch, y, "ID")
    p.drawString(0.9*inch, y, "FECHA CIERRE")
    p.drawString(1.9*inch, y, "COORDINACIÓN")
    p.drawString(3.6*inch, y, "EQUIPO (BIEN NAT.)")
    p.drawString(6.2*inch, y, "TÉCNICO")
    
    y -= 25
    p.setFont("Helvetica", 8)
    
    for t in tickets:
        # Paginación automática si la lista es muy larga
        if y < 1*inch: 
            p.showPage()
            y = height - 1*inch
            p.setFont("Helvetica", 8)

        fecha_cierre = t.fecha_actualizacion.strftime("%d/%m/%Y") if t.fecha_actualizacion else "N/A"
        coordinacion = str(t.area.nombre_area)[:25] + "..." if len(str(t.area.nombre_area)) > 25 else str(t.area.nombre_area)
        equipo_info = f"{t.equipo.marca} ({t.equipo.numero_bien})"
        tecnico = t.asignado_a.first_name if t.asignado_a else "N/A"

        p.drawString(0.5*inch, y, f"#{t.id}")
        p.drawString(0.9*inch, y, fecha_cierre)
        p.drawString(1.9*inch, y, coordinacion)
        p.drawString(3.6*inch, y, str(equipo_info)[:40])
        p.drawString(6.2*inch, y, tecnico)
        
        y -= 20 

    p.save()
    return response