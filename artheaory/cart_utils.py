from decimal import Decimal

from .models import Coupon, DeliveryZone, ProductVariant


def parse_cart_quantities(cart_session):
    cleaned = {}
    for key, raw_qty in (cart_session or {}).items():
        try:
            quantity = int(raw_qty)
        except (TypeError, ValueError):
            continue
        if quantity > 0:
            cleaned[str(key)] = quantity
    return cleaned


def cart_quantity_total(cart_session):
    return sum(parse_cart_quantities(cart_session).values())


def build_cart(request):
    cart_session = parse_cart_quantities(request.session.get("cart", {}))
    cart_items = []
    products_total = Decimal("0.00")
    cleaned = {}

    if not cart_session:
        request.session["cart"] = {}
        return cart_items, products_total

    variant_ids = [int(variant_id) for variant_id in cart_session if variant_id.isdigit()]
    variants = (
        ProductVariant.objects.filter(id__in=variant_ids, is_active=True, product__is_active=True)
        .select_related("product")
    )
    variants_map = {str(variant.id): variant for variant in variants}

    for variant_id, quantity in cart_session.items():
        variant = variants_map.get(str(variant_id))
        if not variant:
            continue

        quantity = min(quantity, variant.stock)
        if quantity <= 0:
            continue

        subtotal = variant.product.price * quantity
        products_total += subtotal
        cleaned[str(variant.id)] = quantity
        cart_items.append(
            {
                "variant": variant,
                "quantity": quantity,
                "subtotal": subtotal,
            }
        )

    if cleaned != request.session.get("cart"):
        request.session["cart"] = cleaned
        request.session.modified = True

    return cart_items, products_total


def get_coupon_context(request, products_total):
    coupon_code = request.session.get("coupon_code")
    coupon = None
    discount_amount = Decimal("0.00")

    if coupon_code and products_total > Decimal("0.00"):
        coupon = Coupon.objects.filter(code__iexact=coupon_code, is_active=True).first()
        if coupon:
            if products_total >= coupon.min_order_amount:
                discount_amount = coupon.calculate_discount(products_total)
            else:
                # Coupon active but min amount not reached
                pass
        else:
            request.session.pop("coupon_code", None)
            request.session.modified = True

    return {
        "applied_coupon": coupon,
        "discount_amount": discount_amount,
        "subtotal_after_discount": max(products_total - discount_amount, Decimal("0.00")),
    }


def get_delivery_context(request, products_total):
    delivery_zones = DeliveryZone.objects.filter(is_active=True)
    selected_zone = None
    delivery_zone_id = request.session.get("delivery_zone_id")

    if delivery_zone_id:
        selected_zone = delivery_zones.filter(id=delivery_zone_id).first()

    delivery_fee = Decimal("0.00")
    amount_needed_for_free_shipping = None
    free_shipping_percent = 0
    is_free_shipping = False

    if selected_zone:
        delivery_fee = selected_zone.price
        threshold = selected_zone.free_delivery_threshold
        if threshold is not None:
            if products_total >= threshold:
                delivery_fee = Decimal("0.00")
                is_free_shipping = True
                amount_needed_for_free_shipping = Decimal("0.00")
                free_shipping_percent = 100
            else:
                amount_needed_for_free_shipping = threshold - products_total
                if threshold > 0:
                    free_shipping_percent = min(int((products_total / threshold) * 100), 99)

    coupon_ctx = get_coupon_context(request, products_total)
    discount_amount = coupon_ctx["discount_amount"]
    subtotal_after_discount = coupon_ctx["subtotal_after_discount"]

    final_total = subtotal_after_discount + delivery_fee if (products_total > 0 or delivery_fee > 0) else Decimal("0.00")

    return {
        "delivery_zones": delivery_zones,
        "selected_zone": selected_zone,
        "delivery_fee": delivery_fee,
        "total": final_total,
        "is_free_shipping": is_free_shipping,
        "amount_needed_for_free_shipping": amount_needed_for_free_shipping,
        "free_shipping_percent": free_shipping_percent,
        **coupon_ctx,
    }
