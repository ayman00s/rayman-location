from django.shortcuts import render, redirect
from .models import Item, Reservation, Category, Paiement, Notification, Historique, Message
from datetime import date, date as dt
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.utils import timezone
import requests as req
import os


def home(request):
    category = request.GET.get('category')
    search = request.GET.get('search')
    items = Item.objects.all()
    categories = Category.objects.all()
    if category:
        items = items.filter(category__name=category)
    if search:
        items = items.filter(name__icontains=search)
    notifications = []
    if request.user.is_authenticated:
        notifications = Notification.objects.filter(
            destinataire=request.user.username, lu=False
        ).order_by('-date')
    return render(request, 'home.html', {
        'items': items, 'search': search,
        'notifications': notifications, 'categories': categories,
    })


def reserve(request, item_id):
    item = Item.objects.get(id=item_id)
    if not request.user.is_authenticated:
        return redirect('/login/')
    reserved_dates = Reservation.objects.filter(
        item=item, statut__in=['en_attente', 'validee', 'payee', 'confirmee']
    )
    if request.method == 'POST':
        date_debut = request.POST.get('date_debut')
        date_fin = request.POST.get('date_fin')
        d_debut = dt.fromisoformat(date_debut)
        d_fin = dt.fromisoformat(date_fin)
        if d_debut < dt.today():
            return render(request, 'reserve.html', {
                'item': item, 'reserved_dates': reserved_dates,
                'error': 'La date de début ne peut pas être dans le passé.'
            })
        if d_fin <= d_debut:
            return render(request, 'reserve.html', {
                'item': item, 'reserved_dates': reserved_dates,
                'error': 'La date de fin doit être après la date de début.'
            })
        chevauchement = Reservation.objects.filter(
            item=item, statut__in=['en_attente', 'validee', 'payee', 'confirmee'],
            date_debut__lt=d_fin, date_fin__gt=d_debut
        ).exists()
        if chevauchement:
            return render(request, 'reserve.html', {
                'item': item, 'reserved_dates': reserved_dates,
                'error': 'Cette voiture est déjà réservée pour ces dates.'
            })
        reservation = Reservation.objects.create(
            customer=request.user.username, item=item,
            date_debut=date_debut, date_fin=date_fin, statut='en_attente'
        )
        Historique.objects.create(
            reservation=reservation, action='Réservation créée',
            effectue_par=request.user.username
        )
        admins = User.objects.filter(is_staff=True)
        for admin in admins:
            Notification.objects.create(
                destinataire=admin.username,
                message=f"{request.user.username} a créé une réservation pour '{item.name}' du {date_debut} au {date_fin}."
            )
        return redirect('/reservations/')
    return render(request, 'reserve.html', {'item': item, 'reserved_dates': reserved_dates})


def reservation_list(request):
    reservations = Reservation.objects.filter(customer=request.user.username)
    notifications = Notification.objects.filter(
        destinataire=request.user.username, lu=False
    ).order_by('-date')
    return render(request, 'reservations.html', {
        'reservations': reservations, 'notifications': notifications,
    })


def delete_reservation(request, reservation_id):
    reservation = Reservation.objects.get(id=reservation_id)
    admins = User.objects.filter(is_staff=True)
    for admin in admins:
        Notification.objects.create(
            destinataire=admin.username,
            message=f"{reservation.customer} a annulé sa réservation pour '{reservation.item.name}'."
        )
    reservation.delete()
    return redirect('/reservations/')


def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('/')
    return render(request, 'login.html')


def user_logout(request):
    logout(request)
    return redirect('/')


def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        if not username or not password or not email:
            return render(request, 'register.html', {'error': 'Fill all fields'})
        if User.objects.filter(username=username).exists():
            return render(request, 'register.html', {'error': 'User already exists'})
        User.objects.create_user(username=username, password=password, email=email)
        return redirect('/login/')
    return render(request, 'register.html')


