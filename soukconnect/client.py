
import re


class Client:
    _EMAIL_PATTERN = re.compile(
        r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$",
        re.IGNORECASE
    )

    def __init__(self, nom, email, ville, est_pro=False):
        if not nom:
            raise ValueError("Le nom du client est obligatoire.")

        if not isinstance(email, str) or not self._EMAIL_PATTERN.match(email):
            raise ValueError("Adresse e-mail invalide.")

        self._nom = nom
        self._email = email.lower()
        self._ville = ville
        self._est_pro = est_pro

    @property
    def nom(self):
        return self._nom

    @property
    def email(self):
        return self._email

    @property
    def ville(self):
        return self._ville

    def est_pro(self):
        return self._est_pro

    def __eq__(self, other):
        if not isinstance(other, Client):
            return NotImplemented
        return self.email == other.email

    def __hash__(self):
        return hash(self.email)
