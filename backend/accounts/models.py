from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, name, password, role):
        user = self.model(email=email.lower(), name=name, role=role)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, password):
        """La usa `manage.py createsuperuser` para crear al dueño."""
        return self.create_user(email, name, password, role=User.Role.OWNER)

    def get_by_natural_key(self, email):
        # Al entrar da lo mismo escribir el email en mayúsculas o minúsculas.
        return self.get(email=email.lower())


class User(AbstractBaseUser):
    class Role(models.TextChoices):
        OWNER = "owner", "Dueño"
        SELLER = "seller", "Vendedor"

    email = models.EmailField(unique=True)
    name = models.CharField(max_length=150)
    role = models.CharField(max_length=10, choices=Role)
    is_active = models.BooleanField(default=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        db_table = "user"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=["owner", "seller"]), name="user_role_valid"
            ),
        ]

    def __str__(self):
        return self.email
