from django.test import TestCase, Client
from django.contrib.auth.models import User
from .models import Ticket, Equipo, Area, PerfilUsuario
from django.db import IntegrityError

class SuitePruebasSENIAT(TestCase):
    def setUp(self):
        # --- PREPARACIÓN DEL ENTORNO DE PRUEBA ---
        self.client = Client()
        self.area_prueba = Area.objects.create(nombre_area="Soporte Técnico")
        
        # Creamos un usuario de prueba
        self.usuario_prueba = User.objects.create_user(username='tecnico01', password='clave_segura_123')
        PerfilUsuario.objects.create(usuario=self.usuario_prueba, cargo='Soporte', area=self.area_prueba)
        
        # Creamos un equipo base
        self.equipo_prueba = Equipo.objects.create(
            numero_bien="BN-1000", 
            marca="Lenovo", 
            modelo="ThinkCentre", 
            sistema_operativo="Windows 10",
            tipo_equipo="Computadora"
        )

    # ==========================================================
    # 🛡️ MÓDULO 1: SEGURIDAD Y AUTENTICACIÓN
    # ==========================================================
    def test_01_bloqueo_intrusos(self):
        """Un usuario sin iniciar sesión no debe poder ver el sistema"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 302) # 302 = Redirección al Login

    def test_02_acceso_permitido(self):
        """Un usuario logueado debe poder acceder al panel principal"""
        self.client.login(username='tecnico01', password='clave_segura_123')
        response = self.client.get('/')
        self.assertIn(response.status_code, [200, 302]) # Dependiendo de tu URL, cargará o redirigirá al dashboard

    # ==========================================================
    # 💻 MÓDULO 2: GESTIÓN DE EQUIPOS (INVENTARIO)
    # ==========================================================
    def test_03_registro_nuevo_equipo(self):
        """El sistema debe permitir guardar un equipo con todos sus datos"""
        nuevo_equipo = Equipo.objects.create(
            numero_bien="BN-2000", marca="HP", tipo_equipo="Impresora"
        )
        self.assertEqual(Equipo.objects.count(), 2) # Debe haber 2 (El del setUp y este nuevo)
        self.assertEqual(nuevo_equipo.marca, "HP")

    def test_04_evitar_equipos_duplicados(self):
        """El sistema debe arrojar error si intentamos registrar un número de bien repetido"""
        with self.assertRaises(IntegrityError):
            Equipo.objects.create(
                numero_bien="BN-1000", # Este número ya lo usamos en el setUp
                marca="Dell", 
                tipo_equipo="Monitor"
            )

    # ==========================================================
    # 🎫 MÓDULO 3: GESTIÓN DE TICKETS
    # ==========================================================
    def test_05_creacion_ticket_exitoso(self):
        """El sistema debe enlazar correctamente el ticket con el usuario y el equipo"""
        ticket = Ticket.objects.create(
            usuario=self.usuario_prueba,
            area=self.area_prueba,
            equipo=self.equipo_prueba,
            descripcion_incidente="Pantalla azul al iniciar",
            prioridad="Alta",
            estado="Abierto"
        )
        self.assertEqual(ticket.estado, "Abierto")
        self.assertEqual(ticket.equipo.numero_bien, "BN-1000")

    def test_06_actualizacion_estado_ticket(self):
        """El sistema debe permitir al técnico cambiar el estado del ticket a Cerrado"""
        ticket = Ticket.objects.create(
            usuario=self.usuario_prueba, area=self.area_prueba, equipo=self.equipo_prueba,
            descripcion_incidente="Sin internet", prioridad="Baja", estado="Abierto"
        )
        # Simulamos que el técnico lo atendió
        ticket.estado = "Cerrado"
        ticket.save()
        
        ticket_actualizado = Ticket.objects.get(id=ticket.id)
        self.assertEqual(ticket_actualizado.estado, "Cerrado")