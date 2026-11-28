/**
 * Ar-theory - Main Application Script
 * Gère le tiroir mobile, la recherche, la wishlist locale,
 * les variantes produit, le sélecteur bilingue et la barre d'achat sticky.
 */

function changeQuantity(button, change) {
    const form = button.closest("form");
    if (!form) return;
    const input = form.querySelector(".quantity-input");
    if (!input) return;
    let quantity = parseInt(input.value, 10) || 1;
    const min = parseInt(input.min, 10) || 1;
    const max = parseInt(input.max, 10) || 99;
    quantity = Math.min(max, Math.max(min, quantity + change));
    input.value = quantity;
    form.submit();
}

// ==========================================================================
// Gestion de la Wishlist (Favoris dans localStorage)
// ==========================================================================
const WISHLIST_KEY = "artheaory_wishlist_v1";

function getWishlist() {
    try {
        const data = localStorage.getItem(WISHLIST_KEY);
        return data ? JSON.parse(data) : [];
    } catch (e) {
        return [];
    }
}

function saveWishlist(items) {
    try {
        localStorage.setItem(WISHLIST_KEY, JSON.stringify(items));
    } catch (e) {}
    updateWishlistBadges();
}

function updateWishlistBadges() {
    const items = getWishlist();
    const count = items.length;
    document.querySelectorAll("[data-wishlist-count]").forEach(badge => {
        badge.textContent = count;
        badge.style.display = count > 0 ? "inline-flex" : "none";
    });

    // Mettre à jour les boutons cœurs sur la page actuelle
    document.querySelectorAll("[data-wishlist-toggle]").forEach(btn => {
        const id = String(btn.dataset.id);
        const isActive = items.some(item => String(item.id) === id);
        btn.classList.toggle("active", isActive);
    });
}

function toggleWishlistItem(itemData) {
    let items = getWishlist();
    const id = String(itemData.id);
    const existingIndex = items.findIndex(item => String(item.id) === id);

    if (existingIndex >= 0) {
        items.splice(existingIndex, 1);
        showToast("Article retiré de vos favoris", "info");
    } else {
        items.push({
            id: itemData.id,
            name: itemData.name,
            price: itemData.price,
            url: itemData.url,
            image: itemData.image || ""
        });
        showToast("Article ajouté à vos favoris ❤️", "success");
    }
    saveWishlist(items);
}

function renderWishlistPage() {
    const grid = document.getElementById("wishlistGrid");
    const emptyEl = document.getElementById("wishlistEmpty");
    if (!grid || !emptyEl) return;

    const items = getWishlist();
    if (items.length === 0) {
        grid.innerHTML = "";
        emptyEl.style.display = "block";
        return;
    }

    emptyEl.style.display = "none";
    grid.innerHTML = items.map(item => `
        <article class="product-card">
            <div class="product-media-wrap">
                <a href="${item.url}" class="product-media">
                    ${item.image ? `<img src="${item.image}" alt="${item.name}">` : `<div class="no-image"><span>Artheaory</span></div>`}
                </a>
                <button type="button" class="card-wishlist-btn active"
                        data-wishlist-toggle
                        data-id="${item.id}"
                        data-name="${item.name}"
                        data-price="${item.price}"
                        data-url="${item.url}"
                        data-image="${item.image}"
                        aria-label="Retirer des favoris">
                    <svg class="heart-icon" width="18" height="18" viewBox="0 0 24 24" fill="#e11d48" stroke="#e11d48" stroke-width="2">
                        <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path>
                    </svg>
                </button>
            </div>
            <div class="product-info">
                <a href="${item.url}">
                    <h3 class="product-name">${item.name}</h3>
                    <p class="product-price">${item.price} MAD</p>
                </a>
            </div>
        </article>
    `).join("");

    // Pas besoin de rattacher d'écouteurs ici : l'écouteur global délégué
    // sur document.body (voir plus bas) gère déjà tous les clics sur les
    // boutons [data-wishlist-toggle], y compris ceux générés dynamiquement ici.
}

