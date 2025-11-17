from django.shortcuts import redirect, get_object_or_404, render
from django.views.generic import ListView, DetailView, CreateView, DeleteView, View, TemplateView
from django.urls import reverse_lazy, reverse
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db.models import Count, Q
from django.http import HttpResponseRedirect
from django.db import transaction
from django.utils import timezone 

from .models import Encuesta, OpcionEncuesta, Voto
from .forms import EncuestaForm, OpcionTextoFormSet 
from apps.grupo.models import Grupo 
from apps.notificacion.models import Notificacion

# LÓGICA AUXILIAR DE CIERRE DE VOTACIÓN PARA ENCUESTAS GENERALES


def procesar_cierre_encuesta_general(encuesta):
    if encuesta.votacion_cerrada:
        return True
        
    with transaction.atomic():
        # Marcar la encuesta como procesada
        encuesta.votacion_cerrada = True
        encuesta.save()
        
        # Crear Notificación de Fin de Votación
        usuario_a_notificar = encuesta.creador
        url_resultados = reverse('encuesta:encuesta_resultados', kwargs={'pk': encuesta.pk})
        
        Notificacion.objects.create(
            id_usuario=usuario_a_notificar,
            tipo='VOTACION_FINALIZADA',
            mensaje=f"El tiempo de votación para '{encuesta.pregunta}' ha finalizado. ¡Consulta los resultados!",
            encuesta=encuesta,
            url_accion=url_resultados
        )
        
        return True

# VISTAS BASADAS EN CLASE (CBV)

# Listado de Encuestas
class EncuestaListView(LoginRequiredMixin, ListView):
    model = Encuesta
    template_name = 'encuesta/encuesta_listado.html'
    context_object_name = 'encuestas'
    ordering = ['-id_encuesta'] 

    def get_queryset(self):
        user = self.request.user
        
        # OBTENER GRUPOS DEL USUARIO (Usando el related_name correcto: grupos_pertenece)
        grupo_ids = user.grupos_pertenece.all().values_list('pk', flat=True)
                
        #  Encuestas creadas por el usuario actual
        filtro_creador = Q(creador=user) 
        
        # Encuestas asociadas a cualquiera de los grupos del usuario
        # Encuesta.grupo_id (FK) debe estar en la lista de IDs de grupos
        filtro_grupo = Q(grupo_id__in=grupo_ids)
        
        # Combinar los filtros y ordenar
        queryset = Encuesta.objects.filter(
            filtro_creador | filtro_grupo
        ).order_by('-fecha_creacion') # Mejor ordenar por fecha_creacion
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['now'] = timezone.now()
        return context

# Creación de Encuesta
class EncuestaCreateView(LoginRequiredMixin, CreateView):
    model = Encuesta
    form_class = EncuestaForm
    template_name = 'encuesta/encuesta_form.html'
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        if 'grupo_pk' in self.kwargs:
            kwargs['initial'] = {'grupo': self.kwargs['grupo_pk']} 
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        Formset = OpcionTextoFormSet
        
        if self.request.POST:
            context['opcion_formset'] = Formset(self.request.POST, prefix='opciones')
        else:
            context['opcion_formset'] = Formset(prefix='opciones', queryset=OpcionEncuesta.objects.none())
        
        return context

    @transaction.atomic
    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.creador = self.request.user
        self.object.tipo = Encuesta.TIPO_GENERAL
        
        opcion_formset = OpcionTextoFormSet(self.request.POST, prefix='opciones')

        if opcion_formset.is_valid():
            self.object.save() 
            
            opciones_guardadas = 0
            for opcion_form in opcion_formset:
                if opcion_form.cleaned_data.get('texto_opcion') and not opcion_form.cleaned_data.get('DELETE'):
                    opcion = opcion_form.save(commit=False)
                    opcion.encuesta = self.object
                    opcion.save()
                    opciones_guardadas += 1

            if opciones_guardadas == 0:
                messages.error(self.request, 'Debes agregar al menos una opción de texto a la encuesta.')
                self.object.delete() 
                return self.form_invalid(form) 
            
            # NOTIFICAR A LOS MIEMBROS DEL GRUPO (SI HAY GRUPO ASOCIADO)
            if self.object.grupo:
                grupo = self.object.grupo
                # Obtener todos los miembros del grupo, excluyendo al creador de la encuesta
                miembros_a_notificar = grupo.miembros.all().exclude(pk=self.request.user.pk) 
                
                # Definir URL de redirección
                url_detalle = reverse('encuesta:encuesta_detalle', kwargs={'pk': self.object.id_encuesta})
                
                for miembro in miembros_a_notificar:
                    Notificacion.objects.create(
                        id_usuario=miembro,
                        tipo='NUEVA_ENCUESTA',
                        mensaje=f"Se ha creado una nueva encuesta '{self.object.pregunta}' en el grupo {grupo.titulo}. ¡Participa!",
                        encuesta=self.object,
                        url_accion=url_detalle
                    )

            messages.success(self.request, f'Encuesta "{self.object.pregunta}" creada con éxito.')
            return HttpResponseRedirect(self.get_success_url())
        else:
            messages.error(self.request, 'Error en el formulario de opciones. Revisa los datos.')
            context = self.get_context_data()
            context['form'] = form
            context['opcion_formset'] = opcion_formset 
            return self.render_to_response(context)
            
    def get_success_url(self):
        # Asumiendo que 'pk' en la URL es el id_encuesta
        return reverse_lazy('encuesta:encuesta_detalle', kwargs={'pk': self.object.id_encuesta}) 

