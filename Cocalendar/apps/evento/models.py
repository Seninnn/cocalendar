from django.db import models
from apps.usuario.models import Usuario
from apps.grupo.models import Grupo 

class Evento(models.Model):
    
    # Constantes para el tipo de evento
    TIPO_DEFINIDO = 'D'
    TIPO_PROPUESTO = 'P'
    TIPO_CHOICES = [
        (TIPO_DEFINIDO, 'Definido (Fecha Fija)'),
        (TIPO_PROPUESTO, 'Propuesto (Votación de Fechas)'),
    ]
    
    id_evento = models.AutoField(primary_key=True)
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True, null=True)
    
    # Campo para el tipo de evento
    tipo = models.CharField(max_length=1, choices=TIPO_CHOICES, default=TIPO_DEFINIDO) 
    
    #  Fechas ahora son opcionales
    fecha_inicio = models.DateTimeField(blank=True, null=True) 
    fecha_fin = models.DateTimeField(blank=True, null=True) 
    
    lugar = models.CharField(max_length=255, blank=True, null=True) 
    estado = models.CharField(max_length=50, default='Pendiente') # Añadido un default
    
    id_grupo = models.ForeignKey(Grupo, on_delete=models.CASCADE, db_column='id_grupo', related_name='eventos_grupo') 
    id_creador = models.ForeignKey(Usuario, on_delete=models.CASCADE, db_column='id_creador', related_name='eventos_creados') 

    def __str__(self):
        return self.titulo
