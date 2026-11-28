from decimal import Decimal
import urllib.parse

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render

from .cart_utils import build_cart, get_delivery_context
from .models import (
    Address,
    Category,
    Coupon,
    Customer,
    DeliveryZone,
    Order,
    OrderItem,
    Product,
    ProductVariant,
)


def get_base_products():
    return Product.objects.filter(is_active=True).select_related("category").prefetch_related("variants")


def _active_categories():
    return Category.objects.filter(is_active=True)


def home(request):
    products = list(get_base_products().order_by("-is_featured", "-created_at")[:12])
    featured = [product for product in products if product.is_featured][:4]
    latest = products[:4]
    second_row = products[4:8]
    categories = list(_active_categories())

    fallback_heroes = [
        "https://images.unsplash.com/photo-1558769132-cb1aea458c5e?auto=format&fit=crop&w=1800&q=80",
        "https://images.unsplash.com/photo-1483985988355-763728e1935b?auto=format&fit=crop&w=1800&q=80",
        "https://images.unsplash.com/photo-1490481651871-ab68de25d43d?auto=format&fit=crop&w=1800&q=80",
    ]

    campaigns = []
    for index, category in enumerate(categories[:3]):
        image_url = category.image.url if category.image else fallback_heroes[index % len(fallback_heroes)]
        campaigns.append(
            {
                "category": category,
                "image_url": image_url,
                "kicker": "Collection exclusive",
                "title": category.name,
            }
        )

    if not campaigns:
        campaigns = [
            {
                "category": None,
                "image_url": fallback_heroes[0],
                "kicker": "Nouvelle saison",
                "title": "The Legacy Capsule",
            },
            {
                "category": None,
                "image_url": fallback_heroes[1],
                "kicker": "Édition limitée",
                "title": "Creator's Club",
            },
        ]

    context = {
        "hero": campaigns[0],
        "mid_campaign": campaigns[1] if len(campaigns) > 1 else campaigns[0],
        "bottom_campaign": campaigns[2] if len(campaigns) > 2 else campaigns[-1],
        "featured_products": featured or latest,
        "edit_products": second_row or latest,
        "categories": categories,
    }
    return render(request, "store/home.html", context)


def shop(request):
    products = get_base_products()
    categories = _active_categories()
    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()
    sort = request.GET.get("sort", "newest").strip()
    in_stock_only = request.GET.get("in_stock", "").strip() == "1"

    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    selected_category = None
    if category_slug:
        selected_category = categories.filter(slug=category_slug).first()
        if selected_category:
            products = products.filter(category=selected_category)

    if in_stock_only:
        products = products.filter(variants__stock__gt=0).distinct()

    if sort == "price_asc":
        products = products.order_by("price")
    elif sort == "price_desc":
        products = products.order_by("-price")
    elif sort == "name_asc":
        products = products.order_by("name")
    else:  # newest
        products = products.order_by("-created_at")

    total_results = products.count()
    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "products": page_obj,
        "total_results": total_results,
        "categories": categories,
        "query": query,
        "sort": sort,
        "in_stock_only": in_stock_only,
        "selected_category": selected_category.slug if selected_category else category_slug,
        "selected_category_obj": selected_category,
    }
    return render(request, "store/shop.html", context)


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category").prefetch_related("variants"),
        slug=slug,
        is_active=True,
    )
    variants = list(product.variants.filter(is_active=True))
    colors = []
    unique_sizes = []
    variants_payload = []
    for variant in variants:
        variants_payload.append(
            {"id": variant.id, "size": variant.size, "color": variant.color, "stock": variant.stock}
        )
        if variant.color not in colors:
            colors.append(variant.color)
        if variant.size not in unique_sizes:
            unique_sizes.append(variant.size)

    related_products = (
        get_base_products().filter(category=product.category)
        .exclude(id=product.id)
        .order_by("-created_at")[:4]
    )

    context = {
        "product": product,
        "variants": variants,
        "variants_payload": variants_payload,
        "colors": colors,
        "unique_sizes": unique_sizes,
        "related_products": related_products,
        "has_stock": any(variant.stock > 0 for variant in variants),
    }
    return render(request, "store/product_detail.html", context)


