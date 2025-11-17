from django import forms
from django.forms import modelformset_factory
from django.utils import timezone
from apps.grupo.models import Grupo 
from apps.encuesta.models import OpcionEncuesta 
from .models import Evento 

# Formulario Principal: Evento

class EventoForm(forms.ModelForm):
    
    # CAMPO AÑADIDO: Límite de tiempo para la votación
    fecha_limite_votacion = forms.DateTimeField(
        required=False,
        label='Límite de Votación',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'input-pill-style'})
    )
    
    class Meta:
        model = Evento
        fields = ['titulo', 'descripcion', 'tipo', 'fecha_inicio', 'fecha_fin', 'lugar', 'id_grupo']
        
        widgets = {
            'fecha_inicio': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'input-pill-style'}),
            'fecha_fin': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'input-pill-style'}),
            'titulo': forms.TextInput(attrs={'class': 'input-pill-style', 'placeholder': 'Título del Evento'}),
            'descripcion': forms.Textarea(attrs={'class': 'input-pill-style', 'placeholder': 'Descripción del Evento', 'rows': 3}),
            'lugar': forms.TextInput(attrs={'class': 'input-pill-style', 'placeholder': 'Lugar del Evento'}),
            'id_grupo': forms.Select(attrs={'class': 'input-pill-style'}),
            'tipo': forms.Select(attrs={'class': 'input-pill-style'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None) 
        super().__init__(*args, **kwargs)

        if user is not None:
            grupos_usuario = Grupo.objects.filter(
                usuariogrupo__id_usuario=user
            ).select_related('id_admin') 
            
            self_group_field = self.fields.get('id_grupo')
            if self_group_field:
                self_group_field.queryset = grupos_usuario
                
                if not grupos_usuario.exists():
                    self_group_field.choices = [('', 'No tienes grupos disponibles')]
                    self_group_field.widget.attrs['disabled'] = 'disabled'
                    
            # Guardar usuario para validaciones
            self.user = user

    def clean(self):
        cleaned_data = super().clean()
        tipo = cleaned_data.get('tipo') 
        fecha_inicio = cleaned_data.get('fecha_inicio')
        fecha_fin = cleaned_data.get('fecha_fin')
        fecha_limite = cleaned_data.get('fecha_limite_votacion')
        
        # Validar que las fechas sean futuras
        ahora = timezone.now()
        
        if fecha_inicio and fecha_inicio < ahora:
            self.add_error('fecha_inicio', 'La fecha de inicio no puede ser en el pasado.')
            
        if fecha_fin and fecha_fin < ahora:
            self.add_error('fecha_fin', 'La fecha de fin no puede ser en el pasado.')
            
        if fecha_limite and fecha_limite < ahora:
            self.add_error('fecha_limite_votacion', 'El límite de votación no puede ser en el pasado.')
        
        # CORRECCIÓN: Validar permisos del grupo
        grupo = cleaned_data.get('id_grupo')
        if grupo and hasattr(self, 'user'):
            from apps.grupo.models import UsuarioGrupo
            if not UsuarioGrupo.objects.filter(id_usuario=self.user, id_grupo=grupo).exists():
                self.add_error('id_grupo', 'No tienes permisos para crear eventos en este grupo.')
        
        if tipo == Evento.TIPO_DEFINIDO: 
            if not fecha_inicio:
                self.add_error('fecha_inicio', 'La fecha de inicio es requerida para eventos definidos.')
            if not fecha_fin:
                self.add_error('fecha_fin', 'La fecha de fin es requerida para eventos definidos.')

        # Si es Propuesto, necesita límite de votación.
        if tipo == Evento.TIPO_PROPUESTO:
            if not fecha_limite:
                self.add_error('fecha_limite_votacion', 'La fecha límite de votación es requerida para eventos propuestos.')

        if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
            raise forms.ValidationError('La fecha de inicio no puede ser posterior a la fecha de fin.')
            
        return cleaned_data


# Formulario para Opciones de Fecha (Evento Sugerencia)

class OpcionEventoForm(forms.ModelForm): 
    class Meta:
        model = OpcionEncuesta
        fields = ['fecha_inicio', 'fecha_fin'] 
        widgets = {
            'fecha_inicio': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'input-pill-style'}),
            'fecha_fin': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'input-pill-style'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        fecha_inicio = cleaned_data.get('fecha_inicio')
        fecha_fin = cleaned_data.get('fecha_fin')
        
        # Validar fechas futuras
        ahora = timezone.now()
        
        if fecha_inicio and fecha_inicio < ahora:
            raise forms.ValidationError('La fecha de inicio de la opción no puede ser en el pasado.')
            
        if fecha_fin and fecha_fin < ahora:
            raise forms.ValidationError('La fecha de fin de la opción no puede ser en el pasado.')

        if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
              raise forms.ValidationError('La fecha de inicio no puede ser posterior a la fecha de fin en la opción.')
              
        return cleaned_data


# Model Formset para Opciones de Fecha

OpcionEventoFormSet = modelformset_factory(
    model=OpcionEncuesta,
    form=OpcionEventoForm, 
    extra=2 ,
    can_delete=True,
    fields=('fecha_inicio', 'fecha_fin',),
)