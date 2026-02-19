from django.db import models
from django.contrib.auth.models import User

class Area(models.Model):
    nombre_area = models.CharField(max_length=100)
    def __str__(self): return self.nombre_area

class Equipo(models.Model):
    numero_bien = models.CharField(max_length=50, unique=True)
    marca = models.CharField(max_length=50)
    modelo = models.CharField(max_length=50, blank=True, null=True)
    sistema_operativo = models.CharField(max_length=50, blank=True, null=True)
    tipo_equipo = models.CharField(max_length=50)
    def __str__(self): return f"{self.marca} ({self.numero_bien})"

class Prioridad(models.Model):
    nivel_prioridad = models.CharField(max_length=20)
    def __str__(self): return self.nivel_prioridad

class EstadoTicket(models.Model):
    nombre_estado = models.CharField(max_length=20)
    def __str__(self): return self.nombre_estado

class Seguimiento(models.Model):
    comentario_tecnico = models.TextField()
    fecha_cierre = models.DateTimeField(auto_now_add=True)

class Ticket(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    area = models.ForeignKey(Area, on_delete=models.CASCADE)
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE)
    descripcion_incidente = models.TextField()
    prioridad = models.ForeignKey(Prioridad, on_delete=models.SET_NULL, null=True, blank=True)
    estado = models.ForeignKey(EstadoTicket, on_delete=models.CASCADE)
    seguimiento = models.OneToOneField(Seguimiento, on_delete=models.SET_NULL, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self): return f"Ticket #{self.id} - {self.usuario.username}"

class PerfilUsuario(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    cargo = models.CharField(max_length=50, default='Funcionario')
    area = models.ForeignKey(Area, on_delete=models.SET_NULL, null=True, blank=True)
    def __str__(self): return f"{self.usuario.username} - {self.cargo}"