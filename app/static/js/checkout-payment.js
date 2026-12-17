(function () {
    "use strict";

    var form = document.getElementById("checkoutPaymentForm");
    var feedback = document.getElementById("checkoutPaymentFeedback");
    var summary = document.getElementById("checkoutCouponSummary");
    var completeOrderButton = document.getElementById("checkoutCompleteOrderButton");
    var addressForm = document.getElementById("checkoutAddressForm");

    if (!form || !feedback || !summary || typeof fetch !== "function") {
        return;
    }

    var button = form.querySelector('button[type="submit"]');

    function selectOption(selectedId) {
        form.querySelectorAll(".checkout-payment-option").forEach(function (label) {
            var input = label.querySelector('input[name="payment_method"]');
            var selected = input && input.value === selectedId;
            if (input) {
                input.checked = Boolean(selected);
            }
            label.classList.toggle("is-selected", Boolean(selected));
        });
    }

    function showFeedback(message, isError) {
        feedback.textContent = message;
        feedback.hidden = false;
        feedback.className = "checkout-payment-feedback" + (isError ? " is-error" : "");
    }

    form.addEventListener("change", function (event) {
        var input = event.target;
        if (input && input.name === "payment_method") {
            selectOption(input.value);
        }
    });

    form.addEventListener("submit", function (event) {
        event.preventDefault();
        if (form.dataset.submitting === "true") {
            return;
        }

        var selectedOption = form.querySelector('input[name="payment_method"]:checked');
        if (!selectedOption) {
            showFeedback("Selecione uma opção demonstrativa.", true);
            return;
        }

        var previousSelection = form.dataset.selectedPayment || "";
        var originalText = button ? button.textContent.trim() : "";
        form.dataset.submitting = "true";
        if (button) {
            button.disabled = true;
            button.textContent = "Salvando opção...";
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
                    if (data.redirect) {
                        return data;
                    }
                    if (!response.ok || !data.success) {
                        throw new Error(data.message || "Não foi possível salvar a opção demonstrativa.");
                    }
                    return data;
                });
            })
            .then(function (data) {
                if (data.redirect) {
                    window.location.assign(data.redirect);
                    return;
                }
                if (!data.coupon_summary_html || !data.selected_payment_id) {
                    throw new Error(data.message || "A resposta do servidor veio incompleta.");
                }

                summary.innerHTML = data.coupon_summary_html;
                form.dataset.selectedPayment = data.selected_payment_id;
                selectOption(data.selected_payment_id);
                if (completeOrderButton) {
                    completeOrderButton.disabled =
                        form.dataset.paymentEnabled !== "true" ||
                        (addressForm && addressForm.dataset.addressDirty === "true");
                }
                showFeedback(data.message, false);
            })
            .catch(function (error) {
                selectOption(previousSelection);
                showFeedback(
                    error.message || "Não foi possível salvar a opção demonstrativa. Tente novamente.",
                    true
                );
            })
            .finally(function () {
                if (button) {
                    button.disabled = false;
                    button.textContent = originalText || "Confirmar opção demonstrativa";
                }
                delete form.dataset.submitting;
            });
    });
})();
