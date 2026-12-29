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

    if (window.EShopTheme) {
        window.EShopTheme.init();
    } else if (themeToggle && themeToggle.dataset.themeEnhanced !== '1') {
        themeToggle.addEventListener('click', function () {
            var current = root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
            var next = current === 'dark' ? 'light' : 'dark';
            applyTheme(next);
            themeToggle.setAttribute('aria-label', next === 'dark' ? 'Ativar tema claro' : 'Ativar tema escuro');
            themeToggle.setAttribute('aria-pressed', next === 'dark' ? 'true' : 'false');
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

        var wasOpen = mobileNav.getAttribute('aria-hidden') === 'false';
        mobileNav.classList.toggle('is-hidden', !open);
        mobileNav.setAttribute('aria-hidden', open ? 'false' : 'true');
        document.body.classList.toggle('nav-open', open);

        if (openButton) {
            openButton.setAttribute('aria-expanded', open ? 'true' : 'false');
        }

        if (open && closeButton) {
            closeButton.focus();
        } else if (!open && wasOpen && openButton) {
            openButton.focus();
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
            return;
        }

        if (event.key !== 'Tab' || !mobileNav || mobileNav.getAttribute('aria-hidden') !== 'false') {
            return;
        }

        var focusable = mobileNav.querySelectorAll(
            'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled])'
        );
        if (!focusable.length) return;
        var first = focusable[0];
        var last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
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
    var homeTopLinks = document.querySelectorAll('[data-home-top], [data-footer-home]');
    var mainNavHomeLink = document.querySelector('.main-nav .nav-link[data-home-top]');
    var isHomeNavActive = false;
    var activateHomeNav = null;

    homeTopLinks.forEach(function (homeTopLink) {
        homeTopLink.addEventListener('click', function (event) {
            if (
                homeTopLink.origin !== window.location.origin ||
                homeTopLink.pathname !== window.location.pathname
            ) {
                return;
            }

            event.preventDefault();
            if (typeof activateHomeNav === 'function') {
                activateHomeNav();
            }
            window.scrollTo({
                top: 0,
                behavior: reducedMotion ? 'auto' : 'smooth'
            });
        });
    });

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
    var productGrid = document.getElementById('productGrid');
    var searchEmpty = document.getElementById('searchEmpty');
    var desktopForm = document.getElementById('productSearchForm');
    var mobileForm = document.getElementById('mobileSearchForm');
    var desktopInput = document.getElementById('productSearch');
    var mobileInput = document.getElementById('mobileProductSearch');
    var filterStatus = document.getElementById('catalogFilterStatus');
    var clearFiltersButton = document.getElementById('clearProductFilters');
    var filterControls = document.getElementById('catalogFilterControls');
    var filterUrl = filterControls ? filterControls.getAttribute('data-filter-url') : '';
    var minPriceInput = document.getElementById('catalogMinPrice');
    var maxPriceInput = document.getElementById('catalogMaxPrice');
    var minPriceRange = document.getElementById('catalogMinPriceRange');
    var maxPriceRange = document.getElementById('catalogMaxPriceRange');
    var priceRangeMax = filterControls
        ? Math.max(Number(filterControls.getAttribute('data-price-max')) || 1, 1)
        : 1;
    var inStockInput = document.getElementById('catalogInStock');
    var sortInput = document.getElementById('catalogSort');
    var activeFilterChips = document.getElementById('activeCatalogFilters');
    var catalogSidebar = document.getElementById('catalogFilterSidebar');
    var mobileFilterOpen = document.getElementById('mobileFilterOpen');
    var mobileFilterClose = document.getElementById('mobileFilterClose');
    var mobileFilterDone = document.getElementById('mobileFilterDone');
    var catalogFilterBackdrop = document.getElementById('catalogFilterBackdrop');
    var categoryFilterLinks = Array.prototype.slice.call(document.querySelectorAll('[data-category-filter]'));
    var featuredFilterLinks = Array.prototype.slice.call(document.querySelectorAll('[data-featured-filter]'));
    var showAllLinks = Array.prototype.slice.call(document.querySelectorAll('[data-show-all]'));
    var offerFilterLinks = Array.prototype.slice.call(document.querySelectorAll('[data-offer-filter]'));
    var activeCategory = '';
    var offersOnly = false;
    var featuredOnly = false;
    var filterRequestId = 0;
    var filterDebounce = null;
    var isFilterDrawerOpen = false;

    function normalizeText(value) {
        return String(value || '')
            .toLocaleLowerCase('pt-BR')
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '')
            .trim();
    }

    function updatePriceRangeValueText(range, value, isMinimum) {
        if (!range) return;
        var noLimit = isMinimum ? value === 0 : value >= priceRangeMax;
        range.setAttribute(
            'aria-valuetext',
            noLimit
                ? (isMinimum ? 'Sem preço mínimo' : 'Sem preço máximo')
                : new Intl.NumberFormat('pt-BR', {
                    style: 'currency',
                    currency: 'BRL',
                    maximumFractionDigits: 0
                }).format(value)
        );
    }

    function syncPriceRangesFromFields() {
        if (minPriceRange && minPriceInput) {
            var minimum = Number(minPriceInput.value);
            var minimumValue = minPriceInput.value && Number.isFinite(minimum)
                ? Math.max(0, Math.min(Math.floor(minimum), priceRangeMax))
                : 0;
            minPriceRange.value = String(minimumValue);
            updatePriceRangeValueText(minPriceRange, minimumValue, true);
        }
        if (maxPriceRange && maxPriceInput) {
            var maximum = Number(maxPriceInput.value);
            var maximumValue = maxPriceInput.value && Number.isFinite(maximum)
                ? Math.max(0, Math.min(Math.ceil(maximum), priceRangeMax))
                : priceRangeMax;
            maxPriceRange.value = String(maximumValue);
            updatePriceRangeValueText(maxPriceRange, maximumValue, false);
        }
    }

    function syncPriceFieldsFromRanges(changedRange) {
        if (!minPriceRange || !maxPriceRange || !minPriceInput || !maxPriceInput) return;

        var minimum = Number(minPriceRange.value);
        var maximum = Number(maxPriceRange.value);
        if (changedRange === minPriceRange && minimum > maximum) {
            maximum = minimum;
            maxPriceRange.value = String(maximum);
        } else if (changedRange === maxPriceRange && maximum < minimum) {
            minimum = maximum;
            minPriceRange.value = String(minimum);
        }

        minPriceInput.value = minimum > 0 ? String(minimum) : '';
        maxPriceInput.value = maximum < priceRangeMax ? String(maximum) : '';
        updatePriceRangeValueText(minPriceRange, minimum, true);
        updatePriceRangeValueText(maxPriceRange, maximum, false);
    }

    // Permite abrir a vitrine já com busca, categoria ou ofertas selecionadas.
    var pageParams = new URLSearchParams(window.location.search);
    var initialSearch = pageParams.get('search') || '';
    var requestedCategory = normalizeText(pageParams.get('category') || '');

    if (desktopInput) desktopInput.value = initialSearch;
    if (mobileInput) mobileInput.value = initialSearch;
    if (minPriceInput) minPriceInput.value = pageParams.get('min_price') || '';
    if (maxPriceInput) maxPriceInput.value = pageParams.get('max_price') || '';
    if (inStockInput) inStockInput.checked = pageParams.get('in_stock') === '1';
    if (sortInput && ['recommended', 'price_asc', 'price_desc', 'name_asc'].indexOf(pageParams.get('sort')) !== -1) {
        sortInput.value = pageParams.get('sort');
    }
    syncPriceRangesFromFields();

    if (requestedCategory && categoryFilterLinks.some(function (link) {
        return normalizeText(link.getAttribute('data-category-filter')) === requestedCategory;
    })) {
        activeCategory = requestedCategory;
    }

    offersOnly = pageParams.get('offers') === '1';
    featuredOnly = pageParams.get('featured') === '1';

    function productLabel(count) {
        return count === 1 ? '1 produto' : count + ' produtos';
    }

    function renderActiveFilterChips() {
        if (!activeFilterChips) return;

        var chips = [];
        var searchValue = desktopInput ? desktopInput.value.trim() : '';
        var minimum = minPriceInput ? minPriceInput.value.trim() : '';
        var maximum = maxPriceInput ? maxPriceInput.value.trim() : '';
        var sortLabels = {
            price_asc: 'Menor preço',
            price_desc: 'Maior preço',
            name_asc: 'Nome (A–Z)'
        };

        if (searchValue) {
            chips.push({ key: 'search', label: 'Busca: ' + searchValue });
        }
        if (activeCategory) {
            var categoryLabel = activeCategory;
            categoryFilterLinks.some(function (link) {
                if (normalizeText(link.getAttribute('data-category-filter')) !== activeCategory) return false;
                categoryLabel = link.getAttribute('data-category-name') || link.textContent.trim();
                return true;
            });
            chips.push({ key: 'category', label: 'Categoria: ' + categoryLabel });
        }
        if (offersOnly) {
            chips.push({ key: 'offers', label: 'Ofertas' });
        }
        if (featuredOnly) {
            chips.push({ key: 'featured', label: 'Destaques' });
        }
        if (minimum || maximum) {
            var priceLabel = minimum && maximum
                ? 'Preço: R$ ' + minimum + ' a R$ ' + maximum
                : minimum
                    ? 'A partir de R$ ' + minimum
                    : 'Até R$ ' + maximum;
            chips.push({ key: 'price', label: priceLabel });
        }
        if (inStockInput && inStockInput.checked) {
            chips.push({ key: 'in_stock', label: 'Disponível em estoque' });
        }
        if (sortInput && sortInput.value !== 'recommended' && sortLabels[sortInput.value]) {
            chips.push({ key: 'sort', label: sortLabels[sortInput.value] });
        }

        activeFilterChips.textContent = '';
        chips.forEach(function (chipData) {
            var chip = document.createElement('button');
            chip.type = 'button';
            chip.className = 'catalog-filter-chip';
            chip.setAttribute('data-remove-filter', chipData.key);
            chip.setAttribute('aria-label', 'Remover filtro: ' + chipData.label);
            chip.textContent = chipData.label;
            activeFilterChips.appendChild(chip);
        });
        activeFilterChips.hidden = chips.length === 0;
    }

    function updateFilterLinks(term) {
        if (isHomeNavActive) {
            if (typeof activateHomeNav === 'function') {
                activateHomeNav();
            }
            return;
        }
        var sortValue = sortInput ? sortInput.value : 'recommended';
        var hasSpecificFilters = Boolean(
            (minPriceInput && minPriceInput.value) ||
            (maxPriceInput && maxPriceInput.value) ||
            (inStockInput && inStockInput.checked) ||
            (sortValue && sortValue !== 'recommended')
        );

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
            var selected = !activeCategory && !offersOnly && !featuredOnly && !term && !hasSpecificFilters;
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

        featuredFilterLinks.forEach(function (link) {
            link.classList.toggle('is-active', featuredOnly);
            if (featuredOnly) {
                link.setAttribute('aria-current', 'true');
            } else {
                link.removeAttribute('aria-current');
            }
        });

        renderActiveFilterChips();
        if (typeof syncNavPill === 'function') {
            syncNavPill(false);
        }
    }

    function isMobileFilterViewport() {
        return window.matchMedia
            ? window.matchMedia('(max-width: 760px)').matches
            : window.innerWidth <= 760;
    }

    function setSidebarInert(inert) {
        if (!catalogSidebar) return;
        if ('inert' in catalogSidebar) {
            catalogSidebar.inert = inert;
        } else if (inert) {
            catalogSidebar.setAttribute('inert', '');
        } else {
            catalogSidebar.removeAttribute('inert');
        }
    }

    function setFilterDrawer(open, restoreFocus) {
        if (!catalogSidebar) return;

        if (!isMobileFilterViewport()) {
            isFilterDrawerOpen = false;
            catalogSidebar.classList.remove('is-open');
            catalogSidebar.removeAttribute('aria-hidden');
            catalogSidebar.removeAttribute('role');
            catalogSidebar.removeAttribute('aria-modal');
            setSidebarInert(false);
            if (catalogFilterBackdrop) catalogFilterBackdrop.hidden = true;
            if (mobileFilterOpen) mobileFilterOpen.setAttribute('aria-expanded', 'false');
            document.body.classList.remove('catalog-filter-open');
            return;
        }

        isFilterDrawerOpen = open;
        catalogSidebar.classList.toggle('is-open', open);
        catalogSidebar.setAttribute('aria-hidden', open ? 'false' : 'true');
        if (open) {
            catalogSidebar.setAttribute('role', 'dialog');
            catalogSidebar.setAttribute('aria-modal', 'true');
        } else {
            catalogSidebar.removeAttribute('role');
            catalogSidebar.removeAttribute('aria-modal');
        }
        setSidebarInert(!open);
        if (catalogFilterBackdrop) catalogFilterBackdrop.hidden = !open;
        if (mobileFilterOpen) mobileFilterOpen.setAttribute('aria-expanded', open ? 'true' : 'false');
        document.body.classList.toggle('catalog-filter-open', open);

        if (open && mobileFilterClose) {
            window.setTimeout(function () {
                if (isFilterDrawerOpen) mobileFilterClose.focus();
            }, 0);
        } else if (!open && restoreFocus && mobileFilterOpen) {
            mobileFilterOpen.focus();
        }
    }

    function updateCatalogUrl(searchValue, minPrice, maxPrice, inStock, sort) {
        var params = new URLSearchParams(window.location.search);
        ['search', 'category', 'offers', 'featured', 'min_price', 'max_price', 'in_stock', 'sort'].forEach(function (key) {
            params.delete(key);
        });
        if (searchValue) params.set('search', searchValue);
        if (activeCategory) params.set('category', activeCategory);
        if (offersOnly) params.set('offers', '1');
        if (featuredOnly) params.set('featured', '1');
        if (minPrice) params.set('min_price', minPrice);
        if (maxPrice) params.set('max_price', maxPrice);
        if (inStock) params.set('in_stock', '1');
        if (sort && sort !== 'recommended') params.set('sort', sort);

        var query = params.toString();
        window.history.replaceState(
            window.history.state,
            '',
            window.location.pathname + (query ? '?' + query : '') + window.location.hash
        );
    }

    var catalogResults = document.querySelector('.catalog-results');
    var lockedResultsMinHeight = 0;

    function lockCatalogHeight() {
        if (!catalogResults) return;
        var currentHeight = catalogResults.offsetHeight;
        if (currentHeight > lockedResultsMinHeight) {
            lockedResultsMinHeight = currentHeight;
            catalogResults.style.minHeight = lockedResultsMinHeight + 'px';
        }
    }

    function releaseCatalogHeight() {
        lockedResultsMinHeight = 0;
        if (catalogResults) {
            catalogResults.style.minHeight = '';
        }
    }

    function applyProductFilters(options) {
        var opts = options || {};
        var isLiveSearch = Boolean(opts.liveSearch);
        isHomeNavActive = false;
        if (mainNavHomeLink) {
            mainNavHomeLink.classList.remove('is-active');
            mainNavHomeLink.removeAttribute('aria-current');
        }
        var searchValue = desktopInput ? desktopInput.value.trim() : '';
        var searchTerm = normalizeText(searchValue);
        var minPrice = minPriceInput ? minPriceInput.value.trim() : '';
        var maxPrice = maxPriceInput ? maxPriceInput.value.trim() : '';
        var inStock = Boolean(inStockInput && inStockInput.checked);
        var sort = sortInput ? sortInput.value : 'recommended';

        if (minPrice && maxPrice && Number(minPrice) > Number(maxPrice)) {
            filterRequestId += 1;
            if (filterStatus) {
                filterStatus.textContent = 'O preço mínimo não pode ser maior que o preço máximo.';
                filterStatus.classList.add('is-error');
            }
            if (clearFiltersButton) {
                clearFiltersButton.classList.toggle(
                    'is-hidden',
                    !(searchTerm || activeCategory || offersOnly || featuredOnly || minPrice || maxPrice || inStock || sort !== 'recommended')
                );
            }
            updateFilterLinks(searchTerm);
            return;
        }

        if (isLiveSearch) {
            lockCatalogHeight();
        }

        updateCatalogUrl(searchValue, minPrice, maxPrice, inStock, sort);
        updateFilterLinks(searchTerm);
        if (clearFiltersButton) {
            clearFiltersButton.classList.toggle(
                'is-hidden',
                !(searchTerm || activeCategory || offersOnly || featuredOnly || minPrice || maxPrice || inStock || sort !== 'recommended')
            );
        }
        if (filterStatus) {
            filterStatus.classList.remove('is-error');
            filterStatus.textContent = 'Filtrando catálogo...';
        }

        if (!filterUrl) {
            if (filterStatus) {
                filterStatus.textContent = 'Não foi possível aplicar os filtros do catálogo.';
                filterStatus.classList.add('is-error');
            }
            return;
        }

        var skeletonGrid = document.getElementById('catalogSkeletonGrid');
        var reducedMotionActive = Boolean(
            window.matchMedia &&
            window.matchMedia('(prefers-reduced-motion: reduce)').matches
        );

        function ensureSkeletonCards() {
            if (!skeletonGrid || skeletonGrid.children.length > 0) return;
            var cardCount = Math.min(6, Math.max(3, productCards.length));
            for (var i = 0; i < cardCount; i += 1) {
                var card = document.createElement('div');
                card.className = 'skeleton-card';
                card.innerHTML =
                    '<div class="skeleton-block skeleton-media"></div>' +
                    '<div class="skeleton-body">' +
                        '<div class="skeleton-block skeleton-kicker"></div>' +
                        '<div class="skeleton-block skeleton-title"></div>' +
                        '<div class="skeleton-block skeleton-line"></div>' +
                        '<div class="skeleton-block skeleton-line skeleton-line-short"></div>' +
                        '<div class="skeleton-block skeleton-price"></div>' +
                        '<div class="skeleton-block skeleton-button"></div>' +
                    '</div>';
                skeletonGrid.appendChild(card);
            }
        }

        function setCatalogLoading(loading) {
            if (isLiveSearch) {
                // Na busca ao digitar, não esconde o grid para não colapsar altura nem puxar a rolagem.
                if (productGrid) {
                    if (loading) {
                        productGrid.setAttribute('aria-busy', 'true');
                    } else {
                        productGrid.removeAttribute('aria-busy');
                    }
                }
                return;
            }
            if (loading && catalogResults && productGrid && !lockedResultsMinHeight) {
                var currentHeight = productGrid.offsetHeight;
                if (currentHeight > 0) {
                    catalogResults.style.minHeight = currentHeight + 'px';
                }
            }
            if (productGrid) {
                productGrid.classList.toggle('is-loading', loading);
                if (loading) {
                    productGrid.setAttribute('aria-busy', 'true');
                } else {
                    productGrid.removeAttribute('aria-busy');
                }
            }
            if (skeletonGrid) {
                if (loading) ensureSkeletonCards();
                skeletonGrid.hidden = !loading;
            }
            if (!loading && catalogResults && !lockedResultsMinHeight) {
                catalogResults.style.minHeight = '';
            }
        }

        var requestId = ++filterRequestId;
        var params = new URLSearchParams();
        if (searchValue) params.set('search', searchValue);
        if (activeCategory) params.set('category', activeCategory);
        if (offersOnly) params.set('offers', '1');
        if (featuredOnly) params.set('featured', '1');
        if (minPrice) params.set('min_price', minPrice);
        if (maxPrice) params.set('max_price', maxPrice);
        if (inStock) params.set('in_stock', '1');
        if (sort) params.set('sort', sort);

        setCatalogLoading(true);

        fetch(filterUrl + '?' + params.toString(), {
            headers: { 'Accept': 'application/json' }
        })
            .then(function (response) {
                return response.json().then(function (data) {
                    if (!response.ok) {
                        throw new Error(data.error || 'Não foi possível aplicar os filtros.');
                    }
                    return data;
                });
            })
            .then(function (data) {
                if (requestId !== filterRequestId) return;

                var cardsById = {};
                var matchedIds = {};
                var visibleCards = [];
                productCards.forEach(function (card) {
                    card.classList.remove('is-revealed');
                    cardsById[card.getAttribute('data-product-id')] = card;
                });

                (data.product_ids || []).forEach(function (productId) {
                    var card = cardsById[String(productId)];
                    if (!card) return;
                    matchedIds[String(productId)] = true;
                    card.classList.remove('is-hidden');
                    if (!reducedMotionActive && !isLiveSearch) {
                        card.classList.add('is-revealed');
                    }
                    visibleCards.push(card);
                });

                var desiredOrder = visibleCards.slice();
                productCards.forEach(function (card) {
                    var productId = card.getAttribute('data-product-id');
                    if (!matchedIds[productId]) {
                        card.classList.add('is-hidden');
                        desiredOrder.push(card);
                    }
                });

                var currentOrder = Array.prototype.slice.call(productGrid.children);
                var orderChanged = desiredOrder.length !== currentOrder.length || desiredOrder.some(function (card, index) {
                    return currentOrder[index] !== card;
                });
                if (orderChanged) {
                    desiredOrder.forEach(function (card) {
                        productGrid.appendChild(card);
                    });
                }

                setCatalogLoading(false);

                var visible = visibleCards.length;
                if (searchEmpty) {
                    searchEmpty.classList.toggle('is-hidden', visible !== 0 || productCards.length === 0);
                }
                if (filterStatus) {
                    filterStatus.textContent = 'Exibindo ' + productLabel(visible) + ' de ' + productLabel(productCards.length);
                }
            })
            .catch(function (error) {
                if (requestId !== filterRequestId) return;
                setCatalogLoading(false);
                if (filterStatus) {
                    filterStatus.textContent = error.message || 'Não foi possível aplicar os filtros. Tente novamente.';
                    filterStatus.classList.add('is-error');
                }
            });
    }

    function syncSearchInputs(value, sourceInput) {
        if (desktopInput && sourceInput !== desktopInput) desktopInput.value = value;
        if (mobileInput && sourceInput !== mobileInput) mobileInput.value = value;
    }

    function resetProductFilters() {
        activeCategory = '';
        offersOnly = false;
        featuredOnly = false;
        if (desktopInput) desktopInput.value = '';
        if (mobileInput) mobileInput.value = '';
        if (minPriceInput) minPriceInput.value = '';
        if (maxPriceInput) maxPriceInput.value = '';
        syncPriceRangesFromFields();
        if (inStockInput) inStockInput.checked = false;
        if (sortInput) sortInput.value = 'recommended';

        applyProductFilters();
    }

    if (mobileFilterOpen) {
        mobileFilterOpen.addEventListener('click', function () {
            setFilterDrawer(true, false);
        });
    }
    [mobileFilterClose, mobileFilterDone].forEach(function (button) {
        if (button) {
            button.addEventListener('click', function () {
                setFilterDrawer(false, true);
            });
        }
    });
    if (catalogFilterBackdrop) {
        catalogFilterBackdrop.addEventListener('click', function () {
            setFilterDrawer(false, true);
        });
    }
    window.addEventListener('resize', function () {
        setFilterDrawer(false, false);
    });
    document.addEventListener('keydown', function (event) {
        if (!isFilterDrawerOpen) return;
        if (event.key === 'Escape') {
            setFilterDrawer(false, true);
            return;
        }
        if (event.key !== 'Tab' || !catalogSidebar) return;

        var focusable = catalogSidebar.querySelectorAll(
            'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled])'
        );
        if (!focusable.length) return;
        var first = focusable[0];
        var last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    });
    setFilterDrawer(false, false);

    [desktopInput, mobileInput].forEach(function (input) {
        if (!input) return;
        input.addEventListener('focus', function () {
            lockCatalogHeight();
        });
        input.addEventListener('blur', function () {
            releaseCatalogHeight();
        });
        input.addEventListener('input', function () {
            lockCatalogHeight();
            syncSearchInputs(input.value, input);
            window.clearTimeout(filterDebounce);
            filterDebounce = window.setTimeout(function () {
                applyProductFilters({ liveSearch: true });
            }, 180);
        });
    });

    [desktopForm, mobileForm].forEach(function (form) {
        if (form) {
            form.addEventListener('submit', function (event) {
                event.preventDefault();
                window.clearTimeout(filterDebounce);
                releaseCatalogHeight();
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
            featuredOnly = false;
            applyProductFilters();
        });
    });

    [minPriceInput, maxPriceInput].forEach(function (input) {
        if (input) {
            input.addEventListener('input', function () {
                syncPriceRangesFromFields();
                window.clearTimeout(filterDebounce);
                filterDebounce = window.setTimeout(applyProductFilters, 120);
            });
        }
    });
    [minPriceRange, maxPriceRange].forEach(function (range) {
        if (range) {
            range.addEventListener('input', function () {
                syncPriceFieldsFromRanges(range);
                window.clearTimeout(filterDebounce);
                filterDebounce = window.setTimeout(applyProductFilters, 120);
            });
        }
    });
    [inStockInput, sortInput].forEach(function (input) {
        if (input) {
            input.addEventListener('change', function () {
                window.clearTimeout(filterDebounce);
                filterDebounce = window.setTimeout(applyProductFilters, 120);
            });
        }
    });

    offerFilterLinks.forEach(function (link) {
        link.addEventListener('click', function () {
            activeCategory = '';
            offersOnly = true;
            featuredOnly = false;
            applyProductFilters();
        });
    });

    featuredFilterLinks.forEach(function (link) {
        link.addEventListener('click', function () {
            activeCategory = '';
            offersOnly = false;
            featuredOnly = true;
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

    if (activeFilterChips) {
        activeFilterChips.addEventListener('click', function (event) {
            var chip = event.target.closest('[data-remove-filter]');
            if (!chip) return;

            var filter = chip.getAttribute('data-remove-filter');
            if (filter === 'search') {
                if (desktopInput) desktopInput.value = '';
                if (mobileInput) mobileInput.value = '';
            } else if (filter === 'category') {
                activeCategory = '';
            } else if (filter === 'offers') {
                offersOnly = false;
            } else if (filter === 'featured') {
                featuredOnly = false;
            } else if (filter === 'price') {
                if (minPriceInput) minPriceInput.value = '';
                if (maxPriceInput) maxPriceInput.value = '';
                syncPriceRangesFromFields();
            } else if (filter === 'in_stock' && inStockInput) {
                inStockInput.checked = false;
            } else if (filter === 'sort' && sortInput) {
                sortInput.value = 'recommended';
            }
            applyProductFilters();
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

    // ===== Liquid Pill Nav (.main-nav .nav-inner) =====
    var navInner = document.querySelector('.main-nav .nav-inner');
    var navLinks = navInner ? Array.prototype.slice.call(navInner.querySelectorAll('.nav-link')) : [];
    var navPill = null;
    var syncNavPill = null;

    activateHomeNav = function () {
        isHomeNavActive = true;
        if (!navInner || !mainNavHomeLink) return;
        navLinks.forEach(function (link) {
            var isHome = link === mainNavHomeLink;
            link.classList.toggle('is-active', isHome);
            link.classList.remove('is-pill-preview');
            if (isHome) {
                link.setAttribute('aria-current', 'true');
            } else {
                link.removeAttribute('aria-current');
            }
        });
        if (typeof syncNavPill === 'function') {
            syncNavPill();
        }
    };

    if (navInner && navInner.querySelector('.nav-link.is-active')) {
        navInner.classList.add('has-liquid-pill');
        navPill = document.createElement('span');
        navPill.className = 'nav-pill-indicator';
        navPill.setAttribute('aria-hidden', 'true');
        navInner.insertBefore(navPill, navInner.firstChild);

        function placePillOnLink(target) {
            if (!target || !navPill) return;
            var left = target.offsetLeft;
            var width = target.offsetWidth;
            if (!width) return;

            navPill.style.width = width + 'px';
            navPill.style.transform = 'translate3d(' + left + 'px, 0, 0)';
            navPill.classList.add('is-ready');
        }

        function clearPreview() {
            navLinks.forEach(function (link) {
                link.classList.remove('is-pill-preview');
            });
        }

        syncNavPill = function () {
            clearPreview();
            var activeLink = navInner.querySelector('.nav-link.is-active');
            if (!activeLink) {
                navPill.classList.remove('is-ready');
                return;
            }
            placePillOnLink(activeLink);
        };

        navLinks.forEach(function (link) {
            link.addEventListener('mouseenter', function () {
                if (isMobileFilterViewport()) return;
                clearPreview();
                if (!link.classList.contains('is-active')) {
                    link.classList.add('is-pill-preview');
                }
                placePillOnLink(link);
            });
            link.addEventListener('focus', function () {
                clearPreview();
                if (!link.classList.contains('is-active')) {
                    link.classList.add('is-pill-preview');
                }
                placePillOnLink(link);
            });
            link.addEventListener('blur', function () {
                syncNavPill();
            });
        });

        navInner.addEventListener('mouseleave', function () {
            syncNavPill();
        });

        window.addEventListener('resize', function () {
            syncNavPill();
        }, { passive: true });

        if (document.fonts && document.fonts.ready) {
            document.fonts.ready.then(function () {
                syncNavPill();
            });
        }
        syncNavPill();
    }

    // ===== Filtros recolhíveis no desktop (Collapse / Expand) =====
    var catalogLayout = document.querySelector('.catalog-layout');
    var desktopFilterToggle = document.getElementById('desktopFilterToggle');
    var FILTER_COLLAPSE_KEY = 'eshop-filters-collapsed';

    function applyDesktopFilterCollapsed(collapsed) {
        if (!catalogLayout || !desktopFilterToggle) return;
        catalogLayout.classList.toggle('is-filters-collapsed', collapsed);
        desktopFilterToggle.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
        var labelSpan = desktopFilterToggle.querySelector('span');
        if (labelSpan) {
            labelSpan.textContent = collapsed ? 'Expandir filtros' : 'Recolher filtros';
        }
    }

    if (catalogLayout && desktopFilterToggle) {
        var initialCollapsed = false;
        try {
            initialCollapsed = localStorage.getItem(FILTER_COLLAPSE_KEY) === '1';
        } catch (error) {
            initialCollapsed = false;
        }
        applyDesktopFilterCollapsed(initialCollapsed);

        desktopFilterToggle.addEventListener('click', function () {
            var nextCollapsed = !catalogLayout.classList.contains('is-filters-collapsed');
            applyDesktopFilterCollapsed(nextCollapsed);
            try {
                localStorage.setItem(FILTER_COLLAPSE_KEY, nextCollapsed ? '1' : '0');
            } catch (error) {
                // O recolhimento continua funcionando sem armazenamento local.
            }
        });
    }

    // ===== Acordeões acessíveis dentro do painel de filtros =====
    document.querySelectorAll('.catalog-filter-accordion-toggle').forEach(function (button) {
        var targetId = button.getAttribute('aria-controls');
        var panel = targetId ? document.getElementById(targetId) : null;
        if (!panel) return;

        button.addEventListener('click', function () {
            var isExpanded = button.getAttribute('aria-expanded') === 'true';
            button.setAttribute('aria-expanded', isExpanded ? 'false' : 'true');
            panel.hidden = isExpanded;
        });
    });

    // ===== Cartão contextual flutuante sólido para categorias no sidebar =====
    var finePointerQuery = window.matchMedia
        ? window.matchMedia('(hover: hover) and (pointer: fine)')
        : null;
    var sidebarFilterLinks = Array.prototype.slice.call(
        document.querySelectorAll('#catalogCategoryPanel a[data-category-name]')
    );
    var hoverCard = null;

    if (sidebarFilterLinks.length) {
        hoverCard = document.createElement('div');
        hoverCard.className = 'filter-hover-card';
        hoverCard.setAttribute('aria-hidden', 'true');
        hoverCard.innerHTML = '<strong></strong><p></p><span></span>';
        document.body.appendChild(hoverCard);

        var cardTitle = hoverCard.querySelector('strong');
        var cardDesc = hoverCard.querySelector('p');
        var cardCount = hoverCard.querySelector('span');

        function hideHoverCard() {
            hoverCard.classList.remove('is-visible');
        }

        function showHoverCard(link) {
            if (isMobileFilterViewport() || (finePointerQuery && !finePointerQuery.matches)) {
                return;
            }
            var rect = link.getBoundingClientRect();
            var name = link.getAttribute('data-category-name') || '';
            var desc = link.getAttribute('data-category-description') || '';
            var count = link.getAttribute('data-category-count') || '0';
            cardTitle.textContent = name;
            cardDesc.textContent = desc;
            cardCount.textContent = count + (count === '1' ? ' produto disponível' : ' produtos disponíveis');

            hoverCard.classList.add('is-visible');
            var cardRect = hoverCard.getBoundingClientRect();
            var left = rect.right + 12;
            if (left + cardRect.width > window.innerWidth - 12) {
                left = Math.max(12, rect.left - cardRect.width - 12);
            }
            var top = Math.min(
                window.innerHeight - cardRect.height - 12,
                Math.max(12, rect.top + (rect.height / 2) - (cardRect.height / 2))
            );
            hoverCard.style.left = left + 'px';
            hoverCard.style.top = top + 'px';
        }

        sidebarFilterLinks.forEach(function (link) {
            link.addEventListener('mouseenter', function () { showHoverCard(link); });
            link.addEventListener('mouseleave', hideHoverCard);
            link.addEventListener('focus', function () { showHoverCard(link); });
            link.addEventListener('blur', hideHoverCard);
        });
        window.addEventListener('scroll', hideHoverCard, { passive: true });
        if (catalogSidebar) {
            catalogSidebar.addEventListener('scroll', hideHoverCard, { passive: true });
        }
    }
});
