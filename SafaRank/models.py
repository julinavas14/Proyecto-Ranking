from django.contrib.auth.base_user import BaseUserManager, AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django_mongodb_backend.fields import ArrayField


# Create your models here.
class films(models.Model):
    code = models.IntegerField(null=False)
    name = models.CharField(max_length=200)
    categories = ArrayField(models.CharField(max_length=200), null=True, blank=True, default=list)
    fecha = models.CharField(max_length=200)
    imagen = models.URLField(max_length=500)

    class Meta:
        db_table = 'films'
        managed = False

    def __str__(self):
        return self.name


class category(models.Model):
    code = models.IntegerField(null=False)
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(max_length=300)


    class Meta:
        db_table = 'category'
        managed = False

    def __str__(self):
        return self.name


class reviews(models.Model):
    user = models.CharField(max_length=200)
    filmscode = models.IntegerField(null=False)
    reviewDate = models.CharField(max_length=50)
    rating = models.IntegerField()
    description = models.TextField()

    class Meta:
        db_table = 'reviews'
        managed = False

    def __str__(self):
        return f"{self.user} - {self.filmscode}"


class ranking(models.Model):
    user = models.CharField(max_length=200)
    rankingDate = models.CharField(max_length=200)
    categoryCode = models.IntegerField(null=False)
    rankingList = ArrayField(models.CharField(), null=True, blank=True, default=list)

    class Meta:
        db_table = 'ranking'
        managed = False

    def __str__(self):
        return self.user

class UserManager(BaseUserManager):
    def create_user(self, mail, username, role, password=None):
        if not mail or not username or not role:
            raise ValueError("Debes rellenar los campos requeridos (mail, username, role)")
        mail = self.normalize_email(mail)
        user = self.model(mail=mail, username=username, role=role)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, mail, username, role='admin', password=None):
        user = self.create_user(mail, username, role, password)
        user.is_superuser = True
        user.is_staff = True
        user.save(using=self._db)
        return user



class User(AbstractBaseUser, PermissionsMixin):
    ROLES = (
        ('admin', 'Administrador'),
        ('cliente', 'Cliente'),
    )

    mail = models.EmailField(unique=True)
    username = models.CharField(max_length=100, unique=True)
    role = models.CharField(max_length=20, choices=ROLES, default='cliente')
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['mail',  'role']

    def __str__(self):
        return self.username