def add_to_cart(request):
    if request.method != "POST":
        return redirect("artheaory:shop")

    variant_id = request.POST.get("variant_id")
    action = request.POST.get("action", "").strip()

    if not variant_id:
        messages.error(request, "Veuillez choisir une taille et une couleur.")
        return redirect(request.META.get("HTTP_REFERER", "artheaory:shop"))

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    quantity = max(quantity, 1)
    variant = get_object_or_404(ProductVariant, id=variant_id, is_active=True, product__is_active=True)

    if variant.stock <= 0:
        messages.error(request, "Cet article est en rupture de stock.")
        return redirect("artheaory:product_detail", slug=variant.product.slug)

    cart = request.session.get("cart", {})
    variant_key = str(variant.id)
    current_qty = int(cart.get(variant_key, 0) or 0)
    new_qty = min(current_qty + quantity, variant.stock)

    if new_qty == current_qty:
        messages.warning(request, "Stock insuffisant pour ajouter davantage de cet article.")
    else:
        cart[variant_key] = new_qty
        request.session["cart"] = cart
        request.session.modified = True
        messages.success(request, f"« {variant.product.name} » ajouté au panier !")

    if action == "buy_now":
        return redirect("artheaory:checkout")

    return redirect("artheaory:cart")


def buy_now(request, variant_id):
    variant = get_object_or_404(ProductVariant, id=variant_id, is_active=True, product__is_active=True)
    if variant.stock <= 0:
        messages.error(request, "Cet article est en rupture de stock.")
        return redirect("artheaory:product_detail", slug=variant.product.slug)

    cart = request.session.get("cart", {})
    variant_key = str(variant.id)
    cart[variant_key] = min(cart.get(variant_key, 0) + 1, variant.stock)
    request.session["cart"] = cart
    request.session.modified = True

    return redirect("artheaory:checkout")


def cart(request):
    cart_items, products_total = build_cart(request)
    delivery_context = get_delivery_context(request, products_total)

    context = {
        "cart_items": cart_items,
        "products_total": products_total,
        **delivery_context,
    }
    if not cart_items:
        request.session.pop("delivery_zone_id", None)
        request.session.pop("coupon_code", None)
        request.session.modified = True
        context.update(get_delivery_context(request, Decimal("0.00")))
        context["products_total"] = Decimal("0.00")
        context["total"] = Decimal("0.00")
        context["delivery_fee"] = Decimal("0.00")
        context["selected_zone"] = None
    return render(request, "store/cart.html", context)


def apply_coupon(request):
    if request.method != "POST":
        return redirect("artheaory:cart")

    code = request.POST.get("coupon_code", "").strip()
    if not code:
        messages.error(request, "Veuillez saisir un code promo.")
        return redirect(request.META.get("HTTP_REFERER", "artheaory:cart"))

    coupon = Coupon.objects.filter(code__iexact=code, is_active=True).first()
    if not coupon:
        messages.error(request, "Ce code promo n'existe pas ou n'est plus actif.")
        return redirect(request.META.get("HTTP_REFERER", "artheaory:cart"))

    cart_items, products_total = build_cart(request)
    if products_total < coupon.min_order_amount:
        messages.warning(
            request,
            f"Ce code nécessite un panier minimum de {coupon.min_order_amount} MAD (panier actuel : {products_total} MAD)."
        )
        return redirect(request.META.get("HTTP_REFERER", "artheaory:cart"))

    request.session["coupon_code"] = coupon.code
    request.session.modified = True
    messages.success(request, f"Code promo « {coupon.code} » appliqué avec succès !")
    return redirect(request.META.get("HTTP_REFERER", "artheaory:cart"))


def remove_coupon(request):
    if request.method == "POST":
        request.session.pop("coupon_code", None)
        request.session.modified = True
        messages.info(request, "Le code promo a été retiré.")
    return redirect(request.META.get("HTTP_REFERER", "artheaory:cart"))


def update_cart(request):
    if request.method != "POST":
        return redirect("artheaory:cart")

    variant_id = request.POST.get("variant_id")
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    cart_session = request.session.get("cart", {})
    variant = ProductVariant.objects.filter(id=variant_id, is_active=True).first()
    if not variant:
        cart_session.pop(str(variant_id), None)
        request.session["cart"] = cart_session
        request.session.modified = True
        return redirect("artheaory:cart")

    variant_key = str(variant.id)
    if quantity <= 0:
        cart_session.pop(variant_key, None)
    else:
        quantity = min(quantity, variant.stock)
        if quantity > 0:
            cart_session[variant_key] = quantity
        else:
            cart_session.pop(variant_key, None)

    request.session["cart"] = cart_session
    request.session.modified = True
    return redirect("artheaory:cart")


def remove_from_cart(request):
    if request.method != "POST":
        return redirect("artheaory:cart")

    variant_id = request.POST.get("variant_id")
    cart_session = request.session.get("cart", {})
    cart_session.pop(str(variant_id), None)
    request.session["cart"] = cart_session
    request.session.modified = True
    messages.info(request, "Article retiré du panier.")
    return redirect("artheaory:cart")


