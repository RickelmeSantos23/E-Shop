(function () {
    "use strict";

    var contents = document.getElementById("cartContents");
    var feedback = document.getElementById("cartUpdateFeedback");

    if (!contents || !feedback || typeof fetch !== "function") {
        return;
    }

    var updateTimer = null;
    var activeRequest = null;
    var requestVersion = 0;

    function showFeedback(message, category) {
        feedback.textContent = message;
        feedback.className = "cart-update-feedback is-" + (category || "success");
        feedback.hidden = false;
    }

    function cancelPendingRequest() {
        requestVersion += 1;
        if (activeRequest) {
            activeRequest.abort();
            activeRequest = null;
        }
    }

    function updateCartCount(count) {
        document.querySelectorAll("[data-cart-count]").forEach(function (element) {
            element.textContent = String(count);
        });
    }

    function updateQuantity(form) {
        var input = form.elements.namedItem("quantity");
        if (!input || !input.value.trim()) {
            showFeedback("Informe uma quantidade válida.", "error");
            return;
        }

        cancelPendingRequest();
        var version = requestVersion;
        var controller = new AbortController();
        activeRequest = controller;
        var restoreFocus = document.activeElement === input;
        var inputId = input.id;

        fetch(form.action, {
            method: "POST",
            body: new FormData(form),
            credentials: "same-origin",
            signal: controller.signal,
            headers: {
                "X-Requested-With": "XMLHttpRequest",
                "Accept": "application/json"
            }
        })
            .then(function (response) {
                return response.json().then(function (data) {
                    if (!response.ok || !data.success) {
                        throw new Error(data.message || "Não foi possível atualizar a quantidade.");
                    }
                    return data;
                });
            })
            .then(function (data) {
                if (version !== requestVersion) {
                    return;
                }
                if (!data.cart_content_html || typeof data.cart_count !== "number") {
                    throw new Error("A resposta do carrinho veio incompleta.");
                }

                contents.innerHTML = data.cart_content_html;
                updateCartCount(data.cart_count);
                showFeedback(data.message, data.category);

                if (restoreFocus && inputId) {
                    var updatedInput = document.getElementById(inputId);
                    if (updatedInput) {
                        updatedInput.focus();
                    }
                }
            })
            .catch(function (error) {
                if (version === requestVersion && error.name !== "AbortError") {
                    showFeedback(error.message || "Não foi possível atualizar o carrinho. Tente novamente.", "error");
                }
            })
            .finally(function () {
                if (version === requestVersion) {
                    activeRequest = null;
                }
            });
    }

    function scheduleUpdate(form, delay) {
        window.clearTimeout(updateTimer);
        cancelPendingRequest();
        updateTimer = window.setTimeout(function () {
            updateQuantity(form);
        }, delay);
    }

    document.addEventListener("input", function (event) {
        var input = event.target;
        if (input.matches('.cart-quantity-form input[name="quantity"]')) {
            scheduleUpdate(input.form, 400);
        }
    });

    document.addEventListener("change", function (event) {
        var input = event.target;
        if (input.matches('.cart-quantity-form input[name="quantity"]')) {
            window.clearTimeout(updateTimer);
            updateQuantity(input.form);
        }
    });

    document.addEventListener("submit", function (event) {
        var form = event.target;
        if (form.matches(".cart-quantity-form")) {
            event.preventDefault();
            window.clearTimeout(updateTimer);
            updateQuantity(form);
        }
    });
})();
