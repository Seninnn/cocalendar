from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import CreateView, DetailView, ListView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse 
from django.db import transaction
from django.views import View 
from django.http import JsonResponse, HttpResponseRedirect 
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Q, Count
from django.utils import timezone 

# Modelos y Formularios
from .models import Evento
from .forms import EventoForm, OpcionEventoFormSet
from apps.encuesta.models import Encuesta, OpcionEncuesta 
from apps.usuario.models import DiaBloqueado
from apps.grupo.models import UsuarioGrupo
from apps.notificacion.models import Notificacion 


def enviar_notificacion_votacion_evento(evento, encuesta):
    try:
        # Obtener todos los miembros del grupo (excepto el creador)
        miembros = UsuarioGrupo.objects.filter(
            id_grupo=evento.id_grupo
        ).exclude(
            id_usuario=evento.id_creador
        ).select_related('id_usuario')
        
        # Crear notificaciones para cada miembro
        notificaciones = []
        for miembro in miembros:
            notificacion = Notificacion(
                id_usuario=miembro.id_usuario,
                tipo='NUEVA_VOTACION_EVENTO',
                mensaje=f'🗳️ {evento.id_creador.nombre} ha propuesto el evento "{evento.titulo}" en {evento.id_grupo.nombre}. ¡Vota por tu fecha preferida antes del {encuesta.fecha_limite_votacion.strftime("%d/%m/%Y a las %H:%M")}!',
                encuesta=encuesta,
                url_accion=f'/encuesta/{encuesta.id_encuesta}/'
            )
            notificaciones.append(notificacion)
        
        # Crear todas las notificaciones en una sola consulta
        if notificaciones:
            Notificacion.objects.bulk_create(notificaciones)
            print(f'✅ Se enviaron {len(notificaciones)} notificaciones para la votación del evento "{evento.titulo}"')
            
    except Exception as e:
        print(f'  Error al enviar notificaciones de votación: {e}')


def enviar_notificacion_resultado_votacion(evento, opcion_ganadora=None):
    try:
        # Obtener todos los miembros del grupo
        miembros = UsuarioGrupo.objects.filter(
            id_grupo=evento.id_grupo
        ).select_related('id_usuario')
        
        # Preparar el mensaje según si hay ganador o no
        if opcion_ganadora:
            mensaje = f'🏆 La votación para "{evento.titulo}" ha terminado. Fecha ganadora: {opcion_ganadora.fecha_inicio.strftime("%d/%m/%Y de %H:%M")} a {opcion_ganadora.fecha_fin.strftime("%H:%M")}. ¡Apúntalo en tu calendario!'
        else:
            mensaje = f'⚠️ La votación para "{evento.titulo}" ha terminado sin votos suficientes. El evento necesita ser reprogramado.'
        
        # Crear notificaciones para cada miembro
        notificaciones = []
        for miembro in miembros:
            notificacion = Notificacion(
                id_usuario=miembro.id_usuario,
                tipo='VOTACION_EVENTO_FINALIZADA',
                mensaje=mensaje,
                url_accion=f'/evento/{evento.pk}/'
            )
            notificaciones.append(notificacion)
        
        # Crear todas las notificaciones en una sola consulta
        if notificaciones:
            Notificacion.objects.bulk_create(notificaciones)
            print(f'✅ Se enviaron {len(notificaciones)} notificaciones del resultado de "{evento.titulo}"')
            
    except Exception as e:
        print(f'  Error al enviar notificaciones de resultado: {e}')


def procesar_votacion_vencida(encuesta):
    if encuesta.votacion_cerrada:
        return True
        
    with transaction.atomic():
        opcion_ganadora = OpcionEncuesta.objects.filter(
            encuesta=encuesta
        ).annotate(
            num_votos=Count('votos')
        ).order_by('-num_votos').first() 


        # Prints para guardar los datos de la opción ganadora
        if opcion_ganadora and opcion_ganadora.num_votos > 0:
            evento = encuesta.id_evento
            print(f'🏆 Procesando votación ganadora para evento "{evento.titulo}"')
            print(f'   📅 Nueva fecha: {opcion_ganadora.fecha_inicio} - {opcion_ganadora.fecha_fin}')
            print(f'   🗳️ Votos recibidos: {opcion_ganadora.num_votos}')
            
            evento.tipo = evento.TIPO_DEFINIDO 
            evento.fecha_inicio = opcion_ganadora.fecha_inicio
            evento.fecha_fin = opcion_ganadora.fecha_fin
            evento.save()
            
            print(f'✅ Evento actualizado correctamente: ID {evento.pk}')
            
            encuesta.votacion_cerrada = True
            encuesta.save()
            
            #    Enviar notificaciones del resultado
            enviar_notificacion_resultado_votacion(evento, opcion_ganadora)
            
            return True
        
        # Si no hay votos, cerrar sin ganador
        encuesta.votacion_cerrada = True
        encuesta.save()
        
        #    Notificar que no hubo votos suficientes
        enviar_notificacion_resultado_votacion(encuesta.id_evento, None)
        
        return False


