from django.db import models

class BloquearDia(models.Model):
    id_usuario = models.ForeignKey('usuario.Usuario', on_delete=models.CASCADE, db_column='id_usuario')  
    fecha = models.DateField() 
    motivo = models.CharField(max_length=255, blank=True, null=True) 
    
    class Meta:
        # Restricción esencial para que un día no se bloquee dos veces para el mismo usuario
        unique_together = ('id_usuario', 'fecha')