def select_delivery_zone(request):
    if request.method != "POST":
        return redirect("artheaory:cart")

    zone_id = request.POST.get("delivery_zone_id")
    zone = get_object_or_404(DeliveryZone, id=zone_id, is_active=True)
    request.session["delivery_zone_id"] = zone.id
    request.session.modified = True
    return redirect(request.META.get("HTTP_REFERER", "artheaory:cart"))


def checkout(request):
    cart_items, products_total = build_cart(request)
    if not cart_items:
        messages.warning(request, "Votre panier est vide.")
        return redirect("artheaory:cart")

    delivery_context = get_delivery_context(request, products_total)
    delivery_zones = delivery_context["delivery_zones"]
    delivery_zone = delivery_context["selected_zone"]

    # If no delivery zone is selected yet, default to the first active zone
    if not delivery_zone and delivery_zones.exists():
        delivery_zone = delivery_zones.first()
        request.session["delivery_zone_id"] = delivery_zone.id
        request.session.modified = True
        delivery_context = get_delivery_context(request, products_total)

    delivery_fee = delivery_context["delivery_fee"]
    total = delivery_context["total"]
    discount_amount = delivery_context["discount_amount"]
    applied_coupon = delivery_context["applied_coupon"]
    form_data = {}

    if request.method == "GET":
        return render(
            request,
            "store/checkout.html",
            {
                "cart_items": cart_items,
                "products_total": products_total,
                "delivery_zones": delivery_zones,
                "delivery_zone": delivery_zone,
                "delivery_fee": delivery_fee,
                "discount_amount": discount_amount,
                "applied_coupon": applied_coupon,
                "total": total,
                "form_data": form_data,
            },
        )

    # Handle zone change from checkout form
    submitted_zone_id = request.POST.get("delivery_zone_id")
    if submitted_zone_id:
        submitted_zone = delivery_zones.filter(id=submitted_zone_id).first()
        if submitted_zone:
            delivery_zone = submitted_zone
            request.session["delivery_zone_id"] = delivery_zone.id
            request.session.modified = True
            delivery_context = get_delivery_context(request, products_total)
            delivery_fee = delivery_context["delivery_fee"]
            total = delivery_context["total"]
            discount_amount = delivery_context["discount_amount"]

    first_name = request.POST.get("first_name", "").strip()
    last_name = request.POST.get("last_name", "").strip()
    phone = request.POST.get("phone", "").strip()
    email = request.POST.get("email", "").strip()
    address = request.POST.get("address", "").strip()
    city = request.POST.get("city", "").strip()
    postal_code = request.POST.get("postal_code", "").strip()
    notes = request.POST.get("notes", "").strip()
    form_data = {
        "first_name": first_name,
        "last_name": last_name,
        "phone": phone,
        "email": email,
        "address": address,
        "city": city,
        "postal_code": postal_code,
        "notes": notes,
    }

    checkout_context = {
        "cart_items": cart_items,
        "products_total": products_total,
        "delivery_zones": delivery_zones,
        "delivery_zone": delivery_zone,
        "delivery_fee": delivery_fee,
        "discount_amount": discount_amount,
        "applied_coupon": applied_coupon,
        "total": total,
        "form_data": form_data,
    }

    current_lang = request.session.get("django_language", "fr")

    if not first_name or not last_name or not phone or not address:
        checkout_context["error"] = "يرجى ملء جميع الحقول الإلزامية (*)" if current_lang == "ar" else "Veuillez remplir tous les champs obligatoires (*)."
        return render(request, "store/checkout.html", checkout_context)

    # City validation:
    if delivery_zone and "casablanca" in delivery_zone.name.lower():
        if not city:
            city = "Casablanca"
            form_data["city"] = city
    else:
        # User selected 'Autre' or another zone: must explicitly provide their city name
        invalid_cities = ["autre", "autre ville", "autres", "أخرى", "مدينة أخرى", "اخرى"]
        if not city or city.strip().lower() in invalid_cities:
            if current_lang == "ar":
                checkout_context["error"] = "يرجى كتابة اسم مدينتك بالتفصيل لاحتساب مصاريف التوصيل."
            else:
                checkout_context["error"] = "Veuillez obligatoirement préciser le nom de votre ville pour calculer les frais de livraison."
            return render(request, "store/checkout.html", checkout_context)

    # Basic clean Moroccan phone check (at least 9 digits)
    cleaned_phone = "".join(ch for ch in phone if ch.isdigit() or ch == "+")
    if len(cleaned_phone) < 9:
        checkout_context["error"] = "يرجى إدخال رقم هاتف صحيح (مثال: 06 12 34 56 78)" if current_lang == "ar" else "Veuillez entrer un numéro de téléphone valide (ex: 06 12 34 56 78)."
        return render(request, "store/checkout.html", checkout_context)

    try:
        with transaction.atomic():
            locked_items = []
            for item in cart_items:
                variant = (
                    ProductVariant.objects.select_for_update()
                    .select_related("product")
                    .get(id=item["variant"].id, is_active=True)
                )
                if item["quantity"] > variant.stock:
                    raise ValueError(f"Stock insuffisant pour {variant.product.name} ({variant.size}).")
                locked_items.append((variant, item["quantity"], variant.product.price))

            customer = Customer.objects.create(
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                email=email or None,
            )
            customer_address = Address.objects.create(
                customer=customer,
                address=address,
                city=city,
                postal_code=postal_code,
            )
            order = Order.objects.create(
                customer=customer,
                address=customer_address,
                delivery_zone=delivery_zone,
                status=Order.Status.PENDING,
                payment_method=Order.PaymentMethod.CASH_ON_DELIVERY,
                payment_status=Order.PaymentStatus.UNPAID,
                delivery_fee=delivery_fee,
                coupon=applied_coupon,
                coupon_code=applied_coupon.code if applied_coupon else "",
                discount_amount=discount_amount,
                total=total,
                notes=notes,
            )

            for variant, quantity, unit_price in locked_items:
                OrderItem.objects.create(
                    order=order,
                    variant=variant,
                    quantity=quantity,
                    unit_price=unit_price,
                )
                ProductVariant.objects.filter(id=variant.id).update(stock=F("stock") - quantity)

    except ValueError as exc:
        checkout_context["error"] = str(exc)
        return render(request, "store/checkout.html", checkout_context)
    except ProductVariant.DoesNotExist:
        checkout_context["error"] = "Un article de votre panier n'est plus disponible."
        return render(request, "store/checkout.html", checkout_context)

    # Clean session
    request.session["cart"] = {}
    request.session.pop("delivery_zone_id", None)
    request.session.pop("coupon_code", None)
    request.session["last_order_id"] = order.id
    request.session.modified = True
    return redirect("artheaory:order_success", order_id=order.id)


