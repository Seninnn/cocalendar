# type: ignore
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy, reverse
from django.views.generic import (
    ListView, 
    DetailView, 
    CreateView, 
    UpdateView, 
    DeleteView,
    View 
)
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib import messages
from django.http import HttpResponseRedirect, Http404
from django.utils import timezone 
from django.db.models import Q, Count
from django.db import transaction, models # Importado para transacciones atómicas

#    Importaciones de Modelos (Ajusta la ruta si es necesario)
from .models import Grupo, GrupoInvitation, UsuarioGrupo # AÑADIDO UsuarioGrupo
from .forms import GrupoForm, GrupoMemberForm 
from apps.encuesta.models import Encuesta 
from apps.notificacion.models import Notificacion
from apps.evento.models import Evento 
from django.contrib.auth import get_user_model

User = get_user_model() 

# Mixins de Permisos (Sin cambios)

class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def get_object(self):
        if hasattr(super(), 'get_object'):
            return super().get_object()
        return get_object_or_404(Grupo, pk=self.kwargs['pk'])
        
    def test_func(self):
        try:
            grupo = self.get_object()
        except Http404:
            return False
        return self.request.user == grupo.id_admin

class MemberRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def get_object(self):
        if hasattr(super(), 'get_object'):
            return super().get_object()
        return get_object_or_404(Grupo, pk=self.kwargs['pk'])

    def test_func(self):
        try:
            grupo = self.get_object()
        except Http404:
            return False 
            
        if self.request.user == grupo.id_admin:
            return True
            
        #   Usar tabla intermedia UsuarioGrupo
        return UsuarioGrupo.objects.filter(
            id_usuario=self.request.user,
            id_grupo=grupo
        ).exists()

# Vistas de Lectura (Listado y Detalle) (Sin cambios)

class GrupoListView(LoginRequiredMixin, ListView):
    model = Grupo
    template_name = 'grupo/grupo_lista.html'
    context_object_name = 'grupos'

    def get_queryset(self):
        return Grupo.objects.filter(miembros=self.request.user).order_by('titulo')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo_pagina'] = "Mis Grupos"
        return context

class GrupoDetailView(MemberRequiredMixin, DetailView):
    model = Grupo
    template_name = 'grupo/grupo_detalle.html'
    context_object_name = 'grupo'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        grupo = self.object
        
        # Procesar y Finalizar Encuestas Expiradas
        
        # Buscar encuestas de EVENTO expiradas y NO cerradas
        encuestas_a_finalizar = grupo.encuesta_set.filter(
            tipo=Encuesta.TIPO_EVENTO,
            fecha_limite_votacion__lt=timezone.now(),
            votacion_cerrada=False
        ).select_related('id_evento') # Optimización
        
        for encuesta in encuestas_a_finalizar:
            with transaction.atomic():
                # Encontrar la opción con más votos.
                # Nota: Uso 'votos' que es el related_name en Voto.
                opcion_ganadora = encuesta.opciones.annotate(
                    num_votos=Count('votos')
                ).order_by('-num_votos', 'fecha_inicio').first() 
                
                # Asumo que las opciones de evento usan 'fecha_inicio' y 'fecha_fin'
                fecha_inicio_ganadora = opcion_ganadora.fecha_inicio if opcion_ganadora else None
                fecha_fin_ganadora = opcion_ganadora.fecha_fin if opcion_ganadora else None
                
                if fecha_inicio_ganadora:
                    
                    # Si la encuesta ya tiene un evento asociado (id_evento), lo actualizamos.
                    if encuesta.id_evento:
                        evento = encuesta.id_evento
                        
                    # Si NO tiene evento asociado, CREAMOS el registro de Evento
                    else:
                        evento = Evento.objects.create(
                            titulo=f"[Evento Acordado] {encuesta.pregunta}",
                            id_grupo=grupo,
                            # Inicialmente se creó como PENDIENTE, ahora es DEFINIDO
                            tipo=Evento.TIPO_DEFINIDO, 
                            creador=encuesta.creador # O quien quieras asignar como creador del evento final
                        )
                        # Vinculamos la encuesta al nuevo evento
                        encuesta.id_evento = evento

                    # Actualizamos las fechas y el estado del Evento
                    evento.fecha_inicio = fecha_inicio_ganadora
                    evento.fecha_fin = fecha_fin_ganadora # Puede ser null
                    evento.tipo = Evento.TIPO_DEFINIDO # Aseguramos que sea definido
                    evento.save()
                    
                # Cerrar la votación y guardar la encuesta (independiente de si hay votos o no)
                encuesta.votacion_cerrada = True
                encuesta.save()
                
        #  Contexto para el Template 
        context['miembros'] = grupo.miembros.all() 
        context['es_creador'] = self.request.user == grupo.id_admin
        #   Usar tabla intermedia UsuarioGrupo para verificar membresía
        context['es_miembro'] = (context['es_creador'] or 
                                UsuarioGrupo.objects.filter(
                                    id_usuario=self.request.user, 
                                    id_grupo=grupo
                                ).exists())
        
        # Encuestas Activas (solo las que no han expirado)
        condicion_activa = Q(fecha_limite_votacion__gt=timezone.now()) | Q(fecha_limite_votacion__isnull=True)
        context['encuestas_activas'] = grupo.encuesta_set.filter(
            condicion_activa,
            votacion_cerrada=False # Excluir las que ya se procesaron (por seguridad)
        ).order_by('-fecha_creacion')
        
        # Eventos/Encuestas Finalizados (los que tienen un Evento DEFINIDO asociado)
        context['eventos_finalizados'] = grupo.encuesta_set.filter(
            votacion_cerrada=True,
            id_evento__isnull=False
        ).select_related('id_evento').order_by('-id_evento__fecha_inicio')
        
        return context

