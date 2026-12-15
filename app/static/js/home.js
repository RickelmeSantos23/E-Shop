// Interações da página inicial da E-Shop.
document.addEventListener('DOMContentLoaded', function () {
    var root = document.documentElement;
    var themeToggle = document.getElementById('themeToggle');
    var header = document.getElementById('siteHeader');

    function applyTheme(theme) {
        root.setAttribute('data-theme', theme);
        try {
            localStorage.setItem('eshop-theme', theme);
        } catch (error) {
            // A página continua funcionando mesmo sem armazenamento local.
        }
    }

    if (themeToggle) {
        themeToggle.addEventListener('click', function () {
            var current = root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
            applyTheme(current === 'dark' ? 'light' : 'dark');
        });
    }

    function updateHeader() {
        if (header) {
            header.classList.toggle('is-scrolled', window.scrollY > 8);
        }
    }

    window.addEventListener('scroll', updateHeader, { passive: true });
    updateHeader();

    // Menu para telas menores.
    var openButton = document.getElementById('navOpenButton');
    var closeButton = document.getElementById('navCloseButton');
    var mobileNav = document.getElementById('mobileNav');

    function setMobileNav(open) {
        if (!mobileNav) return;

        mobileNav.classList.toggle('is-hidden', !open);
        mobileNav.setAttribute('aria-hidden', open ? 'false' : 'true');
        document.body.classList.toggle('nav-open', open);

        if (openButton) {
            openButton.setAttribute('aria-expanded', open ? 'true' : 'false');
        }
    }

    if (openButton) {
        openButton.addEventListener('click', function () {
            setMobileNav(true);
        });
    }

    if (closeButton) {
        closeButton.addEventListener('click', function () {
            setMobileNav(false);
        });
    }

    document.querySelectorAll('.nav-close-link').forEach(function (link) {
        link.addEventListener('click', function () {
            setMobileNav(false);
        });
    });

    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') {
            setMobileNav(false);
        }
    });

    // Carrossel de três banners.
    var slides = Array.prototype.slice.call(document.querySelectorAll('[data-hero-slide]'));
    var dots = Array.prototype.slice.call(document.querySelectorAll('[data-hero-dot]'));
    var currentLabel = document.querySelector('[data-hero-current]');
    var heroShell = document.getElementById('heroShell');
    var currentSlide = 0;
    var slideTimer = null;
    var reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    function showSlide(index) {
        if (!slides.length) return;

        currentSlide = (index + slides.length) % slides.length;

        slides.forEach(function (slide, position) {
            var active = position === currentSlide;
            slide.classList.toggle('is-active', active);
            slide.setAttribute('aria-hidden', active ? 'false' : 'true');
        });

        dots.forEach(function (dot, position) {
            var active = position === currentSlide;
            dot.classList.toggle('is-active', active);
            dot.setAttribute('aria-pressed', active ? 'true' : 'false');
        });

        if (currentLabel) {
            currentLabel.textContent = String(currentSlide + 1).padStart(2, '0');
        }
    }

    function stopCarousel() {
        if (slideTimer) {
            window.clearInterval(slideTimer);
            slideTimer = null;
        }
    }

    function startCarousel() {
        stopCarousel();
        if (!reducedMotion && slides.length > 1 && !document.hidden) {
            slideTimer = window.setInterval(function () {
                showSlide(currentSlide + 1);
            }, 7000);
        }
    }

    dots.forEach(function (dot) {
        dot.addEventListener('click', function () {
            showSlide(Number(dot.getAttribute('data-hero-dot')) || 0);
            startCarousel();
        });
    });

    document.querySelectorAll('[data-hero-prev]').forEach(function (button) {
        button.addEventListener('click', function () {
            showSlide(currentSlide - 1);
            startCarousel();
        });
    });

    document.querySelectorAll('[data-hero-next]').forEach(function (button) {
        button.addEventListener('click', function () {
            showSlide(currentSlide + 1);
            startCarousel();
        });
    });

    if (heroShell) {
        heroShell.addEventListener('mouseenter', stopCarousel);
        heroShell.addEventListener('mouseleave', startCarousel);
    }

    document.addEventListener('visibilitychange', function () {
        if (document.hidden) {
            stopCarousel();
        } else {
            startCarousel();
        }
    });

    showSlide(0);
    startCarousel();

    // Animações de entrada ao rolar a página.
    var revealItems = document.querySelectorAll('[data-reveal]');
    if ('IntersectionObserver' in window) {
        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-visible');
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12 });

        revealItems.forEach(function (item) {
            observer.observe(item);
        });
    } else {
        revealItems.forEach(function (item) {
            item.classList.add('is-visible');
        });
    }

    // Pesquisa e filtros do catálogo carregado do banco de dados.
    var productCards = Array.prototype.slice.call(document.querySelectorAll('[data-product-card]'));
    var searchEmpty = document.getElementById('searchEmpty');
    var desktopForm = document.getElementById('productSearchForm');
    var mobileForm = document.getElementById('mobileSearchForm');
    var desktopInput = document.getElementById('productSearch');
    var mobileInput = document.getElementById('mobileProductSearch');
    var filterStatus = document.getElementById('catalogFilterStatus');
    var clearFiltersButton = document.getElementById('clearProductFilters');
    var categoryFilterLinks = Array.prototype.slice.call(document.querySelectorAll('[data-category-filter]'));
    var showAllLinks = Array.prototype.slice.call(document.querySelectorAll('[data-show-all]'));
    var offerFilterLinks = Array.prototype.slice.call(document.querySelectorAll('[data-offer-filter]'));
    var activeCategory = '';
    var offersOnly = false;

    function normalizeText(value) {
        return String(value || '')
            .toLocaleLowerCase('pt-BR')
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '')
            .trim();
    }

    // Permite abrir a vitrine já com busca, categoria ou ofertas selecionadas.
    var pageParams = new URLSearchParams(window.location.search);
    var initialSearch = pageParams.get('search') || '';
    var requestedCategory = normalizeText(pageParams.get('category') || '');

    if (desktopInput) desktopInput.value = initialSearch;
    if (mobileInput) mobileInput.value = initialSearch;

    if (requestedCategory && categoryFilterLinks.some(function (link) {
        return normalizeText(link.getAttribute('data-category-filter')) === requestedCategory;
    })) {
        activeCategory = requestedCategory;
    }

    offersOnly = pageParams.get('offers') === '1';

    function productLabel(count) {
        return count === 1 ? '1 produto' : count + ' produtos';
    }

    function updateFilterLinks(term) {
        categoryFilterLinks.forEach(function (link) {
            var selected = normalizeText(link.getAttribute('data-category-filter')) === activeCategory;
            link.classList.toggle('is-active', selected);
            if (link.hasAttribute('aria-current')) {
                link.removeAttribute('aria-current');
            }
            if (selected) {
                link.setAttribute('aria-current', 'true');
            }
        });

        showAllLinks.forEach(function (link) {
            var selected = !activeCategory && !offersOnly && !term;
            link.classList.toggle('is-active', selected);
            if (selected) {
                link.setAttribute('aria-current', 'true');
            } else {
                link.removeAttribute('aria-current');
            }
        });

        offerFilterLinks.forEach(function (link) {
            link.classList.toggle('is-active', offersOnly);
            if (offersOnly) {
                link.setAttribute('aria-current', 'true');
            } else {
                link.removeAttribute('aria-current');
            }
        });
    }

    function applyProductFilters() {
        var searchTerm = normalizeText(desktopInput ? desktopInput.value : '');
        var visible = 0;

        productCards.forEach(function (card) {
            var cardText = normalizeText(card.getAttribute('data-search-text'));
            var cardCategory = normalizeText(card.getAttribute('data-category'));
            var isOffer = card.getAttribute('data-offer') === 'true';
            var matchesSearch = !searchTerm || cardText.indexOf(searchTerm) !== -1;
            var matchesCategory = !activeCategory || cardCategory === activeCategory;
            var matchesOffer = !offersOnly || isOffer;
            var matches = matchesSearch && matchesCategory && matchesOffer;

            card.classList.toggle('is-hidden', !matches);
            if (matches) visible += 1;
        });

        if (searchEmpty) {
            searchEmpty.classList.toggle('is-hidden', visible !== 0 || productCards.length === 0);
        }

        if (filterStatus) {
            filterStatus.textContent = 'Exibindo ' + productLabel(visible) + ' de ' + productLabel(productCards.length);
        }

        var hasFilters = Boolean(searchTerm || activeCategory || offersOnly);
        if (clearFiltersButton) {
            clearFiltersButton.classList.toggle('is-hidden', !hasFilters);
        }

        updateFilterLinks(searchTerm);
    }

    function syncSearchInputs(value, sourceInput) {
        if (desktopInput && sourceInput !== desktopInput) desktopInput.value = value;
        if (mobileInput && sourceInput !== mobileInput) mobileInput.value = value;
    }

    function resetProductFilters() {
        activeCategory = '';
        offersOnly = false;
        if (desktopInput) desktopInput.value = '';
        if (mobileInput) mobileInput.value = '';

        var params = new URLSearchParams(window.location.search);
        params.delete('search');
        params.delete('category');
        params.delete('offers');
        var query = params.toString();
        window.history.replaceState(
            window.history.state,
            '',
            window.location.pathname + (query ? '?' + query : '') + window.location.hash
        );

        applyProductFilters();
    }

    if (desktopInput) {
        desktopInput.addEventListener('input', function () {
            syncSearchInputs(desktopInput.value, desktopInput);
            applyProductFilters();
        });
    }

    if (mobileInput) {
        mobileInput.addEventListener('input', function () {
            syncSearchInputs(mobileInput.value, mobileInput);
            applyProductFilters();
        });
    }

    [desktopForm, mobileForm].forEach(function (form) {
        if (form) {
            form.addEventListener('submit', function (event) {
                event.preventDefault();
                applyProductFilters();
                var productsSection = document.getElementById('produtos');
                if (productsSection) {
                    productsSection.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth' });
                }
            });
        }
    });

    categoryFilterLinks.forEach(function (link) {
        link.addEventListener('click', function () {
            activeCategory = normalizeText(link.getAttribute('data-category-filter'));
            offersOnly = false;
            applyProductFilters();
        });
    });

    offerFilterLinks.forEach(function (link) {
        link.addEventListener('click', function () {
            activeCategory = '';
            offersOnly = true;
            applyProductFilters();
        });
    });

    showAllLinks.forEach(function (link) {
        link.addEventListener('click', function () {
            resetProductFilters();
        });
    });

    if (clearFiltersButton) {
        clearFiltersButton.addEventListener('click', function () {
            resetProductFilters();
        });
    }

    applyProductFilters();

    // Mensagens de retorno das ações feitas no catálogo.
    var siteMessage = document.getElementById('siteMessage');
    var messageTimer = null;

    function showMessage(message) {
        if (!siteMessage) return;

        siteMessage.textContent = message;
        siteMessage.classList.add('is-visible');

        if (messageTimer) {
            window.clearTimeout(messageTimer);
        }

        messageTimer = window.setTimeout(function () {
            siteMessage.classList.remove('is-visible');
        }, 3200);
    }

    // Adiciona produtos pelo catálogo sem recarregar a página nem alterar a rolagem.
    document.querySelectorAll('.product-add-form').forEach(function (form) {
        form.addEventListener('submit', function (event) {
            event.preventDefault();

            var button = form.querySelector('button[type="submit"]');
            if (button && button.disabled) return;

            if (button) {
                button.disabled = true;
                button.setAttribute('aria-busy', 'true');
            }

            fetch(form.action, {
                method: 'POST',
                body: new FormData(form),
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'Accept': 'application/json'
                }
            })
                .then(function (response) {
                    return response.json().then(function (data) {
                        if (!response.ok) {
                            throw new Error(data.message || 'Não foi possível adicionar o produto.');
                        }
                        return data;
                    });
                })
                .then(function (data) {
                    var cartCount = document.getElementById('cartCount');
                    if (cartCount && typeof data.cart_count === 'number') {
                        cartCount.textContent = String(data.cart_count);
                    }
                    showMessage(data.message || 'Produto adicionado ao carrinho.');
                })
                .catch(function () {
                    showMessage('Não foi possível adicionar o produto. Tente novamente.');
                })
                .finally(function () {
                    if (button) {
                        button.disabled = false;
                        button.removeAttribute('aria-busy');
                    }
                });
        });
    });

    var newsletterForm = document.getElementById('newsletterForm');
    if (newsletterForm) {
        newsletterForm.addEventListener('submit', function (event) {
            event.preventDefault();
            showMessage('A inscrição da newsletter ainda será conectada.');
        });
    }
});
