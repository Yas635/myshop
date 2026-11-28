# MyShop (Artheaory) : boutique de vêtements en ligne

Site e-commerce **bilingue (français / arabe)** développé avec **Django** : catalogue par collections, variantes de produits (taille, couleur, stock), panier, coupons, zones de livraison, commande avec paiement à la livraison et suivi de commande. Déployable avec **Docker** (PostgreSQL + Gunicorn).

## Fonctionnalités

- **Catalogue** : collections, produits mis en avant et nouveautés, page produit avec choix de la taille et de la couleur
- **Stock par variante** : une variante (taille + couleur) a son propre stock ; l'ajout au panier est limité par ce stock
- **Panier** en session : ajout, modification, suppression, « acheter maintenant »
- **Coupons** : réduction en pourcentage ou montant fixe, avec montant minimum de commande
- **Livraison par zone** : tarif par ville et seuil de livraison gratuite
- **Commande** : paiement à la livraison ; la commande est **transactionnelle** (verrouillage du stock avec `select_for_update`, tout ou rien)
- **Suivi de commande** : numéro de commande + numéro de téléphone
- **Favoris** (stockés dans le navigateur)
- **Bilingue FR / AR** avec affichage de droite à gauche pour l'arabe
- **Administration Django** pour gérer produits, stocks, commandes, coupons et zones
- Commande `seed_store` pour générer un catalogue de démonstration
- Sécurité : cookies sécurisés et HTTPS en production, valeurs sensibles dans l'environnement

## Démarrage rapide (sans Docker)

```bash
python -m venv venv
source venv/bin/activate          # Windows : venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # puis adaptez les valeurs (chargez-les dans votre shell)
python manage.py migrate
python manage.py seed_store       # catalogue de démonstration
python manage.py createsuperuser  # accès à /admin
python manage.py runserver
```

Ouvrez http://127.0.0.1:8000. Les produits de démonstration n'ont pas de photo : ajoutez-en dans l'administration (`/admin`). Sans photo, le site affiche un espace réservé.

## Avec Docker (PostgreSQL)

```bash
cp .env.example .env              # renseignez POSTGRES_PASSWORD et DJANGO_SECRET_KEY
docker compose up --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_store
```

## Tests

```bash
python manage.py test
```

Les tests couvrent le panier, les coupons, les zones de livraison, le stock, la commande complète et la **confidentialité des commandes** (la page de confirmation n'est visible que par l'acheteur, et le suivi exige un numéro de téléphone valide).

## Structure

```
config/                 paramètres Django (variables d'environnement)
artheaory/
├── models.py           Category, Product, ProductVariant, Customer, Address,
│                       DeliveryZone, Coupon, Order, OrderItem
├── views.py            catalogue, panier, coupons, commande, suivi
├── cart_utils.py       calculs du panier
├── translations.py     textes français et arabes
├── management/commands/seed_store.py   données de démonstration
├── templates/ static/  interface
└── tests.py
Dockerfile, docker-compose.yml
```

## Limites et pistes d'amélioration

- Paiement à la livraison uniquement : pas de paiement en ligne.
- Pas de comptes clients : le suivi se fait avec le numéro de commande et le téléphone.
- Pistes : paiement en ligne (CMI, Stripe), e-mails de confirmation, comptes clients, recherche de produits.
