(function () {
    "use strict";

    if (
        !document.getElementById("couponPanel")
        || !document.getElementById("checkoutCouponSummary")
        || typeof fetch !== "function"
    ) {
        return;
    }

    function showRequestError(message) {
        var couponPanel = document.getElementById("couponPanel");
        if (!couponPanel) {
            return;
        }
        var feedback = couponPanel.querySelector(".checkout-coupon-feedback");
        if (!feedback) {
            feedback = document.createElement("p");
            feedback.className = "checkout-coupon-feedback is-error";
            feedback.setAttribute("role", "status");
            feedback.setAttribute("aria-live", "polite");
            couponPanel.insertBefore(feedback, couponPanel.firstChild.nextSibling);
        }
        feedback.className = "checkout-coupon-feedback is-error";
        feedback.textContent = message;
    }

    document.addEventListener("submit", function (event) {
        var form = event.target;
        if (!form.matches(".checkout-coupon-form, .checkout-coupon-remove-form")) {
            return;
        }

        event.preventDefault();
        if (form.dataset.submitting === "true") {
            return;
        }

        form.dataset.submitting = "true";
        var button = form.querySelector('button[type="submit"]');
        var originalText = button ? button.textContent : "";
        var isRemove = form.classList.contains("checkout-coupon-remove-form");

        if (button) {
            button.disabled = true;
            button.textContent = isRemove ? "Removendo..." : "Aplicando...";
        }

        fetch(form.action, {
            method: "POST",
            body: new FormData(form),
            credentials: "same-origin",
            headers: {
                "X-Requested-With": "XMLHttpRequest",
                "Accept": "application/json"
            }
        })
            .then(function (response) {
                return response.json().then(function (data) {
                    if (!response.ok) {
                        throw new Error(data.message || "Não foi possível atualizar o cupom.");
                    }
                    return data;
                });
            })
            .then(function (data) {
                if (data.redirect) {
                    window.location.assign(data.redirect);
                    return;
                }

                if (!data.coupon_panel_html || !data.coupon_summary_html) {
                    throw new Error(data.message || "A resposta do servidor veio incompleta.");
                }

                var couponPanel = document.getElementById("couponPanel");
                var couponSummary = document.getElementById("checkoutCouponSummary");
                if (!couponPanel || !couponSummary) {
                    throw new Error("Não foi possível localizar o resumo atual do carrinho.");
                }

                couponPanel.innerHTML = data.coupon_panel_html;
                couponSummary.innerHTML = data.coupon_summary_html;

                if (!data.success && data.coupon_code) {
                    var codeInput = couponPanel.querySelector("#couponCode");
                    if (codeInput) {
                        codeInput.value = data.coupon_code;
                    }
                }
            })
            .catch(function (error) {
                showRequestError(error.message || "Não foi possível atualizar o cupom. Tente novamente.");
            })
            .finally(function () {
                if (button && button.isConnected) {
                    button.disabled = false;
                    button.textContent = originalText;
                }
                if (form.isConnected) {
                    delete form.dataset.submitting;
                }
            });
    });
})();