# VISTA DE API PARA EL CALENDARIO
 

class EventoAPIListView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        user = request.user
        data = []

        try:
            grupos_ids = user.usuariogrupo_set.all().values_list('id_grupo', flat=True)
            #   Optimizar queries con select_related
            eventos = Evento.objects.filter(
                Q(id_grupo__in=grupos_ids) | Q(id_creador=user)
            ).select_related('id_grupo').distinct().order_by('fecha_inicio')
            
            for evento in eventos:
                try:
                    #   Construir URL más eficientemente
                    detail_url = f"/evento/{evento.pk}/"
                except Exception:
                    detail_url = '#'

                if not evento.fecha_inicio:
                    # Si es un evento propuesto sin fecha (votación activa), mostrarlo diferente
                    if evento.tipo == Evento.TIPO_PROPUESTO:
                        # Buscar si tiene encuesta activa
                        try:
                            encuesta = Encuesta.objects.get(id_evento=evento, tipo=Encuesta.TIPO_EVENTO)
                            if not encuesta.votacion_cerrada:
                                # Mostrar como evento en votación
                                data.append({
                                    'id': f'votacion-{evento.pk}',
                                    'title': f'🗳️ {evento.titulo} (Votación activa)',
                                    'start': timezone.now().isoformat(),
                                    'allDay': True,
                                    'color': '#ffc107',
                                    'url': f'/encuesta/{encuesta.id_encuesta}/',
                                    'extendedProps': {
                                        'type': 'VOTACION_ACTIVA',
                                        'evento_id': evento.pk
                                    }
                                })
                        except Encuesta.DoesNotExist:
                            pass
                    continue

                # Determinar el color según el tipo y estado del evento
                color = '#3788d8'  # Color por defecto
                title_prefix = ''
                
                if evento.tipo == Evento.TIPO_PROPUESTO:
                    # Verificar si la votación fue procesada recientemente
                    try:
                        encuesta = Encuesta.objects.get(id_evento=evento, tipo=Encuesta.TIPO_EVENTO)
                        if encuesta.votacion_cerrada:
                            color = '#28a745'  # Verde para eventos confirmados por votación
                            title_prefix = '🏆 '
                    except Encuesta.DoesNotExist:
                        pass
                elif evento.id_grupo and evento.id_grupo.color:
                    color = evento.id_grupo.color

                data.append({
                    'id': evento.pk,
                    'title': f'{title_prefix}{evento.titulo}',
                    'start': evento.fecha_inicio.isoformat(), 
                    'end': evento.fecha_fin.isoformat() if evento.fecha_fin else evento.fecha_inicio.isoformat(),
                    'color': color,
                    'url': detail_url,
                    'extendedProps': {
                        'type': 'EVENTO_DEFINIDO',
                        'evento_tipo': evento.tipo,
                        'grupo': evento.id_grupo.nombre if evento.id_grupo else 'Sin grupo'
                    }
                })

        except ObjectDoesNotExist:
            pass 
        
        #    Lógica ADICIONAL para Días Bloqueados en el calendario
        miembros_de_grupos_ids = UsuarioGrupo.objects.filter(
            id_grupo__in=grupos_ids
        ).values_list('id_usuario', flat=True).distinct()

        bloqueos = DiaBloqueado.objects.filter(
            usuario__in=miembros_de_grupos_ids
        ).select_related('usuario')

        for bloqueo in bloqueos:
            fecha_bloqueo = bloqueo.fecha.isoformat()
            
            data.append({
                'id': f'bloqueo-{bloqueo.pk}',
                'title': f"Bloqueado por: {bloqueo.usuario.nombre}", 
                'start': fecha_bloqueo, 
                'end': fecha_bloqueo, 
                'allDay': True,
                'color': '#dc3545',
                'display': 'background',
                'extendedProps': {
                    'type': 'BLOQUEO',
                    'miembro': bloqueo.usuario.nombre, 
                    'grupo': "Días Libres" 
                }
            })

        return JsonResponse(data, safe=False)


# VISTA DE DEBUG PARA VERIFICAR ESTADO DE VOTACIONES