# Vistas CRUD (Creación, Edición y Eliminación) (Sin cambios)

class GrupoCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Grupo
    form_class = GrupoForm
    template_name = 'grupo/grupo_form.html'
    success_message = "El grupo '%(titulo)s' ha sido creado exitosamente."

    def form_valid(self, form):
        form.instance.id_admin = self.request.user
        response = super().form_valid(form)
        
        # Añadir al administrador a la tabla intermedia UsuarioGrupo
        UsuarioGrupo.objects.create(
            id_usuario=self.request.user, 
            id_grupo=self.object, 
            rol='Administrador' # Rol inicial del creador
        )
        return response

    def get_success_url(self):
        return reverse('grupo:detalle', kwargs={'pk': self.object.pk})

class GrupoUpdateView(AdminRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Grupo
    form_class = GrupoForm
    template_name = 'grupo/grupo_form.html'
    context_object_name = 'grupo'
    success_message = "El grupo '%(titulo)s' ha sido actualizado correctamente."

    def get_success_url(self):
        return reverse('grupo:detalle', kwargs={'pk': self.object.pk})

class GrupoDeleteView(AdminRequiredMixin, DeleteView):
    model = Grupo
    template_name = 'grupo/grupo_eliminar.html'
    context_object_name = 'grupo'
    success_url = reverse_lazy('grupo:lista') 

    def form_valid(self, form):
        messages.success(self.request, f"El grupo '{self.get_object().titulo}' ha sido eliminado definitivamente.")
        return super().form_valid(form)

# Vistas de Miembros y Gestión (AJUSTADO: REMOVER Y CREAR USUARIOGRUPO)

class GrupoLeaveView(LoginRequiredMixin, View):
    def post(self, request, pk):
        grupo = get_object_or_404(Grupo, pk=pk)
        
        if grupo.id_admin == request.user:
            messages.error(request, "El administrador no puede abandonar el grupo. Debe eliminarlo o transferir la administración primero.")
            return HttpResponseRedirect(reverse('grupo:detalle', kwargs={'pk': pk}))
        
        #    AJUSTE: Eliminar la instancia de UsuarioGrupo
        try:
            UsuarioGrupo.objects.get(id_usuario=request.user, id_grupo=grupo).delete()
            messages.success(request, f"Has abandonado el grupo '{grupo.titulo}'.")
            return HttpResponseRedirect(reverse('grupo:lista'))
        except UsuarioGrupo.DoesNotExist:
            messages.warning(request, "No eres miembro de este grupo.")
            return HttpResponseRedirect(reverse('grupo:lista'))
            
    def get(self, request, pk):
        messages.info(request, "Por favor, usa el botón de 'Abandonar Grupo' en la página de detalle.")
        return HttpResponseRedirect(reverse('grupo:detalle', kwargs={'pk': pk}))


class GrupoManageMembersView(AdminRequiredMixin, View):
    template_name = 'grupo/grupo_gestionar_miembros.html'

    def get_object(self):
        return get_object_or_404(Grupo, pk=self.kwargs['pk'])

    def get(self, request, pk):
        grupo = self.get_object()
        add_form = GrupoMemberForm(grupo_instance=grupo) 
        miembros = grupo.miembros.all()
        
        invitaciones_pendientes = GrupoInvitation.objects.filter(grupo=grupo, estado='PENDIENTE')
        
        context = {
            'grupo': grupo,
            'add_form': add_form, 
            'miembros': miembros,
            'invitaciones_pendientes': invitaciones_pendientes,
        }
        return render(request, self.template_name, context)
            
    def post(self, request, pk):
        grupo = self.get_object()
        action = request.POST.get('action') 

        if action == 'send_invitation':
            with transaction.atomic():
                add_form = GrupoMemberForm(request.POST, grupo_instance=grupo)
                
                if add_form.is_valid():
                    user_to_invite = add_form.cleaned_data['invitee_identifier'] 
                    
                    try:
                        # Crear el objeto de Invitación
                        invitation = GrupoInvitation.objects.create(
                            grupo=grupo,
                            invitado=user_to_invite,
                            invitador=request.user
                        )

                        # Crear la Notificación asociada 
                        mensaje_notif = (
                            f"Has sido invitado a unirte al grupo '{grupo.titulo}' por {request.user.nombre}. "
                            f"Por favor, responde a la invitación."
                        )
                        
                        notificacion = Notificacion.objects.create(
                            id_usuario=user_to_invite,
                            tipo='INVITACION_GRUPO',
                            mensaje=mensaje_notif,
                            url_accion=reverse('notificacion:lista')
                        )
                        
                        # Vincular la Notificacion a la Invitacion
                        invitation.notificacion = notificacion
                        invitation.save()
                        print(f"DEBUG: Invitación {invitation.pk} creada y vinculada a Notif {notificacion.pk}. Continuando con el guardado...")

                        messages.success(request, f"Invitación enviada a {user_to_invite.nombre} con éxito.")
                        return HttpResponseRedirect(reverse('grupo:gestionar_miembros', kwargs={'pk': grupo.pk}))
                    except Exception as e:
                        messages.error(request, f"Error interno al procesar la invitación. Detalle: {e}")
                        
                else:
                    miembros = grupo.miembros.all()
                    invitaciones_pendientes = GrupoInvitation.objects.filter(grupo=grupo, estado='PENDIENTE')
                    context = {
                        'grupo': grupo,
                        'add_form': add_form, 
                        'miembros': miembros,
                        'invitaciones_pendientes': invitaciones_pendientes,
                    }
                    messages.error(request, "Error al enviar la invitación. Revisa los errores del formulario.")
                    return render(request, self.template_name, context)

        elif action == 'remove':
            member_id = request.POST.get('member_id')
            member_to_remove = get_object_or_404(User, pk=member_id)
            
            if member_to_remove == grupo.id_admin:
                messages.error(request, "El administrador no puede eliminarse a sí mismo.")
            
            elif member_to_remove in grupo.miembros.all():
                #    AJUSTE: Eliminar la instancia de UsuarioGrupo
                try:
                    UsuarioGrupo.objects.get(id_usuario=member_to_remove, id_grupo=grupo).delete()
                    messages.warning(request, f"Miembro '{member_to_remove.nombre}' eliminado del grupo.")
                except UsuarioGrupo.DoesNotExist:
                    messages.error(request, f"Error: {member_to_remove.nombre} no se encontró en la membresía activa.")
            
            return HttpResponseRedirect(reverse('grupo:gestionar_miembros', kwargs={'pk': grupo.pk}))

        messages.error(request, "Acción de gestión de miembros no válida.")
        return HttpResponseRedirect(reverse('grupo:detalle', kwargs={'pk': grupo.pk}))

# Vistas de Invitación 

class InvitationBaseView(LoginRequiredMixin, View):
    
    def get_invitation(self, inv_pk, request):
        return get_object_or_404(
            GrupoInvitation, 
            pk=inv_pk, 
            invitado=request.user, 
            estado='PENDIENTE'
        )

class AcceptInvitationView(InvitationBaseView):
    def post(self, request, inv_pk):
        with transaction.atomic():
            invitation = self.get_invitation(inv_pk, request)
            grupo = invitation.grupo
            
            # Asigno rol 'Miembro' por defecto para los invitados.
            UsuarioGrupo.objects.create(
                id_usuario=request.user,
                id_grupo=grupo,
                rol='Miembro' 
            )
            
            # Actualizar el estado de la invitación
            invitation.estado = 'ACEPTADA'
            invitation.save()
            
            #  Marcar la notificación de invitación como leída
            if hasattr(invitation, 'notificacion') and invitation.notificacion:
                invitation.notificacion.leida = True
                invitation.notificacion.save()

            #  Notificar al ADMINISTRADOR que la invitación fue aceptada
            admin = grupo.id_admin 
            url_detalle = reverse('grupo:detalle', kwargs={'pk': grupo.pk})
            
            Notificacion.objects.create(
                id_usuario=admin,
                tipo='INVITACION_ACEPTADA',
                mensaje=f"{request.user.nombre} ha aceptado tu invitación y se unió al grupo {grupo.titulo}.",
                url_accion=url_detalle
            )

            messages.success(request, f"¡Te has unido al grupo '{grupo.titulo}'!")
            #   Redirigir al detalle del grupo
            return HttpResponseRedirect(reverse('grupo:detalle', kwargs={'pk': grupo.pk}))

class RejectInvitationView(InvitationBaseView):
    def post(self, request, inv_pk):
        with transaction.atomic():
            invitation = self.get_invitation(inv_pk, request)
            grupo = invitation.grupo
            
            # Actualizar el estado 
            invitation.estado = 'RECHAZADA'
            invitation.save()
            
            # Marcar la notificación como leída
            if hasattr(invitation, 'notificacion') and invitation.notificacion:
                invitation.notificacion.leida = True
                invitation.notificacion.save()

            messages.info(request, f"Has rechazado la invitación al grupo '{grupo.titulo}'.")
            return HttpResponseRedirect(reverse('notificacion:lista'))
