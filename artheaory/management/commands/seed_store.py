from django.core.management.base import BaseCommand
from django.utils.text import slugify

from artheaory.models import Category, DeliveryZone, Product, ProductVariant


class Command(BaseCommand):
    help = "Crée des collections, produits et zones de livraison de démonstration."

    def handle(self, *args, **options):
        collections = [
            ("Legacy Capsule", "Pièces signatures de la saison."),
            ("Nate's Edit", "Une sélection urbaine, graphique et nette."),
            ("Creator's Club", "Looks éditoriaux, volumes amples."),
        ]
        categories = []
        for name, description in collections:
            category, _ = Category.objects.get_or_create(
                slug=slugify(name),
                defaults={"name": name, "description": description, "is_active": True},
            )
            categories.append(category)

        catalog = [
            (0, "Steed Cap Vintage", "Casquette deux tons, visière structurée.", "890.00", True, True, [("OS", "Blanc/Noir", 12)]),
            (0, "Boxed Raglan Vintage", "T-shirt raglan contrasté, coupe boxy.", "1290.00", True, True, [("S", "Blanc", 8), ("M", "Blanc", 10), ("L", "Blanc", 6)]),
            (0, "Boxy SS Baseball Shirt", "Chemise baseball overlay, rayures discrètes.", "1590.00", True, False, [("S", "Rayé", 5), ("M", "Rayé", 7), ("L", "Rayé", 4)]),
            (0, "Legacy Work Pant", "Pantalon workwear, tombé droit.", "1790.00", True, True, [("30", "Beige", 4), ("32", "Beige", 6), ("34", "Beige", 5)]),
            (1, "Elton Relaxed SS Shirt", "Chemise fluide, col ouvert.", "1490.00", False, True, [("S", "Blanc", 6), ("M", "Blanc", 8), ("L", "Blanc", 5)]),
            (1, "Badge Knit Short", "Short maille, badge ton sur ton.", "990.00", False, True, [("S", "Noir", 7), ("M", "Noir", 9), ("L", "Noir", 4)]),
            (1, "ZZ Football Polo", "Polo football, rayures contrastées.", "1390.00", True, False, [("S", "Vert", 3), ("M", "Vert", 6), ("L", "Vert", 4)]),
            (1, "Boxy SS Oversized Shirt", "Chemise oversize, manches tombantes.", "1490.00", False, True, [("S", "Noir", 5), ("M", "Noir", 7), ("L", "Noir", 6)]),
        ]

        created = 0
        for index, name, description, price, featured, is_new, variants in catalog:
            product, was_created = Product.objects.get_or_create(
                slug=slugify(name),
                defaults={
                    "category": categories[index],
                    "name": name,
                    "description": description,
                    "price": price,
                    "is_featured": featured,
                    "is_new": is_new,
                    "is_active": True,
                },
            )
            if was_created:
                created += 1
            for size, color, stock in variants:
                ProductVariant.objects.get_or_create(
                    product=product,
                    size=size,
                    color=color,
                    defaults={"stock": stock, "is_active": True},
                )

        for city, price, threshold in (("Casablanca", "40.00", "800.00"), ("Rabat", "45.00", "900.00"), ("Marrakech", "50.00", "1000.00")):
            DeliveryZone.objects.get_or_create(
                name=city,
                defaults={"price": price, "free_delivery_threshold": threshold, "is_active": True},
            )

        self.stdout.write(self.style.SUCCESS(f"Catalogue prêt ({created} nouveaux produits)."))
