// Alternância animada de tema (eclipse em porcelana) compartilhada pela E-Shop.
// 100% cores sólidas (sem degradês) e respeito estrito a prefers-reduced-motion.
(function () {
    'use strict';

    var STORAGE_KEY = 'eshop-theme';
    var SWITCH_DURATION_MS = 520;
    var maskCounter = 0;

    function prefersReducedMotion() {
        return Boolean(
            window.matchMedia &&
            window.matchMedia('(prefers-reduced-motion: reduce)').matches
        );
    }

    function getCurrentTheme() {
        return document.documentElement.getAttribute('data-theme') === 'dark'
            ? 'dark'
            : 'light';
    }

    function saveTheme(theme) {
        try {
            localStorage.setItem(STORAGE_KEY, theme);
        } catch (error) {
            // A página continua funcionando mesmo sem armazenamento local.
        }
    }

    function syncButtonAccessibility(button, theme) {
        if (!button) return;
        var isDark = theme === 'dark';
        var label = isDark ? 'Ativar tema claro' : 'Ativar tema escuro';
        button.setAttribute('aria-label', label);
        button.setAttribute('title', label);
        button.setAttribute('aria-pressed', isDark ? 'true' : 'false');
    }

    function buildEclipseMarkup() {
        var maskId = 'eshopEclipseMask' + maskCounter++;
        return (
            '<svg class="eclipse-svg" viewBox="0 0 32 32" aria-hidden="true" focusable="false">' +
                '<defs>' +
                    '<mask id="' + maskId + '">' +
                        '<rect x="0" y="0" width="32" height="32" fill="#FFFFFF" />' +
                        '<circle class="eclipse-cut" cx="20.5" cy="11.5" r="6.8" fill="#000000" />' +
                    '</mask>' +
                '</defs>' +
                '<g class="eclipse-stars">' +
                    '<path d="M23.5 6.2 24.1 7.6 25.5 8.2 24.1 8.8 23.5 10.2 22.9 8.8 21.5 8.2 22.9 7.6Z" />' +
                    '<circle class="eclipse-star-dot eclipse-star-a" cx="9.2" cy="8.8" r="1.05" />' +
                    '<circle class="eclipse-star-dot eclipse-star-b" cx="25.2" cy="16.4" r="0.9" />' +
                '</g>' +
                '<g class="eclipse-rays">' +
                    '<line x1="16" y1="4.4" x2="16" y2="7" />' +
                    '<line x1="16" y1="25" x2="16" y2="27.6" />' +
                    '<line x1="4.4" y1="16" x2="7" y2="16" />' +
                    '<line x1="25" y1="16" x2="27.6" y2="16" />' +
                    '<line x1="7.8" y1="7.8" x2="9.7" y2="9.7" />' +
                    '<line x1="22.3" y1="22.3" x2="24.2" y2="24.2" />' +
                    '<line x1="24.2" y1="7.8" x2="22.3" y2="9.7" />' +
                    '<line x1="9.7" y1="22.3" x2="7.8" y2="24.2" />' +
                '</g>' +
                '<circle class="eclipse-disc" cx="16" cy="16" r="6.2" mask="url(#' + maskId + ')" />' +
                '<g class="eclipse-clouds">' +
                    '<rect class="eclipse-cloud eclipse-cloud-back" x="15.5" y="19.6" width="11.5" height="4.4" rx="2.2" />' +
                    '<rect class="eclipse-cloud eclipse-cloud-front" x="5.5" y="21.4" width="13.5" height="4.8" rx="2.4" />' +
                '</g>' +
            '</svg>'
        );
    }

    function clearTransitionClasses(button) {
        button.classList.remove('is-switching-dark', 'is-switching-light');
    }

    function triggerTransition(button, nextTheme) {
        if (!button || prefersReducedMotion()) {
            clearTransitionClasses(button);
            return;
        }

        if (button._themeTimer) {
            window.clearTimeout(button._themeTimer);
        }

        clearTransitionClasses(button);
        // Força reflow para permitir reiniciar a sequência em cliques rápidos.
        void button.offsetWidth;
        button.classList.add(
            nextTheme === 'dark' ? 'is-switching-dark' : 'is-switching-light'
        );

        button._themeTimer = window.setTimeout(function () {
            clearTransitionClasses(button);
            button._themeTimer = null;
        }, SWITCH_DURATION_MS);
    }

    function applyTheme(theme, options) {
        var normalized = theme === 'dark' ? 'dark' : 'light';
        var opts = options || {};
        document.documentElement.setAttribute('data-theme', normalized);
        saveTheme(normalized);

        var button = opts.button || document.getElementById('themeToggle');
        if (button) {
            syncButtonAccessibility(button, normalized);
            if (opts.animate) {
                triggerTransition(button, normalized);
            }
        }
    }

    function enhanceButton(button) {
        if (!button || button.dataset.themeEnhanced === '1') {
            return;
        }

        button.dataset.themeEnhanced = '1';
        button.classList.add('theme-toggle-eclipse');
        button.innerHTML = buildEclipseMarkup();
        syncButtonAccessibility(button, getCurrentTheme());

        button.addEventListener('click', function () {
            var nextTheme = getCurrentTheme() === 'dark' ? 'light' : 'dark';
            applyTheme(nextTheme, { button: button, animate: true });
        });
    }

    function init() {
        var button = document.getElementById('themeToggle');
        if (button) {
            enhanceButton(button);
        }
    }

    window.EShopTheme = {
        apply: applyTheme,
        init: init,
        getCurrent: getCurrentTheme,
    };

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