def order_success(request, order_id):
    # Sans cette vérification, n'importe qui pouvait lire les commandes des autres
    # (nom, téléphone, adresse) en changeant le numéro dans l'URL.
    if request.session.get("last_order_id") != order_id:
        return redirect("artheaory:order_tracking")
    order = get_object_or_404(
        Order.objects.select_related("customer", "address", "delivery_zone", "coupon").prefetch_related(
            "items__variant__product"
        ),
        id=order_id,
    )
    return render(
        request,
        "store/order_success.html",
        {"order": order},
    )


def order_tracking(request):
    order_id = request.GET.get("order_id", "").strip()
    phone = request.GET.get("phone", "").strip()
    order = None
    error = None

    if order_id and phone:
        digits_phone = "".join(c for c in phone if c.isdigit())
        found_order = (
            Order.objects.select_related("customer", "address", "delivery_zone", "coupon")
            .prefetch_related("items__variant__product")
            .filter(id=order_id)
            .first()
        )
        if found_order:
            # On compare les 9 derniers chiffres (06... / +212 6...) et on exige un numéro
            # complet : auparavant une saisie sans chiffre ("abc") correspondait à toute commande.
            cust_phone_digits = "".join(c for c in found_order.customer.phone if c.isdigit())
            if len(digits_phone) >= 8 and digits_phone[-9:] == cust_phone_digits[-9:]:
                order = found_order
            else:
                error = "Le numéro de téléphone ne correspond pas à cette commande."
        else:
            error = f"Aucune commande trouvée avec le numéro #{order_id}."

    return render(
        request,
        "store/order_tracking.html",
        {
            "order": order,
            "order_id": order_id,
            "phone": phone,
            "error": error,
        },
    )


def wishlist(request):
    # Renders the wishlist page. Products are either passed or loaded via JS from localStorage.
    all_products = get_base_products().order_by("-created_at")
    return render(request, "store/wishlist.html", {"all_products": all_products})


def change_language(request, lang_code):
    if lang_code in ["fr", "ar"]:
        request.session["django_language"] = lang_code
        request.session.modified = True
    next_url = request.META.get("HTTP_REFERER") or "/"
    response = redirect(next_url)
    if lang_code in ["fr", "ar"]:
        response.set_cookie(settings.LANGUAGE_COOKIE_NAME, lang_code, max_age=365*24*60*60)
    return response