@staff_member_required
def dashboard(request):
    items = Item.objects.all()
    reservations = Reservation.objects.all()
    users = User.objects.all()
    categories = Category.objects.all()
    notifications = Notification.objects.filter(
        destinataire=request.user.username, lu=False
    ).order_by('-date')
    historique = Historique.objects.all().order_by('-date')[:20]
    paiements = Paiement.objects.all().order_by('-date_paiement')
    messages_clients = Message.objects.all().order_by('-date')
    return render(request, 'dashboard.html', {
        'items': items, 'reservations': reservations, 'users': users,
        'categories': categories, 'notifications': notifications,
        'historique': historique, 'paiements': paiements,
        'messages_clients': messages_clients,
        'total_items': items.count(), 'total_reservations': reservations.count(),
        'total_users': users.count(), 'available_items': items.filter(available=True).count(),
        'reservations_en_attente': reservations.filter(statut='en_attente').count(),
        'locations_en_cours': reservations.filter(statut='confirmee').count(),
        'retours_enregistres': reservations.filter(statut='cloturee').count(),
        'total_paiements': Paiement.objects.filter(statut='paye').count(),
    })


def profile(request):
    if not request.user.is_authenticated:
        return redirect('/login/')
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = request.user
        if username:
            user.username = username
        if email:
            user.email = email
        if password:
            user.set_password(password)
        user.save()
        return redirect('/login/')
    return render(request, 'profile.html')


@staff_member_required
def valider_reservation(request, reservation_id):
    reservation = Reservation.objects.get(id=reservation_id)
    reservation.statut = 'validee'
    reservation.save()
    Notification.objects.create(
        destinataire=reservation.customer,
        message=f"Votre réservation pour '{reservation.item.name}' a été validée. Vous pouvez maintenant payer."
    )
    Historique.objects.create(
        reservation=reservation, action='Réservation validée par admin',
        effectue_par=request.user.username
    )
    return redirect('/dashboard/')


@staff_member_required
def refuser_reservation(request, reservation_id):
    reservation = Reservation.objects.get(id=reservation_id)
    reservation.statut = 'refusee'
    reservation.item.available = True
    reservation.item.save()
    reservation.save()
    Notification.objects.create(
        destinataire=reservation.customer,
        message=f"Votre réservation pour '{reservation.item.name}' a été refusée."
    )
    Historique.objects.create(
        reservation=reservation, action='Réservation refusée par admin',
        effectue_par=request.user.username
    )
    return redirect('/dashboard/')


def payer_reservation(request, reservation_id):
    reservation = Reservation.objects.get(id=reservation_id)
    if not request.user.is_authenticated:
        return redirect('/login/')

    if request.method == 'POST':
        mode = request.POST.get('mode')
        jours = (reservation.date_fin - reservation.date_debut).days
        montant = jours * reservation.item.price

        if mode == 'carte':
            card_number = request.POST.get('card_number', '')
            cvv = request.POST.get('cvv', '')
            card_holder = request.POST.get('card_holder', request.user.username)
            expire_date = request.POST.get('expire_date', '2028-01-01')

            try:
                api_response = req.post(
                    'http://127.0.0.1:5000/AddTransactions',
                    json={
                        'card_number': card_number,
                        'cvv': cvv,
                        'card_holder_name': card_holder,
                        'expire_date': expire_date,
                        'amount': float(montant),
                        'date': str(dt.today()),
                        'time': str(timezone.now().time())
                    },
                    timeout=5
                )
                if api_response.status_code != 201:
                    return render(request, 'paiement.html', {
                        'reservation': reservation,
                        'error': '❌ Paiement refusé. Vérifiez vos informations de carte.'
                    })
                payment_id = api_response.json().get('payment_id')
            except Exception as e:
                return render(request, 'paiement.html', {
                    'reservation': reservation,
                    'error': '❌ Erreur de connexion avec le service de paiement.'
                })

        Paiement.objects.create(
            reservation=reservation, montant=montant,
            statut='paye', mode=mode, date_paiement=dt.today()
        )
        reservation.statut = 'payee'
        reservation.save()

        admins = User.objects.filter(is_staff=True)
        for admin in admins:
            Notification.objects.create(
                destinataire=admin.username,
                message=f"{reservation.customer} a payé {montant} MAD pour '{reservation.item.name}'."
            )
        Historique.objects.create(
            reservation=reservation,
            action=f'Paiement effectué — {montant} MAD via {mode}',
            effectue_par=request.user.username
        )
        return redirect('/reservations/')

    return render(request, 'paiement.html', {'reservation': reservation})


