from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100)
    def __str__(self):
        return self.name


class Item(models.Model):
    name = models.CharField(max_length=100)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    price = models.IntegerField()
    available = models.BooleanField(default=True)
    image = models.ImageField(upload_to='items/', blank=True, null=True)
    def __str__(self):
        return self.name


class Reservation(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('validee', 'Validée'),
        ('payee', 'Payée'),
        ('confirmee', 'Confirmée'),
        ('cloturee', 'Clôturée'),
        ('refusee', 'Refusée'),
    ]
    customer = models.CharField(max_length=100)
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    date_debut = models.DateField()
    date_fin = models.DateField()
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')
    date_retour = models.DateField(null=True, blank=True)


class Paiement(models.Model):
    MODE_CHOICES = [
        ('especes', 'Espèces'),
        ('carte', 'Carte bancaire'),
        ('virement', 'Virement'),
    ]
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('paye', 'Payé'),
    ]
    reservation = models.OneToOneField(Reservation, on_delete=models.CASCADE)
    montant = models.IntegerField()
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')
    mode = models.CharField(max_length=20, choices=MODE_CHOICES, default='especes')
    date_paiement = models.DateField(null=True, blank=True)


class Notification(models.Model):
    destinataire = models.CharField(max_length=100)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)
    lu = models.BooleanField(default=False)
    def __str__(self):
        return f"{self.destinataire} — {self.message[:50]}"


class Historique(models.Model):
    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE)
    action = models.CharField(max_length=100)
    date = models.DateTimeField(auto_now_add=True)
    effectue_par = models.CharField(max_length=100)
    def __str__(self):
        return f"{self.action} — {self.reservation.item.name}"


class Message(models.Model):
    expediteur = models.CharField(max_length=100)
    destinataire = models.CharField(max_length=100, default='admin')  
    contenu = models.TextField()
    date = models.DateTimeField(auto_now_add=True)
    reponse = models.TextField(null=True, blank=True)
    date_reponse = models.DateTimeField(null=True, blank=True)
    def __str__(self):
        return f"{self.expediteur} → {self.destinataire} — {self.contenu[:50]}"