(function () {
    "use strict";

    var addressForm = document.getElementById("checkoutAddressForm");
    var shippingForm = document.querySelector(".checkout-shipping-form");
    var feedback = document.getElementById("checkoutShippingFeedback");
    var summary = document.getElementById("checkoutCouponSummary");
    var completeOrderButton = document.getElementById("checkoutCompleteOrderButton");

    if (!addressForm || !shippingForm || !feedback || !summary || typeof fetch !== "function") {
        return;
    }

    function clearFieldErrors() {
        addressForm.querySelectorAll(".checkout-client-field-error").forEach(function (node) {
            node.remove();
        });
        addressForm.querySelectorAll('[aria-invalid="true"]').forEach(function (field) {
            field.removeAttribute("aria-invalid");
        });
    }

    function showFeedback(message, type) {
        feedback.hidden = false;
        var feedbackClass = "checkout-shipping-confirmed";
        if (type === "error" || type === "pending") {
            feedbackClass += " is-" + type;
        }
        feedback.className = feedbackClass;
        feedback.textContent = message;
    }

    function clearStaleFeedback() {
        feedback.hidden = true;
        feedback.replaceChildren();
        feedback.className = "checkout-shipping-confirmed";
    }

    function renderFieldErrors(errors) {
        clearFieldErrors();
        Object.keys(errors || {}).forEach(function (fieldName) {
            var field = addressForm.elements.namedItem(fieldName);
            if (!field || typeof field.closest !== "function") {
                return;
            }

            field.setAttribute("aria-invalid", "true");
            var wrapper = field.closest(".checkout-field");
            if (!wrapper) {
                return;
            }

            var message = document.createElement("span");
            message.className = "checkout-field-error checkout-client-field-error";
            message.textContent = (errors[fieldName] || []).join(" ");
            wrapper.appendChild(message);
        });
    }

    function updateSelectedOption(selectedId) {
        shippingForm.querySelectorAll(".checkout-shipping-option").forEach(function (label) {
            var radio = label.querySelector('input[name="shipping_method"]');
            var selected = radio && radio.value === selectedId;
            if (radio) {
                radio.checked = Boolean(selected);
            }
            label.classList.toggle("is-selected", Boolean(selected));
        });
    }

    shippingForm.addEventListener("submit", function (event) {
        event.preventDefault();

        if (shippingForm.dataset.submitting === "true") {
            return;
        }

        var selectedOption = shippingForm.querySelector('input[name="shipping_method"]:checked');
        if (!selectedOption) {
            showFeedback("Selecione uma opção de entrega antes de continuar.", "error");
            return;
        }

        var formData = new FormData(addressForm);
        formData.append("shipping_method", selectedOption.value);

        var button = shippingForm.querySelector('button[type="submit"]');
        var originalText = button ? button.textContent.trim() : "";
        shippingForm.dataset.submitting = "true";
        if (button) {
            button.disabled = true;
            button.textContent = "Atualizando...";
        }
        shippingForm.setAttribute("aria-busy", "true");
        showFeedback("Atualizando a opção de entrega...", "pending");

        fetch(shippingForm.action, {
            method: "POST",
            body: formData,
            credentials: "same-origin",
            headers: {
                "X-Requested-With": "XMLHttpRequest",
                "Accept": "application/json"
            }
        })
            .then(function (response) {
                return response.json().then(function (data) {
                    if (!response.ok) {
                        var error = new Error(data.message || "Não foi possível atualizar a entrega.");
                        error.data = data;
                        throw error;
                    }
                    return data;
                });
            })
            .then(function (data) {
                if (data.redirect) {
                    window.location.assign(data.redirect);
                    return;
                }
                if (!data.success || !data.coupon_summary_html) {
                    throw new Error(data.message || "Não foi possível atualizar a entrega.");
                }

                clearFieldErrors();
                summary.innerHTML = data.coupon_summary_html;
                var savedAddressSummary = document.getElementById("checkoutSavedAddressSummary");
                if (savedAddressSummary && data.address_summary_html) {
                    savedAddressSummary.innerHTML = data.address_summary_html;
                }
                var savedAddressChoices = document.getElementById("checkoutSavedAddressChoices");
                if (savedAddressChoices && data.address_choices_html) {
                    savedAddressChoices.innerHTML = data.address_choices_html;
                }
                updateSelectedOption(data.selected_shipping_id);
                feedback.replaceChildren();

                var paymentForm = document.getElementById("checkoutPaymentForm");
                addressForm.dataset.addressSaved = "true";
                addressForm.dataset.addressDirty = "false";
                if (paymentForm) {
                    paymentForm.dataset.paymentEnabled = "true";
                    paymentForm.querySelectorAll('input[name="payment_method"], button[type="submit"]').forEach(function (control) {
                        control.disabled = false;
                    });
                    if (completeOrderButton) {
                        completeOrderButton.disabled =
                            !paymentForm.dataset.selectedPayment ||
                            addressForm.dataset.addressDirty === "true";
                    }
                }
                var paymentUnavailable = document.getElementById("checkoutPaymentUnavailable");
                if (paymentUnavailable) {
                    paymentUnavailable.hidden = true;
                }

                var strong = document.createElement("strong");
                strong.textContent = data.selected_shipping_name + " selecionada.";
                feedback.appendChild(strong);
                feedback.appendChild(document.createTextNode(" Prazo ilustrativo: " + data.delivery_estimate + "."));
                feedback.hidden = false;
                feedback.className = "checkout-shipping-confirmed";
            })
            .catch(function (error) {
                var data = error.data || {};
                if (data.errors) {
                    renderFieldErrors(data.errors);
                }
                showFeedback(error.message || "Não foi possível atualizar a entrega. Tente novamente.", "error");
            })
            .finally(function () {
                if (button) {
                    button.disabled = false;
                    button.textContent = originalText || "Atualizar entrega";
                }
                delete shippingForm.dataset.submitting;
                shippingForm.removeAttribute("aria-busy");
            });
    });

    function markAddressDirty(event) {
        var field = event.target;
        addressForm.dataset.addressDirty = "true";
        if (completeOrderButton) {
            completeOrderButton.disabled = true;
        }
        if (shippingForm.dataset.submitting !== "true") {
            clearStaleFeedback();
        }
        if (field && field.hasAttribute("aria-invalid")) {
            field.removeAttribute("aria-invalid");
            var wrapper = field.closest(".checkout-field");
            if (wrapper) {
                wrapper.querySelectorAll(".checkout-client-field-error").forEach(function (node) {
                    node.remove();
                });
            }
        }
    }

    addressForm.addEventListener("input", markAddressDirty);
    addressForm.addEventListener("change", markAddressDirty);
    shippingForm.addEventListener("change", function (event) {
        if (
            event.target &&
            event.target.name === "shipping_method" &&
            shippingForm.dataset.submitting !== "true"
        ) {
            clearStaleFeedback();
        }
    });
})();