@staff_member_required
def confirmer_paiement(request, reservation_id):
    reservation = Reservation.objects.get(id=reservation_id)
    reservation.statut = 'confirmee'
    reservation.save()
    Notification.objects.create(
        destinataire=reservation.customer,
        message=f"Votre paiement pour '{reservation.item.name}' a été confirmé par l'admin."
    )
    Historique.objects.create(
        reservation=reservation, action='Paiement confirmé par admin',
        effectue_par=request.user.username
    )
    return redirect('/dashboard/')


@staff_member_required
def cloturer_reservation(request, reservation_id):
    reservation = Reservation.objects.get(id=reservation_id)
    reservation.statut = 'cloturee'
    reservation.date_retour = dt.today()
    reservation.save()
    reservation.item.available = True
    reservation.item.save()
    Notification.objects.create(
        destinataire=reservation.customer,
        message=f"Votre location de '{reservation.item.name}' est clôturée. Date de retour : {dt.today()}. Merci !"
    )
    Historique.objects.create(
        reservation=reservation, action='Location clôturée — article retourné',
        effectue_par=request.user.username
    )
    return redirect('/dashboard/')


def item_detail(request, item_id):
    item = Item.objects.get(id=item_id)
    return render(request, 'item_detail.html', {'item': item})


@staff_member_required
def add_item(request):
    categories = Category.objects.all()
    if request.method == 'POST':
        name = request.POST.get('name')
        price = request.POST.get('price')
        category_id = request.POST.get('category')
        image = request.FILES.get('image')
        category = Category.objects.get(id=category_id)
        Item.objects.create(name=name, price=price, category=category, image=image, available=True)
        return redirect('/dashboard/items/')
    return render(request, 'add_item.html', {'categories': categories})


def marquer_lu(request, notif_id):
    notification = Notification.objects.get(id=notif_id)
    notification.lu = True
    notification.save()
    return redirect(request.META.get('HTTP_REFERER', '/'))


GITHUB_TOKEN = os.environ.get('GITHUB_TOKEN', '')

def chatbot(request):
    if request.method == 'POST':
        user_message = request.POST.get('message')
        try:
            response = req.post(
                "https://models.inference.ai.azure.com/chat/completions",
                headers={
                    "Authorization": f"Bearer {GITHUB_TOKEN}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": "Tu es un assistant pour le site de location Rayman Location. Tu aides les clients avec leurs questions sur les réservations, les articles disponibles et les paiements. Réponds en français et de manière concise."},
                        {"role": "user", "content": user_message}
                    ]
                }
            )
            data = response.json()
            bot_response = data['choices'][0]['message']['content']
        except:
            bot_response = "Désolé, une erreur s'est produite. Veuillez réessayer."
        return JsonResponse({'response': bot_response})