class DebugVotacionesView(LoginRequiredMixin, View):
    
    def get(self, request):
        ahora = timezone.now()
        context = {
            'eventos_propuestos': [],
            'eventos_definidos_votacion': [],
            'votaciones_vencidas': [],
            'ahora': ahora
        }
        
        # Eventos propuestos activos
        eventos_propuestos = Evento.objects.filter(tipo=Evento.TIPO_PROPUESTO)
        for evento in eventos_propuestos:
            try:
                encuesta = Encuesta.objects.get(id_evento=evento, tipo=Encuesta.TIPO_EVENTO)
                context['eventos_propuestos'].append({
                    'evento': evento,
                    'encuesta': encuesta,
                    'vencida': encuesta.fecha_limite_votacion < ahora if encuesta.fecha_limite_votacion else False
                })
            except Encuesta.DoesNotExist:
                context['eventos_propuestos'].append({
                    'evento': evento,
                    'encuesta': None,
                    'error': 'Sin encuesta asociada'
                })
        
        # Eventos definidos que vinieron de votación
        eventos_definidos = Evento.objects.filter(tipo=Evento.TIPO_DEFINIDO)
        for evento in eventos_definidos:
            try:
                encuesta = Encuesta.objects.get(id_evento=evento, tipo=Encuesta.TIPO_EVENTO)
                if encuesta.votacion_cerrada:
                    context['eventos_definidos_votacion'].append({
                        'evento': evento,
                        'encuesta': encuesta
                    })
            except Encuesta.DoesNotExist:
                pass
        
        # Votaciones vencidas no procesadas
        votaciones_vencidas = Encuesta.objects.filter(
            tipo=Encuesta.TIPO_EVENTO,
            fecha_limite_votacion__lt=ahora,
            votacion_cerrada=False
        ).select_related('id_evento')
        
        context['votaciones_vencidas'] = votaciones_vencidas
        
        return render(request, 'evento/debug_votaciones.html', context)
    
    def post(self, request):
        """Procesar manualmente las votaciones vencidas."""
        ahora = timezone.now()
        votaciones_vencidas = Encuesta.objects.filter(
            tipo=Encuesta.TIPO_EVENTO,
            fecha_limite_votacion__lt=ahora,
            votacion_cerrada=False
        )
        
        procesadas = 0
        for encuesta in votaciones_vencidas:
            try:
                resultado = procesar_votacion_vencida(encuesta)
                if resultado:
                    procesadas += 1
            except Exception as e:
                messages.error(request, f'Error procesando {encuesta.id_evento.titulo}: {e}')
        
        if procesadas > 0:
            messages.success(request, f'✅ Se procesaron {procesadas} votaciones vencidas.')
        else:
            messages.info(request, 'No había votaciones vencidas para procesar.')
            
        return redirect('evento:debug_votaciones')


# VISTA DE CREACIÓN DE EVENTO

class EventoCreateView(LoginRequiredMixin, CreateView):
    model = Evento
    form_class = EventoForm
    template_name = 'evento/evento_form.html' 
    success_url = reverse_lazy('evento:evento_listado') 

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user 
        return kwargs

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data['opciones_formset'] = OpcionEventoFormSet(self.request.POST, prefix='opciones_fecha')
        else:
            data['opciones_formset'] = OpcionEventoFormSet(queryset=OpcionEncuesta.objects.none(), prefix='opciones_fecha')
        return data

    def form_valid(self, form):
        form.instance.id_creador = self.request.user
        evento_tipo = form.cleaned_data.get('tipo')
        is_propuesto = (evento_tipo == Evento.TIPO_PROPUESTO)
        
        # Lógica de advertencia de bloqueo
        if not is_propuesto:
            fecha_evento = form.cleaned_data.get('fecha_inicio').date()
            grupo_destino = form.cleaned_data.get('id_grupo') 

            if grupo_destino:
                miembros_ids = UsuarioGrupo.objects.filter(
                    id_grupo=grupo_destino
                ).values_list('id_usuario', flat=True)
                
                bloqueos_existentes = DiaBloqueado.objects.filter(
                    usuario__in=miembros_ids,
                    fecha=fecha_evento
                ).select_related('usuario')
                
                if bloqueos_existentes.exists():
                    bloqueadores = ", ".join(
                        [b.usuario.nombre for b in bloqueos_existentes]
                    )
                    
                    messages.warning(
                        self.request, 
                        f"¡ATENCIÓN! El día {fecha_evento.strftime('%d/%m/%Y')} ha sido marcado como no disponible por: {bloqueadores}. El evento se creará, pero ten en cuenta la disponibilidad."
                    )
        
        # Lógica de creación del evento y encuesta
        opciones_formset = None
        if is_propuesto:
            opciones_formset = OpcionEventoFormSet(self.request.POST, prefix='opciones_fecha')
            if not opciones_formset.is_valid():
                return self.form_invalid(form)

        with transaction.atomic():
            self.object = form.save()
            
            if is_propuesto:
                opciones_fecha_a_guardar = opciones_formset.save(commit=False)
                opciones_validas_count = sum(
                    1 for op in opciones_fecha_a_guardar 
                    if op.fecha_inicio 
                )
                
                if opciones_validas_count < 1: 
                    form.add_error(None, 'Debe agregar al menos una opción válida de fecha/hora para la votación.')
                    self.object.delete()
                    return self.form_invalid(form)
                    
                nueva_encuesta = Encuesta.objects.create(
                    id_evento=self.object,
                    grupo=self.object.id_grupo, 
                    creador=self.request.user,
                    tipo=Encuesta.TIPO_EVENTO,
                    pregunta=f"Votación de fechas para: {self.object.titulo}",
                    fecha_limite_votacion=form.cleaned_data.get('fecha_limite_votacion')
                )

                for opcion_fecha in opciones_fecha_a_guardar:
                    if opcion_fecha.fecha_inicio:
                        opcion_fecha.encuesta = nueva_encuesta 
                        opcion_fecha.save()
                
                #    Enviar notificaciones de votación a los miembros del grupo
                enviar_notificacion_votacion_evento(self.object, nueva_encuesta)
            
            messages.success(self.request, f'Evento "{self.object.titulo}" creado con éxito.')
            return redirect(self.get_success_url())

    def form_invalid(self, form):
        context = self.get_context_data(form=form)
        return self.render_to_response(context)


