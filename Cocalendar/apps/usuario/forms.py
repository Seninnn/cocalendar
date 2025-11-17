from django import forms
from .models import Usuario, DiaBloqueado
from django.core.exceptions import ValidationError
from django.forms import modelformset_factory
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password



# FORMULARIO DE REGISTRO (NO ASOCIADO A MODELO)

class RegistroUsuarioForm(forms.Form):
    
    nombre = forms.CharField(label='Nombre', max_length=100, 
                             widget=forms.TextInput(attrs={'placeholder': 'Nombre Completo', 'class': 'input-pill-style'}))
                             
    email = forms.EmailField(label='Email', 
                             widget=forms.EmailInput(attrs={'placeholder': 'Correo Electrónico', 'class': 'input-pill-style'}))
                             
    contrasena1 = forms.CharField(
        label='Contraseña', 
        widget=forms.PasswordInput(attrs={'placeholder': 'Contraseña', 'class': 'input-pill-style'}),
        max_length=128
    )
    
    contrasena2 = forms.CharField(
        label='Confirmar Contraseña', 
        widget=forms.PasswordInput(attrs={'placeholder': 'Repetir Contraseña', 'class': 'input-pill-style'}),
        max_length=128
    )

    def clean_contrasena1(self):
        contrasena1 = self.cleaned_data.get('contrasena1')
        
        #   Validar fortaleza de contraseña
        if contrasena1:
            try:
                validate_password(contrasena1)
            except ValidationError as e:
                raise forms.ValidationError(e)
                
        return contrasena1

    def clean(self):
        cleaned_data = super().clean()
        contrasena1 = cleaned_data.get("contrasena1")
        contrasena2 = cleaned_data.get("contrasena2")

        #   Solo verificar que las contraseñas coincidan
        # La validación de email único se hace en la view
        if contrasena1 and contrasena2 and contrasena1 != contrasena2:
            raise ValidationError("Las contraseñas no coinciden.")

        return cleaned_data

# FORMULARIOS PARA LA VISTA DE AJUSTES

# Formulario para modificar datos generales y Email
class AjustesUsuarioForm(forms.ModelForm):
    email = forms.EmailField(
        label='Correo Electrónico',
        widget=forms.EmailInput(attrs={'class': 'input-pill-style'})
    )
    
    class Meta:
        model = Usuario
        fields = ['nombre', 'email'] 
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'input-pill-style'}),
        }

# Formulario para el Cambio de Contraseña
class CambioContrasenaForm(PasswordChangeForm):
    """Extiende el formulario estándar de Django para aplicar el estilo."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Aplicar estilos a los campos de contraseña
        self.fields['old_password'].widget.attrs.update({
            'class': 'input-pill-style',
            'placeholder': 'Contraseña Actual'
        })
        self.fields['new_password1'].widget.attrs.update({
            'class': 'input-pill-style',
            'placeholder': 'Nueva Contraseña'
        })
        self.fields['new_password2'].widget.attrs.update({
            'class': 'input-pill-style',
            'placeholder': 'Confirmar Nueva Contraseña'
        })
        
        # Traducir las etiquetas
        self.fields['old_password'].label = 'Contraseña Actual'
        self.fields['new_password1'].label = 'Nueva Contraseña'
        self.fields['new_password2'].label = 'Confirmar Nueva Contraseña'
        
    class Meta:
        # Se hereda de PasswordChangeForm
        pass

# Formulario Base para un solo Día Bloqueado
class DiaBloqueadoBaseForm(forms.ModelForm):
    class Meta:
        model = DiaBloqueado
        fields = ['fecha']
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date', 'class': 'input-pill-style'}),
        }
        
    def clean_fecha(self):
        from django.utils import timezone
        
        fecha = self.cleaned_data.get('fecha')
        
        #   Validar que la fecha no sea en el pasado
        if fecha and fecha < timezone.now().date():
            raise ValidationError('No puedes bloquear fechas en el pasado.')
            
        return fecha

# Formset para manejar múltiples Días Bloqueados
DiaBloqueadoFormSet = modelformset_factory(
    DiaBloqueado,
    form=DiaBloqueadoBaseForm,
    fields=('fecha',),
    extra=3, # Muestra 3 campos vacíos para añadir nuevos días
    can_delete=True, # Permite eliminar días existentes
)