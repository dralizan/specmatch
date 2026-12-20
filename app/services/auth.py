"""AuthService: autenticacion del administrador con hash bcrypt (RNF-03).

Importante: bcrypt es un HASH unidireccional con salt, no cifrado. La contrasena nunca se guarda ni se puede recuperar.
"""
import re
import bcrypt

EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s]{2,}$")
MIN_PASSWORD_LENGTH = 10


def hash_password(plain):
    if not isinstance(plain, str) or len(plain) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"La contrasena debe tener al menos {MIN_PASSWORD_LENGTH} caracteres.")
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")


class AuthService:
    # hash de una contrasena inexistente: se compara igualmente para igualar tiempos de respuesta
    _DUMMY = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt(rounds=12))

    def __init__(self, users):
        self.users = users

    def authenticate(self, email, password):
        """Devuelve la fila del usuario o None. No distingue entre correo inexistente y contrasena incorrecta."""
        if not isinstance(email, str) or not isinstance(password, str) or not EMAIL_RE.match(email) or len(password) > 200:
            bcrypt.checkpw(b"x", self._DUMMY)
            return None
        user = self.users.find_by_email(email.strip().lower())
        stored = user["password_hash"].encode("ascii") if user else self._DUMMY
        ok = bcrypt.checkpw(password.encode("utf-8"), stored)
        return user if (user and ok) else None

    @staticmethod
    def require_admin(user):
        return bool(user) and user["role"] == "admin"

    def create_admin(self, email, password):
        email = email.strip().lower()
        if not EMAIL_RE.match(email):
            raise ValueError("Correo invalido.")
        return self.users.create_admin(email, hash_password(password))
