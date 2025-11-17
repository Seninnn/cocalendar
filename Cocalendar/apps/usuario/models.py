from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager

# Manager de Usuario Personalizado
class UsuarioManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Los usuarios deben tener una dirección de email válida')

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)

        # Establece la contraseña y la hashea
        user.set_password(password) 
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        # Asegura que los campos de staff y superusuario sean True por defecto
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)


# Modelo de Usuario (Hereda de AbstractBaseUser)
class Usuario(AbstractBaseUser):
    # Campos que tú definiste
    nombre = models.CharField(max_length=255) 
    email = models.EmailField(unique=True) 
    notificaciones_activas = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    # Campos OBLIGATORIOS para la autenticación de Django
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False) # Para roles de administrador

    #    CONFIGURACIONES DE AUTENTICACIÓN
    USERNAME_FIELD = 'email'  # Campo que se usará para iniciar sesión
    REQUIRED_FIELDS = ['nombre'] # Campos que se piden al crear un superusuario

    # Asignación del Manager
    objects = UsuarioManager() 

    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'

    def __str__(self):
        return self.email

    # Métodos OBLIGATORIOS para permisos de Django
    def has_perm(self, perm, obj=None):
        return self.is_superuser

    def has_module_perms(self, app_label):
        return self.is_superuser

class DiaBloqueado(models.Model):
    usuario = models.ForeignKey(
        'Usuario', # Referencia al modelo de usuario en este mismo archivo
        on_delete=models.CASCADE,
        related_name='dias_bloqueados',
        verbose_name='Usuario'
    )
    fecha = models.DateField(
        verbose_name="Día Bloqueado"
    )
    class Meta:
        # Asegura que un usuario no pueda bloquear la misma fecha más de una vez
        unique_together = ('usuario', 'fecha')
        verbose_name = "Día Bloqueado"
        verbose_name_plural = "Días Bloqueados"

    def __str__(self):
        return f"{self.usuario.nombre} bloqueó el {self.fecha}"        