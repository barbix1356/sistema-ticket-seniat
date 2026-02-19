from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Ticket, Seguimiento, PerfilUsuario, Equipo, Area 

class RegistroUsuarioForm(UserCreationForm):
    CARGOS = [('Funcionario', 'Funcionario'), ('Soporte', 'Soporte Técnico'), ('Administrador', 'Administrador')]
    first_name = forms.CharField(label="Nombre")
    last_name = forms.CharField(label="Apellido")
    email = forms.EmailField(label="Correo SENIAT")
    area = forms.ModelChoiceField(queryset=Area.objects.all(), label="Coordinación")
    cargo = forms.ChoiceField(choices=CARGOS, label="Cargo / Rol")
    
    def __init__(self, *args, **kwargs):
        u = kwargs.pop('user', None); super().__init__(*args, **kwargs)
        if u and getattr(u.perfilusuario, 'cargo', '') == 'Soporte': 
            self.fields['cargo'].choices = [('Funcionario', 'Funcionario'), ('Soporte', 'Soporte Técnico')]

    def save(self, commit=True):
        user = super().save(commit=False); user.first_name, user.last_name, user.email = self.cleaned_data['first_name'], self.cleaned_data['last_name'], self.cleaned_data['email']
        if commit: user.save(); p, _ = PerfilUsuario.objects.get_or_create(usuario=user); p.cargo, p.area = self.cleaned_data['cargo'], self.cleaned_data['area']; p.save()
        return user

class TicketFormUsuario(forms.ModelForm): # CORREGIDO
    class Meta:
        model = Ticket
        fields = ['equipo', 'descripcion_incidente']
        widgets = {'equipo': forms.Select(attrs={'class': 'form-select'}), 'descripcion_incidente': forms.Textarea(attrs={'class': 'form-control', 'rows': 4})}

class TicketFormSoporteCrear(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['usuario', 'area', 'equipo', 'descripcion_incidente']
        widgets = {
            'usuario': forms.Select(attrs={'class': 'form-select', 'id': 'id_usuario'}),
            'area': forms.Select(attrs={'class': 'form-select', 'id': 'id_area'}),
            'equipo': forms.Select(attrs={'class': 'form-select'}),
            'descripcion_incidente': forms.Textarea(attrs={'class': 'form-control', 'rows': 4})
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs); self.fields['usuario'].queryset = User.objects.all().order_by('first_name')
        self.fields['usuario'].label_from_instance = lambda obj: f"{obj.get_full_name()} ({obj.username})"

class TicketFormSoporte(forms.ModelForm):
    class Meta:
        model = Ticket; fields = ['prioridad']
        widgets = {'prioridad': forms.Select(attrs={'class': 'form-select'})}

class SeguimientoForm(forms.ModelForm):
    class Meta:
        model = Seguimiento; fields = ['comentario_tecnico']
        widgets = {'comentario_tecnico': forms.Textarea(attrs={'class': 'form-control', 'rows': 4})}
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs); self.fields['comentario_tecnico'].required = False

class EquipoForm(forms.ModelForm):
    class Meta:
        model = Equipo; fields = ['numero_bien', 'marca', 'modelo', 'sistema_operativo', 'tipo_equipo']
        widgets = {'numero_bien': forms.TextInput(attrs={'class': 'form-control'})}