function showToast(message, type = "info") {
    let container = document.getElementById("toast-container");
    if (!container) {
        container = document.createElement("div");
        container.id = "toast-container";
        container.className = "toast-container";
        document.body.appendChild(container);
    }
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <span class="toast-text">${message}</span>
        <button type="button" class="toast-close" onclick="this.parentElement.remove()">✕</button>
    `;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transform = "translateX(20px)";
        toast.style.transition = "all 0.3s ease";
        setTimeout(() => toast.remove(), 300);
    }, 3800);
}

// ==========================================================================
// Initialisation principale au chargement du DOM
// ==========================================================================
document.addEventListener("DOMContentLoaded", () => {
    // 1. Initialisation Wishlist
    updateWishlistBadges();
    renderWishlistPage();

    document.body.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-wishlist-toggle]");
        if (btn) {
            e.preventDefault();
            e.stopPropagation();
            toggleWishlistItem(btn.dataset);
            // Si on est sur la page favoris, on rafraîchit la grille pour
            // que la carte retirée disparaisse immédiatement.
            if (document.getElementById("wishlistGrid")) {
                renderWishlistPage();
            }
        }
    });

    // 2. Recherche
    const searchToggle = document.querySelector("[data-search-toggle]");
    const searchPanel = document.querySelector("[data-search-panel]");
    const searchClose = document.querySelector("[data-search-close]");

    searchToggle?.addEventListener("click", () => {
        searchPanel?.classList.toggle("open");
        const input = searchPanel?.querySelector("input");
        if (searchPanel?.classList.contains("open")) input?.focus();
    });

    searchClose?.addEventListener("click", () => {
        searchPanel?.classList.remove("open");
    });

    // 3. Tiroir Navigation Mobile (Off-Canvas Drawer)
    const menuToggle = document.querySelector("[data-menu-toggle]");
    const mobileDrawer = document.querySelector("[data-mobile-drawer]");
    const drawerBackdrop = document.querySelector("[data-drawer-backdrop]");
    const drawerClose = document.querySelector("[data-drawer-close]");

    function openDrawer() {
        mobileDrawer?.classList.add("open");
        drawerBackdrop?.classList.add("open");
        document.body.style.overflow = "hidden";
    }

    function closeDrawer() {
        mobileDrawer?.classList.remove("open");
        drawerBackdrop?.classList.remove("open");
        document.body.style.overflow = "";
    }

    menuToggle?.addEventListener("click", openDrawer);
    drawerClose?.addEventListener("click", closeDrawer);
    drawerBackdrop?.addEventListener("click", closeDrawer);

    // 4. Modales (Guide des Tailles)
    document.querySelectorAll("[data-open-modal]").forEach(trigger => {
        trigger.addEventListener("click", () => {
            const modalId = trigger.dataset.openModal;
            const modal = document.getElementById(modalId);
            if (modal) {
                modal.classList.add("open");
                document.body.style.overflow = "hidden";
            }
        });
    });

    document.querySelectorAll("[data-modal]").forEach(modal => {
        modal.addEventListener("click", (e) => {
            if (e.target === modal || e.target.closest("[data-close-modal]")) {
                modal.classList.remove("open");
                document.body.style.overflow = "";
            }
        });
    });

    // 5. Fermeture avec touche Echap (Escape)
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            closeDrawer();
            searchPanel?.classList.remove("open");
            document.querySelectorAll("[data-modal].open").forEach(m => m.classList.remove("open"));
            document.body.style.overflow = "";
        }
    });

    // 6. Auto-dismiss des messages Django au bout de 4s
    document.querySelectorAll(".toast-container .toast").forEach(t => {
        setTimeout(() => {
            t.style.opacity = "0";
            t.style.transform = "translateX(20px)";
            t.style.transition = "all 0.3s ease";
            setTimeout(() => t.remove(), 300);
        }, 4000);
    });

    // ==========================================================================
    // Gestion Fiche Produit (Variantes, Stock et Tailles)
    // ==========================================================================
    const variantForm = document.querySelector("[data-variant-form]");
    if (variantForm) {
        const dataEl = document.getElementById("variants-data");
        const variants = dataEl ? JSON.parse(dataEl.textContent) : [];
        const colorButtons = [...variantForm.querySelectorAll("[data-color]")];
        const sizeButtons = [...variantForm.querySelectorAll("[data-size]")];
        const variantInput = variantForm.querySelector("[name='variant_id']");
        const submitBtn = variantForm.querySelector("#btnAddToCart") || variantForm.querySelector("[type='submit']");
        const buyNowBtn = variantForm.querySelector("#btnBuyNow");
        const stockHint = variantForm.querySelector("[data-stock-hint]");
        const qtyInput = variantForm.querySelector("#productQty") || variantForm.querySelector("[name='quantity']");
        const selectedColorText = variantForm.querySelector("[data-selected-color]");

        let selectedColor = colorButtons.find(btn => btn.classList.contains("active"))?.dataset.color
            || colorButtons[0]?.dataset.color;
        let selectedSize = null;

        function availableSizes(color) {
            return variants.filter(item => item.color === color);
        }

        function refreshVariants() {
            if (selectedColorText) {
                selectedColorText.textContent = selectedColor;
            }

            sizeButtons.forEach(btn => {
                const match = variants.find(item => item.color === selectedColor && item.size === btn.dataset.size);
                const isAvailable = match && match.stock > 0;
                btn.disabled = !isAvailable;
                btn.classList.toggle("active", selectedSize === btn.dataset.size && isAvailable);
            });

            const match = variants.find(
                item => item.color === selectedColor && item.size === selectedSize && item.stock > 0
            );

            if (match) {
                variantInput.value = match.id;
                if (submitBtn) submitBtn.disabled = false;
                if (buyNowBtn) buyNowBtn.disabled = false;

                if (qtyInput) {
                    qtyInput.max = match.stock;
                    if (parseInt(qtyInput.value, 10) > match.stock) qtyInput.value = match.stock;
                }

                if (stockHint) {
                    if (match.stock <= 3) {
                        stockHint.textContent = `⚡ Plus que ${match.stock} article${match.stock > 1 ? 's' : ''} disponible${match.stock > 1 ? 's' : ''} en taille ${selectedSize} !`;
                        stockHint.style.color = "#b45309";
                    } else {
                        stockHint.textContent = `✓ En stock (${match.stock} pièces disponibles en taille ${selectedSize})`;
                        stockHint.style.color = "#027a48";
                    }
                }
            } else {
                variantInput.value = "";
                if (submitBtn) submitBtn.disabled = true;
                if (buyNowBtn) buyNowBtn.disabled = true;

                if (stockHint) {
                    stockHint.textContent = "Veuillez choisir une taille disponible pour commander";
                    stockHint.style.color = "#666";
                }
            }
        }

        colorButtons.forEach(btn => {
            btn.addEventListener("click", () => {
                selectedColor = btn.dataset.color;
                colorButtons.forEach(item => item.classList.toggle("active", item === btn));
                const firstAvailable = availableSizes(selectedColor).find(item => item.stock > 0);
                selectedSize = firstAvailable ? firstAvailable.size : null;
                refreshVariants();
            });
        });

        sizeButtons.forEach(btn => {
            btn.addEventListener("click", () => {
                if (btn.disabled) return;
                selectedSize = btn.dataset.size;
                refreshVariants();
            });
        });

        // Présélection au chargement
        const firstInStock = availableSizes(selectedColor).find(item => item.stock > 0);
        selectedSize = firstInStock ? firstInStock.size : null;
        refreshVariants();

        // 7. Barre d'achat flottante sur mobile
        const stickyBuyBar = document.getElementById("stickyBuyBar");
        if (stickyBuyBar && submitBtn) {
            if ("IntersectionObserver" in window) {
                const observer = new IntersectionObserver((entries) => {
                    entries.forEach(entry => {
                        // Visible quand le bouton principal est hors de vue
                        if (!entry.isIntersecting) {
                            stickyBuyBar.classList.add("visible");
                        } else {
                            stickyBuyBar.classList.remove("visible");
                        }
                    });
                }, { threshold: 0.1 });
                observer.observe(submitBtn);
            } else {
                window.addEventListener("scroll", () => {
                    const rect = submitBtn.getBoundingClientRect();
                    if (rect.bottom < 0) {
                        stickyBuyBar.classList.add("visible");
                    } else {
                        stickyBuyBar.classList.remove("visible");
                    }
                });
            }
        }
    }

    // ==========================================================================
    // Gestion Dynamique Zone de Livraison & Saisie de la Ville (Casablanca vs Autre)
    // ==========================================================================
    const checkoutZoneSelect = document.getElementById("checkout_zone_select");
    const cityInput = document.getElementById("id_city");
    const cityLabelText = document.getElementById("city_label_text");
    const cityHint = document.getElementById("city_hint");
    const shippingZoneName = document.getElementById("shippingZoneName");
    const shippingRowFee = document.getElementById("shippingRowFee");
    const checkoutTotalsBox = document.getElementById("checkoutTotalsBox");
    const checkoutFinalTotal = document.getElementById("checkoutFinalTotal");
    const submitOrderBtnText = document.getElementById("submitOrderBtnText");

    if (checkoutZoneSelect && cityInput) {
        const isRtl = document.documentElement.dir === "rtl" || document.documentElement.classList.contains("rtl");

        function handleZoneChange() {
            const selectedOpt = checkoutZoneSelect.options[checkoutZoneSelect.selectedIndex];
            if (!selectedOpt) return;

            const price = parseFloat(selectedOpt.dataset.price) || 0;
            const zoneName = (selectedOpt.dataset.name || selectedOpt.textContent || "").trim();
            const isCasa = zoneName.toLowerCase().includes("casablanca");

            if (isCasa) {
                cityInput.value = "Casablanca";
                cityInput.placeholder = isRtl ? "الدار البيضاء" : "Casablanca";
                if (cityLabelText) {
                    cityLabelText.textContent = isRtl ? "مدينة التوصيل" : "Ville de livraison";
                }
                if (cityHint) cityHint.style.display = "none";
            } else {
                // Autre ville : l'utilisateur doit obligatoirement écrire sa ville
                if (cityInput.value.toLowerCase() === "casablanca" || cityInput.value === "الدار البيضاء") {
                    cityInput.value = "";
                }
                cityInput.placeholder = isRtl ? "اكتب اسم مدينتك (مثال: الرباط، مراكش، طنجة، فاس...)" : "Écrivez votre ville (ex: Rabat, Marrakech, Tanger...)";
                if (cityLabelText) {
                    cityLabelText.textContent = isRtl ? "حدد اسم مدينتك بالتفصيل" : "Précisez votre ville";
                }
                if (cityHint) cityHint.style.display = "block";
                cityInput.focus();
            }

            // Mise à jour visuelle des montants en direct
            if (shippingZoneName) {
                shippingZoneName.textContent = isCasa ? (isRtl ? "الدار البيضاء" : "Casablanca") : (isRtl ? "باقي المدن" : "Autre ville");
            }
            if (shippingRowFee) {
                shippingRowFee.textContent = price.toFixed(2) + " MAD";
            }

            if (checkoutTotalsBox) {
                const subtotal = parseFloat(checkoutTotalsBox.dataset.subtotal) || 0;
                const discount = parseFloat(checkoutTotalsBox.dataset.discount) || 0;
                const finalTotal = Math.max(0, subtotal - discount + price).toFixed(2);
                if (checkoutFinalTotal) {
                    checkoutFinalTotal.textContent = finalTotal + " MAD";
                }
                if (submitOrderBtnText) {
                    const btnLabel = isRtl ? "تأكيد الطلب الآن" : "Confirmer ma commande";
                    submitOrderBtnText.textContent = `${btnLabel} (${finalTotal} MAD)`;
                }
            }
        }

        checkoutZoneSelect.addEventListener("change", handleZoneChange);
    }
});