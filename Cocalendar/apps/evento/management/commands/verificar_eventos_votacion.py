# apps/evento/management/commands/verificar_eventos_votacion.py

from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.encuesta.models import Encuesta
from apps.evento.models import Evento


class Command(BaseCommand):
    help = 'Verifica el estado actual de eventos con votación'
    
    def handle(self, *args, **options):
        ahora = timezone.now()
        
        self.stdout.write('🔍 Verificando estado de eventos con votación...\n')
        
        # Verificar eventos propuestos
        eventos_propuestos = Evento.objects.filter(tipo=Evento.TIPO_PROPUESTO)
        self.stdout.write(f'📊 Eventos con tipo PROPUESTO: {eventos_propuestos.count()}')
        
        for evento in eventos_propuestos:
            try:
                encuesta = Encuesta.objects.get(id_evento=evento, tipo=Encuesta.TIPO_EVENTO)
                estado = "🟢 CERRADA" if encuesta.votacion_cerrada else "🔴 ACTIVA"
                limite = encuesta.fecha_limite_votacion
                vencida = limite < ahora if limite else False
                
                self.stdout.write(
                    f'  - "{evento.titulo}" (ID: {evento.pk})\n'
                    f'    Votación: {estado}\n'
                    f'    Límite: {limite}\n'
                    f'    Vencida: {"SÍ" if vencida else "NO"}\n'
                    f'    Fecha actual evento: {evento.fecha_inicio or "SIN DEFINIR"}\n'
                )
                
            except Encuesta.DoesNotExist:
                self.stdout.write(
                    f'  - ⚠️  "{evento.titulo}" (ID: {evento.pk}) - NO TIENE ENCUESTA'
                )
        
        # Verificar eventos definidos que vinieron de votación
        eventos_definidos = Evento.objects.filter(tipo=Evento.TIPO_DEFINIDO)
        eventos_con_votacion_cerrada = []
        
        for evento in eventos_definidos:
            try:
                encuesta = Encuesta.objects.get(id_evento=evento, tipo=Encuesta.TIPO_EVENTO)
                if encuesta.votacion_cerrada:
                    eventos_con_votacion_cerrada.append(evento)
            except Encuesta.DoesNotExist:
                pass
        
        self.stdout.write(f'\n📈 Eventos DEFINIDOS que vinieron de votación: {len(eventos_con_votacion_cerrada)}')
        
        for evento in eventos_con_votacion_cerrada:
            self.stdout.write(
                f'  - 🏆 "{evento.titulo}" (ID: {evento.pk})\n'
                f'    Fecha final: {evento.fecha_inicio} - {evento.fecha_fin}\n'
            )
        
        # Buscar votaciones vencidas no procesadas
        votaciones_vencidas = Encuesta.objects.filter(
            tipo=Encuesta.TIPO_EVENTO,
            fecha_limite_votacion__lt=ahora,
            votacion_cerrada=False
        )
        
        self.stdout.write(f'\n⏰ Votaciones VENCIDAS pendientes de procesar: {votaciones_vencidas.count()}')
        
        for encuesta in votaciones_vencidas:
            if encuesta.id_evento:
                self.stdout.write(
                    f'  - ⚠️  "{encuesta.id_evento.titulo}" (vencida: {encuesta.fecha_limite_votacion})'
                )
        
        if votaciones_vencidas.count() > 0:
            self.stdout.write(
                self.style.WARNING(
                    f'\n💡 Ejecuta: python manage.py procesar_votaciones_vencidas'
                )
            )