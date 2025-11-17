from django import forms
from django.forms import modelformset_factory
from .models import Encuesta, OpcionEncuesta

# Formulario Principal para la Encuesta

class EncuestaForm(forms.ModelForm):
    
    fecha_limite_votacion = forms.DateTimeField(
        required=False,
        label='Límite para Votar (Opcional)',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'input-pill-style-text'})
    )

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None) 
        super().__init__(*args, **kwargs)

        if user and 'grupo' in self.fields:
            self.fields['grupo'].queryset = user.grupos_pertenece.select_related('id_admin') 
            self.fields['grupo'].empty_label = "Selecciona un Grupo"
            self.user = user  
            # Guardar usuario para validaciones

    class Meta:
        model = Encuesta
        fields = ['pregunta', 'grupo', 'fecha_limite_votacion'] 
        widgets = {
            'pregunta': forms.TextInput(attrs={
                'class': 'input-pill-style-text', 
                'placeholder': 'Ej: ¿Qué día nos juntamos?', 
                'style': 'height: auto; padding: 12px 20px;',
                'required': True 
            }),
            'grupo': forms.Select(attrs={ 
                'class': 'input-pill-style-select', 
                'style': 'padding: 12px 20px;',
                'required': True 
            }),
        }
        labels = {
            'pregunta': 'Pregunta de la Encuesta',
            'grupo': 'Selecciona Grupo',
        }
        
    def clean(self):
        cleaned_data = super().clean()
        grupo = cleaned_data.get('grupo')
        fecha_limite = cleaned_data.get('fecha_limite_votacion')
        
        # Validar que el usuario pertenece al grupo seleccionado
        if grupo and hasattr(self, 'user'):
            if not self.user.grupos_pertenece.filter(id=grupo.id).exists():
                raise forms.ValidationError('No tienes permisos para crear encuestas en este grupo.')
        
        # Validar que la fecha límite sea futura
        if fecha_limite:
            from django.utils import timezone
            if fecha_limite < timezone.now():
                self.add_error('fecha_limite_votacion', 'La fecha límite no puede ser en el pasado.')
        
        return cleaned_data

# Formularios Base para las Opciones

class OpcionTextoForm(forms.ModelForm):
    class Meta:
        model = OpcionEncuesta
        fields = ['texto_opcion'] 
        widgets = {
            'texto_opcion': forms.TextInput(attrs={
                'class': 'input-pill-style-text', 
                'placeholder': 'Opción de texto (Ej: Cine, Bar, Casa)',
                'style': 'height: auto; width: 100%;'
            }),
        }
        labels = {
            'texto_opcion': 'Opción',
        }

class OpcionFechaForm(forms.ModelForm):
    fecha_inicio = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'input-pill-style-text'}),
        label='Inicio del Evento'
    )
    fecha_fin = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'input-pill-style-text'}),
        label='Fin del Evento'
    )

    class Meta:
        model = OpcionEncuesta
        fields = ['fecha_inicio', 'fecha_fin']

# Formsets (Colecciones de Formularios)

OpcionTextoFormSet = modelformset_factory(
    OpcionEncuesta,
    form=OpcionTextoForm,
    fields=('texto_opcion',),
    extra=2, 
    can_delete=True
)

OpcionFechaFormSet = modelformset_factory(
    OpcionEncuesta,
    form=OpcionFechaForm,
    fields=('fecha_inicio', 'fecha_fin',),
    extra=2,
    can_delete=True
)