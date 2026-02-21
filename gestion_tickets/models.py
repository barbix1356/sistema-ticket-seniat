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
    # Claves numéricas aseguran el orden: 1 siempre arriba de 4
    PRIORIDADES = [
        ('1_Alta', 'Alta 🔥'),
        ('2_Media', 'Media ⚠️'),
        ('3_Baja', 'Baja 🟢'),
        ('4_Sin_Clasificar', 'Sin Clasificar ⚪'),
    ]
    ESTADOS = [('Abierto', 'Abierto'), ('En Progreso', 'En Progreso'), ('Cerrado', 'Cerrado')]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    area = models.ForeignKey(Area, on_delete=models.CASCADE)
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE)
    descripcion_incidente = models.TextField()
    prioridad = models.CharField(max_length=20, choices=PRIORIDADES, default='4_Sin_Clasificar')
    estado = models.CharField(max_length=20, choices=ESTADOS, default='Abierto')
    
    # Registro de Tiempos
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    # Informe Técnico (ahora dentro del ticket)
    comentario_tecnico = models.TextField(blank=True, null=True)
    fecha_cierre = models.DateTimeField(blank=True, null=True)

    def __str__(self): return f"Ticket #{self.id} - {self.usuario.username}"

class PerfilUsuario(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    cargo = models.CharField(max_length=50, default='Funcionario')
    area = models.ForeignKey(Area, on_delete=models.SET_NULL, null=True, blank=True)
    def __str__(self): return f"{self.usuario.username} - {self.cargo}"