# Detalle de Encuesta para Votación (GET)
class EncuestaDetailView(LoginRequiredMixin, DetailView):
    model = Encuesta
    template_name = 'encuesta/encuesta_detalle.html'
    context_object_name = 'encuesta'
    pk_url_kwarg = 'pk' 
    slug_url_kwarg = 'pk'
    slug_field = 'id_encuesta'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        encuesta = self.object
        user = self.request.user
        ahora = timezone.now() 

        # PROCESAR CIERRE DE VOTACIÓN
        if (encuesta.tipo == Encuesta.TIPO_GENERAL and 
            encuesta.fecha_limite_votacion and 
            encuesta.fecha_limite_votacion < ahora and 
            not encuesta.votacion_cerrada):
            
            # La función procesar_cierre_encuesta_general ahora incluye la notificación
            procesar_cierre_encuesta_general(encuesta)
            self.object.refresh_from_db() 
            context['encuesta'] = self.object # Actualizar el contexto

        voto_actual = Voto.objects.filter(opcion__encuesta=encuesta, usuario=user).first()
        context['ha_votado'] = bool(voto_actual) 
        
        # Obtener opciones, conteo y campos de fecha en una sola consulta
        opciones_data_queryset = OpcionEncuesta.objects.filter(encuesta=encuesta).annotate(
            conteo_votos=Count('votos')
        ).values(
            'id_opcion', 
            'texto_opcion',
            'fecha_inicio', 
            'fecha_fin', 
            'conteo_votos'
        ).order_by('id_opcion')
        
        opciones_lista_final = []
        voto_opcion_pk = voto_actual.opcion.id_opcion if voto_actual else None

        for opcion_dict in opciones_data_queryset:
            opcion_dict['pk'] = opcion_dict.pop('id_opcion')
            opcion_dict['usuario_voto'] = (voto_opcion_pk == opcion_dict['pk'])
            opcion_dict['es_evento'] = encuesta.tipo == 'EVENTO' 
            
            opciones_lista_final.append(opcion_dict)

        context['opciones'] = opciones_lista_final
        return context

# Acción de Voto (POST)
class VotarEncuestaView(LoginRequiredMixin, View):
    
    # Esta vista SÓLO maneja el POST para registrar el voto
    # El GET se maneja en EncuestaDetailView
    def post(self, request, pk):
        # Usamos id_encuesta como lookup field
        encuesta = get_object_or_404(Encuesta, id_encuesta=pk)
        
        if encuesta.votacion_cerrada:
            messages.error(request, 'Esta votación ha finalizado y no se pueden registrar nuevos votos ni actualizar los existentes.')
            return redirect('encuesta:encuesta_detalle', pk=pk)

        opcion_id = request.POST.get('opcion_id')
        
        if not opcion_id:
            messages.error(request, 'Debes seleccionar una opción para votar.')
            return redirect('encuesta:encuesta_detalle', pk=pk)

        # Usamos id_opcion como lookup field
        opcion_seleccionada = get_object_or_404(OpcionEncuesta, id_opcion=opcion_id, encuesta=encuesta)
        
        voto_existente = Voto.objects.filter(opcion__encuesta=encuesta, usuario=request.user).first()

        if voto_existente:
            if voto_existente.opcion.id_opcion == opcion_seleccionada.id_opcion:
                messages.info(request, 'Tu voto ya estaba registrado en esta opción.')
            else:
                voto_existente.opcion = opcion_seleccionada
                voto_existente.save()
                messages.success(request, 'Tu voto ha sido actualizado.')
        else:
            Voto.objects.create(usuario=request.user, opcion=opcion_seleccionada)
            messages.success(request, 'Tu voto ha sido registrado con éxito.')

        return redirect('encuesta:encuesta_detalle', pk=pk)

