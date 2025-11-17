from django.db import models
from django.conf import settings 
from django.contrib.auth import get_user_model

User = get_user_model()

# Modelo de Grupo
class Grupo(models.Model):
    titulo = models.CharField(max_length=255, verbose_name="Título del Grupo") 
    
    descripcion = models.TextField(verbose_name="Descripción", blank=True, null=True) 
    
    color = models.CharField(max_length=7, blank=True, null=True, verbose_name="Color de Identificación") 
    
    id_admin = models.ForeignKey(
        'usuario.Usuario', 
        on_delete=models.CASCADE, 
        db_column='id_admin',
        related_name='grupos_administrados',
        verbose_name="Administrador"
    )

    miembros = models.ManyToManyField(
        User,
        through='UsuarioGrupo',
        related_name='grupos_pertenece',
        verbose_name="Miembros del Grupo"
    )
    
    def __str__(self):
        return self.titulo
    
    class Meta:
        verbose_name = "Grupo"
        verbose_name_plural = "Grupos"

# Modelo Intermedio para Miembros de Grupo (through model)

class UsuarioGrupo(models.Model):
    id_usuario = models.ForeignKey(
        'usuario.Usuario', 
        on_delete=models.CASCADE, 
        db_column='id_usuario', 
        verbose_name="Usuario"
    ) 
    id_grupo = models.ForeignKey(
        Grupo, 
        on_delete=models.CASCADE, 
        db_column='id_grupo', 
        verbose_name="Grupo"
    ) 
    rol = models.CharField(max_length=50, verbose_name="Rol en el Grupo") 
    
    descripcion_membresia = models.TextField(max_length=255, blank=True, null=True, verbose_name="Notas de Membresía")

    class Meta:
        verbose_name = "Miembro de Grupo"
        verbose_name_plural = "Miembros de Grupos"
        unique_together = ('id_usuario', 'id_grupo')

    def __str__(self):
        return f"{self.id_usuario.nombre} - {self.id_grupo.titulo} ({self.rol})"
    
# Modelo de Invitación

class GrupoInvitation(models.Model):
    grupo = models.ForeignKey('Grupo', on_delete=models.CASCADE, related_name='invitaciones_grupo')
    invitado = models.ForeignKey(User, on_delete=models.CASCADE, related_name='invitaciones_recibidas')
    invitador = models.ForeignKey(User, on_delete=models.CASCADE, related_name='invitaciones_enviadas')
    
    notificacion = models.OneToOneField('notificacion.Notificacion', on_delete=models.SET_NULL, null=True, blank=True, related_name='grupo_invitation')
    
    estado = models.CharField(max_length=10, default='PENDIENTE') # PENDIENTE, ACEPTADA, RECHAZADA
    fecha_envio = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('grupo', 'invitado')
        verbose_name = "Invitación a Grupo"
        verbose_name_plural = "Invitaciones a Grupos"
        
    def __str__(self):
        #   Usar 'nombre' para evitar el AttributeError
        return f"Invitación a {self.grupo.titulo} para {self.invitado.nombre}"

