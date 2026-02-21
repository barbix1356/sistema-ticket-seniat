from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Ticket, PerfilUsuario, Equipo, Area 

class RegistroUsuarioForm(UserCreationForm):
    first_name = forms.CharField(label="Nombre")
    last_name = forms.CharField(label="Apellido")
    email = forms.EmailField(label="Correo")
    area = forms.ModelChoiceField(queryset=Area.objects.all(), label="Coordinación")
    cargo = forms.ChoiceField(choices=[('Funcionario', 'Funcionario'), ('Soporte', 'Soporte'), ('Administrador', 'Administrador')], label="Cargo")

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
        widgets = {'descripcion_incidente': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'})}

class TicketFormSoporteCrear(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['usuario', 'area', 'equipo', 'descripcion_incidente']
        widgets = {'descripcion_incidente': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'})}

class TicketFormSoporte(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['prioridad', 'comentario_tecnico']
        widgets = {
            'prioridad': forms.Select(attrs={'class': 'form-select'}),
            'comentario_tecnico': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Describa la solución aplicada...'})}

class EquipoForm(forms.ModelForm):
    class Meta:
        model = Equipo
        fields = '__all__'