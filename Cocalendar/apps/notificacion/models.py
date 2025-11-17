from django.db import models
from django.urls import reverse

class Notificacion(models.Model):
    #    Agregado related_name='notificaciones'
    id_usuario = models.ForeignKey('usuario.Usuario', on_delete=models.CASCADE, db_column='id_usuario', related_name='notificaciones')
    tipo = models.CharField(max_length=50) 
    mensaje = models.TextField() 
    fecha_hora = models.DateTimeField(auto_now_add=True) 
    leida = models.BooleanField(default=False) 

    encuesta = models.ForeignKey('encuesta.Encuesta', on_delete=models.CASCADE, null=True, blank=True, related_name='notificaciones_encuesta')
    # Campo para almacenar la URL a donde debe redirigir
    url_accion = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        ordering = ['-fecha_hora']

    def get_absolute_url(self):
        if self.url_accion:
            return self.url_accion
        return reverse('notificacion:lista') # Redirección por defecto