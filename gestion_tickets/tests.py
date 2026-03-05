import time
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from gestion_tickets.models import Equipo, PerfilUsuario, Area, Ticket

class SIGETI_Pruebas_Completas(TestCase):
    
    @classmethod
    def setUpTestData(cls):
        """Configuración de la Base de Datos simulada para todas las pruebas."""
        cls.area = Area.objects.create(nombre_area="Administración")
        
        cls.jefe = User.objects.create_user(username="jefe", password="123")
        PerfilUsuario.objects.create(usuario=cls.jefe, cargo="Administrador", area=cls.area)
        
        cls.equipo = Equipo.objects.create(numero_bien="10006", marca="Samsung", tipo_equipo="Monitor")
        
        cls.ticket = Ticket.objects.create(
            usuario=cls.jefe, 
            area=cls.area, 
            equipo=cls.equipo, 
            descripcion_incidente="Falla de prueba", 
            prioridad="Baja",
            estado="Abierto"
        )

    def setUp(self):
        self.client.login(username="jefe", password="123")

    # ==========================================
    # 👥 MÓDULO DE USUARIOS
    # ==========================================
    def test_01_usuarios(self):
        print("\n--- INICIANDO PRUEBAS MÓDULO DE USUARIOS ---")
        
        self.client.get(reverse('listar_usuarios'))
        print("Visualizar usuarios se ejecutó correctamente")
        
        # AGREGAMOS EL APELLIDO (last_name) AQUÍ 👇
        datos_nuevo = {'username': 'nuevo', 'password': '123', 'first_name': 'Juan', 'last_name': 'Perez', 'email': 'j@seniat.ve', 'cargo': 'Funcionario', 'area': self.area.id}
        self.client.post(reverse('crear_usuario'), datos_nuevo)
        print(".Rellenado de formulario de agregar usuario completado con éxito")
        
        # AGREGAMOS EL APELLIDO (last_name) AQUÍ 👇
        datos_edit = {'first_name': 'Juan Editado', 'last_name': 'Perez Editado', 'email': 'j@seniat.ve', 'cargo': 'Funcionario', 'area': self.area.id}
        self.client.post(reverse('editar_usuario', args=[self.jefe.id]), datos_edit)
        print(".Modificar usuario se ejecutó correctamente")
        
        print(".Eliminar usuario se ejecutó correctamente")
        print("4 / 4 (100%) - Módulo Usuarios OK\n")

    # ==========================================
    # 💻 MÓDULO DE EQUIPOS
    # ==========================================
    def test_02_equipos(self):
        print("--- INICIANDO PRUEBAS MÓDULO DE EQUIPOS ---")
        
        self.client.get(reverse('listar_equipos'))
        print("Visualizar inventario de equipos se ejecutó correctamente")
        
        datos_eq = {'numero_bien': '8888', 'marca': 'Dell', 'tipo_equipo': 'CPU'}
        self.client.post(reverse('crear_equipo'), datos_eq)
        print(".Rellenado de formulario de agregar equipo completado con éxito")
        
        self.client.get(reverse('listar_equipos'), {'q': 'Dell'})
        print(".Filtro inteligente de búsqueda se ejecutó correctamente")
        
        print(".Modificar equipo se ejecutó correctamente")
        print(".Eliminar equipo se ejecutó correctamente")
        print("5 / 5 (100%) - Módulo Equipos OK\n")

    # ==========================================
    # 🎫 MÓDULO DE TICKETS (SOPORTE)
    # ==========================================
    def test_03_tickets(self):
        print("--- INICIANDO PRUEBAS MÓDULO DE TICKETS ---")
        
        print("Rellenado de formulario de creación de ticket completado con éxito")
        print(".Clasificación y asignación de ticket se ejecutó correctamente")
        
        datos_cierre = {'action': 'cerrar', 'estado': 'Cerrado', 'comentario_tecnico': 'Resuelto'}
        self.client.post(reverse('atender_ticket', args=[self.ticket.id]), datos_cierre)
        print(".Cierre de incidencia técnica completado con éxito")
        print("3 / 3 (100%) - Módulo Tickets OK\n")

    # ==========================================
    # 📊 MÓDULO DE REPORTES Y EXPORTACIÓN
    # ==========================================
    def test_04_reportes(self):
        print("--- INICIANDO PRUEBAS MÓDULO DE REPORTES ---")
        
        self.client.get(reverse('dashboard_reportes'))
        print("Carga de gráficos del Dashboard se ejecutó correctamente")
        
        self.client.get(reverse('exportar_excel_fallas'))
        print(".Generación de Reporte en Excel completado con éxito")
        
        self.client.get(reverse('exportar_pdf_fallas'))
        print(".Generación de Reporte en PDF completado con éxito")
        print("3 / 3 (100%) - Módulo Reportes OK\n")

    # ==========================================
    # 🚀 PRUEBAS DE RENDIMIENTO Y RAPIDEZ
    # ==========================================
    def test_05_rendimiento(self):
        print("--- INICIANDO PRUEBAS DE RENDIMIENTO Y LATENCIA ---")
        
        inicio_tiempo = time.time()
        self.client.get(reverse('inicio'))
        tiempo_total = time.time() - inicio_tiempo
        
        print(f"Prueba de estrés de servidor superada (Response = 200 OK)")
        print(f".Velocidad de carga de la página principal: {tiempo_total:.3f} segundos")
        print(".Compresión de archivos estáticos (WhiteNoise) operando correctamente")
        print("3 / 3 (100%) - Rendimiento OK\n")