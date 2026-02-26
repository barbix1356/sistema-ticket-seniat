from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Ticket, PerfilUsuario, Equipo, Area 

class RegistroUsuarioForm(UserCreationForm):
    first_name = forms.CharField(label="Nombre", widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name = forms.CharField(label="Apellido", widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(label="Correo", widget=forms.EmailInput(attrs={'class': 'form-control'}))
    area = forms.ModelChoiceField(queryset=Area.objects.all(), label="Coordinación", widget=forms.Select(attrs={'class': 'form-select'}))
    
    # 1. AÑADIDO: Lista completa de roles idéntica a tu base de datos
    cargo = forms.ChoiceField(
        choices=[
            ('Funcionario', 'Funcionario'), 
            ('Soporte', 'Soporte Técnico'), 
            ('Supervisor', 'Supervisor de Soporte'),
            ('Administrador', 'Administrador del Sistema')
        ],
        label="Cargo", widget=forms.Select(attrs={'class': 'form-select'})
    )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name, user.last_name, user.email = self.cleaned_data['first_name'], self.cleaned_data['last_name'], self.cleaned_data['email']
        if commit:
            user.save()
            p, _ = PerfilUsuario.objects.get_or_create(usuario=user)
            p.cargo, p.area = self.cleaned_data['cargo'], self.cleaned_data['area']
            p.save()
        return user

class TicketFormUsuario(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['equipo', 'descripcion_incidente']
        widgets = {
            'equipo': forms.Select(attrs={'class': 'form-select'}),
            'descripcion_incidente': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'})
        }

class TicketFormSoporteCrear(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['usuario', 'area', 'equipo', 'descripcion_incidente']
        widgets = {
            'usuario': forms.Select(attrs={'class': 'form-select'}),
            'area': forms.Select(attrs={'class': 'form-select'}),
            'equipo': forms.Select(attrs={'class': 'form-select'}),
            'descripcion_incidente': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'})
        }

class TicketFormSoporte(forms.ModelForm):
    prioridad = forms.ChoiceField(
        choices=[('Baja', 'Baja'), ('Media', 'Media'), ('Alta', 'Alta')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Ticket
        fields = ['prioridad', 'asignado_a', 'comentario_tecnico'] 
        widgets = {
            'asignado_a': forms.Select(attrs={'class': 'form-select'}),
            'comentario_tecnico': forms.Textarea(attrs={
                'rows': 4, 
                'class': 'form-control', 
                'placeholder': 'Describa la solución técnica aplicada...'
            })
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['comentario_tecnico'].required = False 
        self.fields['asignado_a'].required = False
        
        # 2. AÑADIDO: Filtramos la lista para ocultar a los Administradores y Superusuarios.
        # Ahora solo aparecerán los usuarios que tengan el cargo "Soporte"
        self.fields['asignado_a'].queryset = User.objects.filter(
            perfilusuario__cargo='Soporte'
        ).order_by('first_name')

class EquipoForm(forms.ModelForm):
    class Meta:
        model = Equipo
        fields = '__all__'
        widgets = {
            'numero_bien': forms.TextInput(attrs={'class': 'form-control'}),
            'marca': forms.TextInput(attrs={'class': 'form-control'}),
            'tipo_equipo': forms.Select(attrs={'class': 'form-select'}),
        }