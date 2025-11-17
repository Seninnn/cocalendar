# apps/evento/management/commands/procesar_votaciones_vencidas.py

from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.encuesta.models import Encuesta
from apps.evento.views import procesar_votacion_vencida


class Command(BaseCommand):
    help = 'Procesa todas las votaciones de eventos que han vencido y envía notificaciones'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Solo muestra qué votaciones se procesarían sin hacer cambios reales',
        )
    
    def handle(self, *args, **options):
        dry_run = options['dry_run']
        ahora = timezone.now()
        
        # Buscar encuestas de eventos vencidas y no procesadas
        votaciones_vencidas = Encuesta.objects.filter(
            tipo=Encuesta.TIPO_EVENTO,
            fecha_limite_votacion__lt=ahora,
            votacion_cerrada=False
        ).select_related('id_evento', 'id_evento__id_grupo')
        
        count = votaciones_vencidas.count()
        
        if count == 0:
            self.stdout.write(
                self.style.SUCCESS('✅ No hay votaciones de eventos vencidas para procesar.')
            )
            return
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(f'🔍 [DRY RUN] Se procesarían {count} votaciones vencidas:')
            )
            for encuesta in votaciones_vencidas:
                evento_titulo = getattr(encuesta.id_evento, 'titulo', 'Sin título')
                grupo_nombre = getattr(encuesta.id_evento.id_grupo, 'nombre', 'Sin grupo') if encuesta.id_evento else 'Sin grupo'
                self.stdout.write(
                    f'  - "{evento_titulo}" del grupo "{grupo_nombre}" '
                    f'(vencida: {encuesta.fecha_limite_votacion})'
                )
            return
        
        self.stdout.write(f'🔄 Procesando {count} votaciones vencidas...')
        
        procesadas_exitosamente = 0
        errores = 0
        
        for encuesta in votaciones_vencidas:
            try:
                evento_titulo = getattr(encuesta.id_evento, 'titulo', 'Sin título') if encuesta.id_evento else 'Sin evento'
                grupo_nombre = getattr(encuesta.id_evento.id_grupo, 'nombre', 'Sin grupo') if encuesta.id_evento and encuesta.id_evento.id_grupo else 'Sin grupo'
                
                exito = procesar_votacion_vencida(encuesta)
                if exito:
                    procesadas_exitosamente += 1
                    self.stdout.write(
                        f'✅ Procesada: "{evento_titulo}" del grupo "{grupo_nombre}"'
                    )
                else:
                    self.stdout.write(
                        f'⚠️  Sin votos: "{evento_titulo}" del grupo "{grupo_nombre}"'
                    )
                    procesadas_exitosamente += 1  # Contar como procesada aunque sin votos
                    
            except Exception as e:
                errores += 1
                evento_titulo = getattr(encuesta.id_evento, 'titulo', 'Sin título') if encuesta.id_evento else 'Sin evento'
                self.stdout.write(
                    self.style.ERROR(
                        f'  Error procesando "{evento_titulo}": {e}'
                    )
                )
        
        # Resumen final
        if errores == 0:
            self.stdout.write(
                self.style.SUCCESS(
                    f'🎉 ¡Completado! {procesadas_exitosamente} votaciones procesadas exitosamente.'
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    f'⚠️  Completado con errores: {procesadas_exitosamente} exitosas, {errores} errores.'
                )
            )