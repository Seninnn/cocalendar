from django.db import models

class Encuesta(models.Model):
    # Tipos de Encuesta
    TIPO_EVENTO = 'EVENTO'
    TIPO_GENERAL = 'GENERAL'
    TIPOS = [
        (TIPO_EVENTO, 'Votación de Fecha de Evento'),
        (TIPO_GENERAL, 'Encuesta General'),
    ]

    id_encuesta = models.AutoField(primary_key=True)
    
    # RELACIONES Y CAMPOS PRINCIPALES
    id_evento = models.ForeignKey(
        'evento.Evento', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='encuestas'
    )
    pregunta = models.CharField(max_length=255, null=True, blank=True)
    tipo = models.CharField(max_length=10, choices=TIPOS, default=TIPO_GENERAL)
    grupo = models.ForeignKey('grupo.Grupo', on_delete=models.CASCADE)
    creador = models.ForeignKey('usuario.Usuario', on_delete=models.CASCADE)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    # CAMPOS PARA EL CIERRE DE VOTACIÓN
    fecha_limite_votacion = models.DateTimeField(
        null=True, 
        blank=True, 
        verbose_name="Fecha límite para votar"
    )
    votacion_cerrada = models.BooleanField(
        default=False, 
        verbose_name="Votación cerrada y procesada"
    )
    
    def __str__(self):
        if self.tipo == self.TIPO_GENERAL and self.pregunta:
            return self.pregunta
        elif self.id_evento:
             return f"Votación para Evento: {self.id_evento.titulo}"
        return "Encuesta sin título"


class OpcionEncuesta(models.Model):
    id_opcion = models.AutoField(primary_key=True)
    encuesta = models.ForeignKey(
        Encuesta, 
        on_delete=models.CASCADE, 
        related_name='opciones'
    )
    
    # CAMPOS DE FECHA Y TEXTO (Solo uno será usado dependiendo del tipo de encuesta)
    fecha_inicio = models.DateTimeField(null=True, blank=True) 
    fecha_fin = models.DateTimeField(null=True, blank=True) 
    texto_opcion = models.CharField(max_length=255, null=True, blank=True)
    
    @property
    def conteo_votos(self):
        return self.votos.count()

    def __str__(self):
        if self.fecha_inicio:
            return f"Fecha: {self.fecha_inicio.strftime('%d %b %H:%M')}"
        return self.texto_opcion or "Opción sin texto"

class Voto(models.Model):
    id_voto = models.AutoField(primary_key=True)
    opcion = models.ForeignKey(OpcionEncuesta, on_delete=models.CASCADE, related_name='votos')
    usuario = models.ForeignKey('usuario.Usuario', on_delete=models.CASCADE)
    fecha_voto = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('opcion', 'usuario')

    def __str__(self):
        return f"Voto de {self.usuario} por {self.opcion}"