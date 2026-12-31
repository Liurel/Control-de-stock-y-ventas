from accounts.models import User


def create_seller(*, email, name, password):
    return User.objects.create_user(email, name, password, role=User.Role.SELLER)