def contact(request):
    if not request.user.is_authenticated:
        return redirect('/login/')

    if request.method == 'POST':
        contenu = request.POST.get('contenu')

        Message.objects.create(
            expediteur=request.user.username,
            destinataire='admin',
            contenu=contenu
        )

        a_recu_message_admin = Message.objects.filter(
            expediteur='admin',
            destinataire=request.user.username
        ).exists()

        admins = User.objects.filter(is_staff=True)
        for admin in admins:
            if a_recu_message_admin:
                Notification.objects.create(
                    destinataire=admin.username,
                    message=f"📩 {request.user.username} a répondu à votre message : '{contenu[:50]}...'"
                )
            else:
                Notification.objects.create(
                    destinataire=admin.username,
                    message=f"✉️ Nouveau message de {request.user.username} : '{contenu[:50]}...'"
                )

        return redirect('/contact/?sent=1')

    sent = request.GET.get('sent')
    messages_envoyes = Message.objects.filter(
        expediteur=request.user.username,
        destinataire='admin'
    ).order_by('-date')
    messages_recus = Message.objects.filter(
        expediteur='admin',
        destinataire=request.user.username
    ).order_by('-date')

    return render(request, 'contact.html', {
        'sent': sent,
        'messages': messages_envoyes,
        'messages_recus': messages_recus,
    })


@staff_member_required
def repondre_message(request, message_id):
    message = Message.objects.get(id=message_id)
    if request.method == 'POST':
        reponse = request.POST.get('reponse')
        message.reponse = reponse
        message.date_reponse = timezone.now()
        message.save()
        Notification.objects.create(
            destinataire=message.expediteur,
            message=f"L'admin a répondu à votre message : '{reponse}'"
        )
    return redirect('/dashboard/messages/')


@staff_member_required
def supprimer_item(request, item_id):
    item = Item.objects.get(id=item_id)
    item.delete()
    return redirect('/dashboard/items/')


@staff_member_required
def modifier_item(request, item_id):
    item = Item.objects.get(id=item_id)
    categories = Category.objects.all()
    if request.method == 'POST':
        name = request.POST.get('name')
        price = request.POST.get('price')
        category_id = request.POST.get('category')
        image = request.FILES.get('image')
        item.name = name
        item.price = price
        item.category = Category.objects.get(id=category_id)
        if image:
            item.image = image
        item.save()
        return redirect('/dashboard/items/')
    return render(request, 'modifier_item.html', {'item': item, 'categories': categories})


@staff_member_required
def dashboard_items(request):
    items = Item.objects.all()
    return render(request, 'dashboard_items.html', {
        'items': items,
        'total_items': items.count(),
        'available_items': items.filter(available=True).count(),
    })


@staff_member_required
def dashboard_reservations(request):
    reservations = Reservation.objects.all()
    return render(request, 'dashboard_reservations.html', {
        'reservations': reservations,
        'total_reservations': reservations.count(),
        'en_attente': reservations.filter(statut='en_attente').count(),
    })


@staff_member_required
def dashboard_paiements(request):
    paiements = Paiement.objects.all().order_by('-date_paiement')
    return render(request, 'dashboard_paiements.html', {
        'paiements': paiements,
        'total_paiements': paiements.count(),
    })


@staff_member_required
def dashboard_users(request):
    users = User.objects.all()
    return render(request, 'dashboard_users.html', {
        'users': users,
        'total_users': users.count(),
    })


@staff_member_required
def dashboard_historique(request):
    historique = Historique.objects.all().order_by('-date')
    return render(request, 'dashboard_historique.html', {'historique': historique})


@staff_member_required
def dashboard_messages(request):
    messages_clients = Message.objects.filter(
        destinataire='admin'
    ).order_by('-date')
    messages_envoyes = Message.objects.filter(
        expediteur='admin'
    ).order_by('-date')
    users = User.objects.all()
    return render(request, 'dashboard_messages.html', {
        'messages_clients': messages_clients,
        'messages_envoyes': messages_envoyes,
        'total_messages': messages_clients.count(),
        'users': users,
    })

@staff_member_required
def envoyer_message_client(request, username):
    if request.method == 'POST':
        contenu = request.POST.get('contenu')
        
        Message.objects.create(
            expediteur='admin',
            destinataire=username,
            contenu=contenu
        )
        
        Notification.objects.create(
            destinataire=username,
            message=f"L'admin vous a envoyé un message : '{contenu[:50]}...'"
        )
        
    return redirect('/dashboard/messages/')