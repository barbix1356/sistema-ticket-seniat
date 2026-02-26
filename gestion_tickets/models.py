from django.db import models
from django.contrib.auth.models import User

class Area(models.Model):
    nombre_area = models.CharField(max_length=100)
    def __str__(self): return self.nombre_area

class Equipo(models.Model):
    TIPOS = [('Laptop', 'Laptop'), ('Computadora', 'Computadora'), ('Monitor', 'Monitor'), ('Impresora', 'Impresora'), ('Otros', 'Otros')]
    numero_bien = models.CharField(max_length=50, unique=True)
    marca = models.CharField(max_length=50)
    modelo = models.CharField(max_length=50, blank=True, null=True)
    sistema_operativo = models.CharField(max_length=50, blank=True, null=True)
    tipo_equipo = models.CharField(max_length=50, choices=TIPOS, default='Computadora')
    def __str__(self): return f"{self.marca} ({self.numero_bien})"

class Ticket(models.Model):
    ESTADOS = [('Abierto', 'Abierto'), ('En Progreso', 'En Progreso'), ('Cerrado', 'Cerrado')]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    area = models.ForeignKey(Area, on_delete=models.CASCADE)
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE)
    descripcion_incidente = models.TextField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default='Abierto')
    
#  NUEVO CAMPO: ¿Quién está resolviendo esto?
    asignado_a = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='tickets_asignados',
        verbose_name='Técnico Asignado'
    )

    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    comentario_tecnico = models.TextField(blank=True, null=True)
    fecha_cierre = models.DateTimeField(blank=True, null=True)
    prioridad = models.CharField(max_length=20, default='4_Sin_Clasificar') # Se queda en DB por compatibilidad

    def __str__(self): return f"Ticket #{self.id} - {self.usuario.username}"

class PerfilUsuario(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    area = models.ForeignKey(Area, on_delete=models.SET_NULL, null=True, blank=True)
    
    # 🌟 Añadido rol de supervisor
    CARGOS = [
        ('Funcionario', 'Funcionario'),
        ('Soporte', 'Soporte Técnico'),
        ('Supervisor', 'Supervisor de Soporte'),  # <-- ESTE ES EL NUEVO
        ('Administrador', 'Administrador del Sistema'),
    ]
    cargo = models.CharField(max_length=20, choices=CARGOS, default='Funcionario')

    def __str__(self):
        return f"{self.usuario.username} - {self.cargo}"