# VISTA DE EDICIÓN DE EVENTO

class EventoUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Evento
    form_class = EventoForm
    template_name = 'evento/evento_form.html'
    # Usamos reverse_lazy para para obtener URLs
    success_url = reverse_lazy('evento:evento_listado') 
    
    def test_func(self):
        evento = self.get_object()
        return self.request.user == evento.id_creador

    def handle_no_permission(self):
        messages.error(self.request, "Solo el creador del evento puede realizar modificaciones.")
        return redirect('evento:detalle', pk=self.kwargs['pk']) 
        
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user 
        return kwargs


# OTRAS VISTAS DE EVENTO


class EventoDetailView(LoginRequiredMixin, DetailView):
    model = Evento
    template_name = 'evento/evento_detalle.html'
    context_object_name = 'evento'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        evento = self.object
        context['encuesta_fechas'] = None
        
        #    LÓGICA DE BLOQUEO PERSISTENTE
        bloqueadores_nombres = [] # Lista que contiene SOLO los nombres
        fecha_evento = evento.fecha_inicio.date() if evento.fecha_inicio else None
        grupo_destino = evento.id_grupo
        user_actual = self.request.user

        if fecha_evento and grupo_destino:
            miembros_ids = UsuarioGrupo.objects.filter(
                id_grupo=grupo_destino
            ).values_list('id_usuario', flat=True)
            
            bloqueos_existentes = DiaBloqueado.objects.filter(
                usuario__in=miembros_ids,
                fecha=fecha_evento
            ).select_related('usuario')

            if bloqueos_existentes.exists():
                bloqueadores_nombres = [
                    bloqueo.usuario.nombre 
                    for bloqueo in bloqueos_existentes
                ]
        
        #    Pasamos las variables al contexto con nombres consistentes
        context['bloqueadores_evento'] = bloqueadores_nombres # Usamos este nombre para compatibilidad con la plantilla
        context['usuario_es_bloqueador'] = user_actual.nombre in bloqueadores_nombres
        #    LÓGICA DE BLOQUEO PERSISTENTE

        try:
            encuesta = Encuesta.objects.get(
                id_evento=evento, 
                tipo=Encuesta.TIPO_EVENTO
            )
            
            context['encuesta_fechas'] = encuesta
            
            ahora = timezone.now()
            
            if (encuesta.fecha_limite_votacion and 
                encuesta.fecha_limite_votacion < ahora and 
                not encuesta.votacion_cerrada):
                
                procesar_votacion_vencida(encuesta)
                self.object.refresh_from_db() 
                context['evento'] = self.object 
            
        except Encuesta.DoesNotExist:
            pass 
            
        return context
    

# Definimos la clase de un evento listado
class EventoListView(LoginRequiredMixin, ListView):
    model = Evento
    template_name = 'evento/evento_listado.html' 
    context_object_name = 'eventos'
    
    def get_queryset(self):
        user = self.request.user
        grupos_ids = user.usuariogrupo_set.all().values_list('id_grupo', flat=True)
        
        return Evento.objects.filter(
            Q(id_grupo__in=grupos_ids) | Q(id_creador=user)
        ).distinct().order_by('-fecha_inicio') 

class EventoDeleteView(LoginRequiredMixin, DeleteView):
    model = Evento
    template_name = 'evento/evento_eliminar.html' 
    success_url = reverse_lazy('evento:evento_listado')
