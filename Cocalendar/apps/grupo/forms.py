from django import forms
from .models import Grupo, GrupoInvitation
from django.contrib.auth import get_user_model

User = get_user_model()

# Formulario para Crear/Editar Grupos

class GrupoForm(forms.ModelForm):
    class Meta:
        model = Grupo
        fields = ['titulo', 'descripcion', 'color'] # Usa 'color'
        widgets = {
            'titulo': forms.TextInput(attrs={
                'class': 'form-input w-full p-3 border border-gray-300 rounded-xl shadow-sm focus:ring-indigo-500 focus:border-indigo-500 transition duration-150 ease-in-out',
                'placeholder': 'Ej. Equipo de Proyecto o Amigos de Viaje'
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-textarea w-full p-3 border border-gray-300 rounded-xl shadow-sm focus:ring-indigo-500 focus:border-indigo-500 transition duration-150 ease-in-out',
                'rows': 3,
                'placeholder': 'Describe brevemente el propósito de tu grupo...'
            }),
            'color': forms.TextInput(attrs={ # Usa 'color'
                'class': 'form-input h-10 w-10 border-none p-0 cursor-pointer rounded-xl shadow-sm',
                'type': 'color',
                'value': '#4a90e2'
            }),
        }

# Formulario para Enviar Invitaciones (Campo de Texto)

class GrupoMemberForm(forms.Form):
    invitee_identifier = forms.CharField(
        label="Correo Electrónico o Nombre de Usuario",
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-input w-full p-3 border border-gray-300 rounded-xl shadow-sm focus:ring-indigo-500 focus:border-indigo-500',
            'placeholder': 'Ej: nombre.apellido@ejemplo.com o nombre_usuario'
        })
    )

    def __init__(self, *args, **kwargs):
        self.grupo_instance = kwargs.pop('grupo_instance', None)
        super().__init__(*args, **kwargs)


    def clean_invitee_identifier(self):
        from django.db.models import Q
        
        identifier = self.cleaned_data.get('invitee_identifier')
        
        #  Usar Q objects para una sola query optimizada
        member = User.objects.filter(
            Q(email__iexact=identifier) | Q(nombre__iexact=identifier)
        ).first()
        
        if not member:
            raise forms.ValidationError(
                "No se encontró ningún usuario con ese identificador."
            )

        #  Validar que no sea el administrador
        if self.grupo_instance and member.id == self.grupo_instance.id_admin.id:  # type: ignore
            raise forms.ValidationError("No puedes invitar al administrador del grupo (ya es miembro).")

        # Validar que no sea ya un miembro
        if self.grupo_instance and member in self.grupo_instance.miembros.all():
            raise forms.ValidationError("Este usuario ya es miembro del grupo.")

        # Validar que no tenga una invitación pendiente
        if self.grupo_instance and GrupoInvitation.objects.filter(
            grupo=self.grupo_instance,
            invitado=member,
            estado='PENDIENTE'
        ).exists():
            raise forms.ValidationError("Este usuario ya tiene una invitación pendiente para este grupo.")
           
        return member