# Resultados de Encuesta
class EncuestaResultadosView(LoginRequiredMixin, TemplateView):
    template_name = 'encuesta/encuesta_resultados.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pk = self.kwargs['pk']
        # Usamos id_encuesta como lookup field
        encuesta = get_object_or_404(Encuesta, id_encuesta=pk)
        context['encuesta'] = encuesta

        total_votos = Voto.objects.filter(opcion__encuesta=encuesta).count()
        context['total_votos'] = total_votos

        voto_usuario = Voto.objects.filter(opcion__encuesta=encuesta, usuario=self.request.user).first()
        context['ha_votado'] = bool(voto_usuario)

        # Obtener opciones, conteo y campos de fecha en una sola consulta
        opciones_data_queryset = OpcionEncuesta.objects.filter(encuesta=encuesta).annotate(
            conteo_votos=Count('votos')
        ).values(
            'id_opcion', 
            'texto_opcion',
            'fecha_inicio', 
            'fecha_fin', 
            'conteo_votos'
        ).order_by('-conteo_votos', 'id_opcion') # Ordenar por conteo descendente

        opciones_lista_final = []
        voto_opcion_pk = voto_usuario.opcion.id_opcion if voto_usuario else None
        
        for opcion_dict in opciones_data_queryset:
            conteo = opcion_dict['conteo_votos']
            porcentaje = round((conteo / total_votos) * 100, 1) if total_votos > 0 else 0.0

            opcion_dict['pk'] = opcion_dict.pop('id_opcion')
            opcion_dict['porcentaje'] = porcentaje
            opcion_dict['usuario_voto'] = (voto_opcion_pk == opcion_dict['pk'])
            opcion_dict['es_evento'] = encuesta.tipo == 'EVENTO'
            
            opciones_lista_final.append(opcion_dict)

        context['opciones'] = opciones_lista_final
        context['now'] = timezone.now()
        return context

# Eliminación de Encuesta
class EncuestaDeleteView(LoginRequiredMixin, DeleteView):
    model = Encuesta
    template_name = 'encuesta/encuesta_eliminar.html'
    success_url = reverse_lazy('encuesta:encuesta_listado') 
    pk_url_kwarg = 'pk'
    slug_url_kwarg = 'pk'
    slug_field = 'id_encuesta'
    context_object_name = 'encuesta'

    def get_queryset(self):
        # Solo el creador puede eliminar
        return self.model.objects.filter(creador=self.request.user)

    def delete(self, request, *args, **kwargs):
        messages.success(request, f'Encuesta "{self.get_object().pregunta}" eliminada con éxito.')
        return super().delete(request, *args, **kwargs)

from django.views.generic import TemplateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.urls import reverse
import json
from datetime import datetime
from apps.evento.models import Evento 

# VISTA PRINCIPAL DEL CALENDARIO

class VerCalendarioView(LoginRequiredMixin, TemplateView):
    template_name = 'calendario/calendario.html' 
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Usa la URL definida en calendario/urls.py para el feed de eventos.
        context['event_feed_url'] = reverse('calendario:eventos_feed') 
        return context


# VISTA DEL FEED DE EVENTOS (Versión de Producción)

class EventoFeedView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        user = request.user
        
        # LÓGICA DEL FILTRO DE GRUPO
        # Obtener los IDs de los grupos a los que pertenece el usuario.
        try:
            # Usamos 'grupos_pertenece' (related_name) y 'id' (PK del Grupo)
            grupos_ids = user.grupos_pertenece.values_list('id', flat=True) 
        except AttributeError:
            print("ERROR: Fallo al acceder a la relación de grupos. Asegúrate de que el usuario tiene la relación 'grupos_pertenece' o que la base de datos es correcta.")
            grupos_ids = []

        # Filtrar Eventos: Solo eventos de esos grupos, que sean 'Definidos' y con fecha de inicio.
        eventos = Evento.objects.filter(
            id_grupo__in=grupos_ids,
            tipo=Evento.TIPO_DEFINIDO, 
            fecha_inicio__isnull=False
        ).select_related('id_grupo').order_by('fecha_inicio')
        
        # --- Serialización de Eventos ---
        cal_events = []
        for evento in eventos:
            try:
                grupo = evento.id_grupo
                
                # Definir Color: Acceso seguro al color del grupo
                color_evento = '#3F51B5' 
                if grupo and hasattr(grupo, 'color') and grupo.color:
                    color_evento = grupo.color

                # Formato de Fechas (ISO 8601)
                start_iso = evento.fecha_inicio.isoformat() if evento.fecha_inicio else None
                end_iso = None
                
                if evento.fecha_fin:
                    end_iso = evento.fecha_fin.isoformat()
                elif evento.fecha_inicio:
                    end_iso = start_iso 

                if not start_iso:
                    continue

                # Serialización
                cal_events.append({
                    'id': evento.pk,
                    'title': evento.titulo, 
                    'start': start_iso, 
                    'end': end_iso, 
                    'color': color_evento,
                    'groupId': grupo.pk if grupo else None,
                    #   Cambiado de 'evento_editar' a 'detalle'
                    'url': reverse('evento:detalle', args=[evento.pk]) 
                })
            except Exception as e:
                print(f"ERROR SERIALIZANDO EVENTO ID {evento.pk} (Título: {getattr(evento, 'titulo', 'N/A')}). Causa: {e}")
                continue 

        return JsonResponse(cal_events, safe=False)