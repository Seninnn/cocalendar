from django.views.generic import TemplateView
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views.generic.edit import FormView 
from django.urls import reverse_lazy, reverse
from django.contrib.auth import login as auth_login
from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect, render
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import update_session_auth_hash
from typing import cast

from .forms import (
    RegistroUsuarioForm, 
    AjustesUsuarioForm, 
    CambioContrasenaForm,
    DiaBloqueadoFormSet)
from .models import Usuario, DiaBloqueado 


# VISTAS PRINCIPALES

@method_decorator(login_required, name='dispatch')
class HomeView(TemplateView):
    template_name = "usuario/home.html" 

class LandingPageView(TemplateView):
    template_name = "usuario/landing.html"
    
class RegistroUsuarioView(FormView):
    template_name = 'usuario/registro.html'
    form_class = RegistroUsuarioForm
    success_url = reverse_lazy('home') 

    def form_valid(self, form):
        #   Validar email único antes de crear usuario
        email = form.cleaned_data['email']
        if Usuario.objects.filter(email=email).exists():
            form.add_error('email', 'Este email ya está registrado. Por favor, usa otro email.')
            return self.form_invalid(form)
            
        # Crear el nuevo objeto Usuario
        nuevo_usuario = Usuario.objects.create(
            nombre=form.cleaned_data['nombre'],
            email=email,
            notificaciones_activas=True, 
        )
        
        # Hashear y guardar la contraseña de forma segura
        nuevo_usuario.set_password(form.cleaned_data['contrasena1'])
        nuevo_usuario.save()
        
        # Loguear al usuario automáticamente
        auth_login(self.request, nuevo_usuario)
        
        return super().form_valid(form)

# VISTA: Ajustes, Email, Contraseña y Días Bloqueados

@method_decorator(login_required, name='dispatch')
class AjustesUsuarioView(View):
    template_name = 'usuario/ajustes.html'
    
    def get_context(self, user_form=None, password_form=None, dia_formset=None):
        user = cast(Usuario, self.request.user)
        
        # Verificar que el usuario esté autenticado 
        if not user.is_authenticated:
            raise PermissionError("Usuario no autenticado")
        
        if user_form is None:
            user_form = AjustesUsuarioForm(instance=user)
        
        if password_form is None:
            password_form = CambioContrasenaForm(user=user)
            
        #   Filtrar por el campo 'usuario' del modelo DiaBloqueado
        dias_bloqueados_queryset = DiaBloqueado.objects.filter(usuario=user)
        
        if dia_formset is None:
            dia_formset = DiaBloqueadoFormSet(
                queryset=dias_bloqueados_queryset, 
                prefix='dias_bloqueados'
            )
            
        return {
            'user_form': user_form,
            'password_form': password_form,
            'dia_formset': dia_formset,
        }

    def get(self, request, *args, **kwargs):
        context = self.get_context()
        return render(request, self.template_name, context)

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        if 'guardar_usuario_email' in request.POST:
            return self._handle_usuario_email_form(request)
        elif 'guardar_contrasena' in request.POST:
            return self._handle_contrasena_form(request)
        elif 'guardar_dias_bloqueados' in request.POST:
            return self._handle_dias_bloqueados_form(request)
        
        messages.error(request, "Acción de formulario no reconocida.")
        return redirect(reverse('ajustes'))


    # Manejador para Nombre, Email y Notificaciones
    def _handle_usuario_email_form(self, request):
        #   Type cast para resolver problema de Pylance
        user = cast(Usuario, request.user)
        user_form = AjustesUsuarioForm(request.POST, instance=user)
        
        if user_form.is_valid():
            user_form.save()
            messages.success(request, "Tu nombre y correo electrónico han sido actualizados.")
            return redirect(reverse('ajustes'))

        # Si el formulario falla, devolvemos el render con errores
        messages.error(request, "Error al actualizar tus datos. Revisa el formulario.")
        context = self.get_context(user_form=user_form)
        return render(request, self.template_name, context)

    # Manejador para Contraseña
    def _handle_contrasena_form(self, request):
        #   Type cast para resolver problema de Pylance
        user = cast(Usuario, request.user)
        password_form = CambioContrasenaForm(user=user, data=request.POST)
        
        if password_form.is_valid():
            user = password_form.save()
            update_session_auth_hash(request, user) 
            messages.success(request, "Tu contraseña ha sido cambiada con éxito.")
            return redirect(reverse('ajustes'))

        # Si el formulario falla, devolvemos el render con errores
        messages.error(request, "Error al cambiar la contraseña. Revisa la contraseña actual y la confirmación.")
        context = self.get_context(password_form=password_form)
        return render(request, self.template_name, context)

    # Manejador para Días Bloqueados (Formset)
    @transaction.atomic
    def _handle_dias_bloqueados_form(self, request):
        #   Type cast para resolver problema de Pylance
        user = cast(Usuario, request.user)
        
        #   Recrear el queryset para el Formset con los datos POST
        dias_bloqueados_queryset = DiaBloqueado.objects.filter(usuario=user)
        
        dia_formset = DiaBloqueadoFormSet(
            request.POST, 
            queryset=dias_bloqueados_queryset, 
            prefix='dias_bloqueados'
        )

        if dia_formset.is_valid():
            try:
                instances = dia_formset.save(commit=False)
                for instance in instances:
                    #   Asignar el FK 'usuario' (para nuevas instancias)
                    if not instance.pk:
                        instance.usuario = user 
                    instance.save()
                
                # Manejar objetos a eliminar
                for obj in dia_formset.deleted_objects:
                    obj.delete()
                    
                messages.success(request, "Tus días libres/bloqueados han sido actualizados con éxito.")
                return redirect(reverse('ajustes'))
            
            except Exception as e:
                # Captura de errores de base de datos (ej. IntegrityError por unique_together)
                messages.error(request, f"Error al guardar los días bloqueados: {e}")
                # El context no está actualizado con los errores del formset, por lo que redirigimos para limpiar
                return redirect(reverse('ajustes')) 

        else:
            # Si el formset no es válido, volvemos a renderizar con los errores
            messages.error(request, "Error al guardar los días. Revisa si las fechas son válidas o están duplicadas.")
            context = self.get_context(dia_formset=dia_formset)
            return render(request, self.template_name, context)