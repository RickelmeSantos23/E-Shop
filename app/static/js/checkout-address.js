(function () {
    "use strict";

    var addressForm = document.getElementById("checkoutAddressForm");
    var countryCode = document.getElementById("phone_country_code");
    var phoneInput = document.getElementById("phone");
    var feedback = document.getElementById("checkoutAddressFeedback");

    if (!addressForm) {
        return;
    }

    function digitsOnly(value) {
        return (value || "").replace(/\D/g, "");
    }

    function formatNationalNumber(code, digits) {
        if (code === "+55") {
            if (digits.length <= 2) return digits;
            var area = digits.slice(0, 2);
            var subscriber = digits.slice(2, 11);
            if (subscriber.length > 8) {
                subscriber = subscriber.slice(0, 5) + "-" + subscriber.slice(5);
            } else if (subscriber.length > 4) {
                subscriber = subscriber.slice(0, 4) + "-" + subscriber.slice(4);
            }
            return "(" + area + ") " + subscriber;
        }

        if (code === "+1") {
            var northAmerican = digits.slice(0, 10);
            if (northAmerican.length > 6) {
                return "(" + northAmerican.slice(0, 3) + ") " +
                    northAmerican.slice(3, 6) + "-" + northAmerican.slice(6);
            }
            if (northAmerican.length > 3) {
                return "(" + northAmerican.slice(0, 3) + ") " + northAmerican.slice(3);
            }
            return northAmerican.length > 0 ? "(" + northAmerican : "";
        }

        if (code === "+351" || code === "+34") {
            var nineDigits = digits.slice(0, 9);
            return nineDigits.replace(/(\d{3})(?=\d)/g, "$1 ").trim();
        }

        if (code === "+54") {
            var argentina = digits.slice(0, 11);
            if (argentina.length > 6) {
                return argentina.slice(0, 2) + " " +
                    argentina.slice(2, -4) + "-" + argentina.slice(-4);
            }
            return argentina.length > 2
                ? argentina.slice(0, 2) + " " + argentina.slice(2)
                : argentina;
        }

        return digits.slice(0, 12).replace(/(\d{3})(?=\d)/g, "$1 ").trim();
    }

    function setPhoneFromInput() {
        if (!countryCode || !phoneInput) {
            return;
        }

        var rawValue = phoneInput.value.trim();
        var digits = digitsOnly(rawValue);
        if (rawValue.charAt(0) === "+" || rawValue.indexOf("00") === 0) {
            if (rawValue.indexOf("00") === 0) {
                digits = digits.slice(2);
            }
            var options = Array.prototype.map.call(countryCode.options, function (option) {
                return option.value;
            }).sort(function (left, right) {
                return right.length - left.length;
            });
            var match = options.find(function (code) {
                return digits.indexOf(code.slice(1)) === 0;
            });
            if (match) {
                countryCode.value = match;
                digits = digits.slice(match.length - 1);
            }
        }

        phoneInput.value = formatNationalNumber(countryCode.value || "+55", digits);
    }

    if (countryCode && phoneInput) {
        setPhoneFromInput();
        phoneInput.addEventListener("input", setPhoneFromInput);
        phoneInput.addEventListener("blur", setPhoneFromInput);
        countryCode.addEventListener("change", setPhoneFromInput);
    }

    if (!feedback || typeof fetch !== "function") {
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

    function showFeedback(message, type) {
        feedback.textContent = message;
        feedback.hidden = false;
        feedback.className = "checkout-address-feedback is-" + type;
    }

    function clearStaleFeedback() {
        if (addressForm.dataset.submitting === "true" || feedback.hidden) {
            return;
        }
        feedback.hidden = true;
        feedback.textContent = "";
        feedback.className = "checkout-address-feedback";
    }

    addressForm.addEventListener("input", clearStaleFeedback);
    addressForm.addEventListener("change", clearStaleFeedback);

    function updateShippingSelection(selectedId) {
        var shippingForm = document.querySelector(".checkout-shipping-form");
        if (!shippingForm) {
            return;
        }
        shippingForm.querySelectorAll(".checkout-shipping-option").forEach(function (label) {
            var radio = label.querySelector('input[name="shipping_method"]');
            var selected = radio && radio.value === selectedId;
            if (radio) radio.checked = Boolean(selected);
            label.classList.toggle("is-selected", Boolean(selected));
        });
    }

    function updatePaymentState(data) {
        var paymentForm = document.getElementById("checkoutPaymentForm");
        var completeButton = document.getElementById("checkoutCompleteOrderButton");
        var paymentUnavailable = document.getElementById("checkoutPaymentUnavailable");
        if (!paymentForm) {
            return;
        }

        var paymentEnabled = Boolean(data.payment_enabled);
        paymentForm.dataset.paymentEnabled = paymentEnabled ? "true" : "false";
        paymentForm.dataset.selectedPayment = data.selected_payment_id || "";
        paymentForm.querySelectorAll('input[name="payment_method"]').forEach(function (input) {
            input.disabled = !paymentEnabled;
            input.checked = input.value === data.selected_payment_id;
            input.closest(".checkout-payment-option").classList.toggle(
                "is-selected",
                input.checked
            );
        });
        var paymentSubmit = paymentForm.querySelector('button[type="submit"]');
        if (paymentSubmit) paymentSubmit.disabled = !paymentEnabled;
        if (completeButton) {
            completeButton.disabled = !data.selected_shipping_id || !data.selected_payment_id;
        }
        if (paymentUnavailable) paymentUnavailable.hidden = paymentEnabled;

        var paymentFeedback = document.getElementById("checkoutPaymentFeedback");
        if (paymentFeedback && (!paymentEnabled || !data.selected_payment_id)) {
            paymentFeedback.hidden = true;
            paymentFeedback.textContent = "";
        }
    }

    addressForm.addEventListener("submit", function (event) {
        event.preventDefault();
        if (addressForm.dataset.submitting === "true") {
            return;
        }

        var submitButton = addressForm.querySelector(
            'button[type="submit"], input[type="submit"]'
        );
        var isInputButton = submitButton && submitButton.tagName === "INPUT";
        var originalText = submitButton
            ? (isInputButton ? submitButton.value : submitButton.textContent.trim())
            : "";
        addressForm.dataset.submitting = "true";
        addressForm.setAttribute("aria-busy", "true");
        showFeedback("Salvando endereço...", "pending");
        if (submitButton) {
            submitButton.disabled = true;
            if (isInputButton) {
                submitButton.value = "Salvando endereço...";
            } else {
                submitButton.textContent = "Salvando endereço...";
            }
        }

        fetch(addressForm.action || window.location.href, {
            method: "POST",
            body: new FormData(addressForm),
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
                        var error = new Error(
                            data.message || "Não foi possível salvar o endereço."
                        );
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
                clearFieldErrors();
                var savedAddressSummary = document.getElementById("checkoutSavedAddressSummary");
                var deliveryPayment = document.getElementById("checkoutDeliveryPayment");
                var couponSummary = document.getElementById("checkoutCouponSummary");
                var savedAddressChoices = document.getElementById("checkoutSavedAddressChoices");
                if (savedAddressSummary) {
                    savedAddressSummary.innerHTML = data.address_summary_html;
                }
                if (savedAddressChoices && data.address_choices_html) {
                    savedAddressChoices.innerHTML = data.address_choices_html;
                }
                if (deliveryPayment) deliveryPayment.hidden = false;
                if (couponSummary && data.coupon_summary_html) {
                    couponSummary.innerHTML = data.coupon_summary_html;
                }

                updateShippingSelection(data.selected_shipping_id);
                var shippingFeedback = document.getElementById("checkoutShippingFeedback");
                if (shippingFeedback) {
                    if (data.selected_shipping_id) {
                        shippingFeedback.innerHTML = "";
                        var selectedName = document.createElement("strong");
                        selectedName.textContent = data.selected_shipping_name + " selecionada.";
                        shippingFeedback.appendChild(selectedName);
                        shippingFeedback.appendChild(document.createTextNode(
                            " Prazo ilustrativo: " + data.delivery_estimate + "."
                        ));
                        shippingFeedback.hidden = false;
                        shippingFeedback.className = "checkout-shipping-confirmed";
                    } else {
                        shippingFeedback.hidden = true;
                        shippingFeedback.textContent = "";
                    }
                }
                updatePaymentState(data);

                addressForm.dataset.addressSaved = "true";
                addressForm.dataset.addressDirty = "false";
                showFeedback(data.message, "success");
            })
            .catch(function (error) {
                var data = error.data || {};
                if (data.errors) renderFieldErrors(data.errors);
                showFeedback(
                    error.message || "Não foi possível salvar o endereço. Tente novamente.",
                    "error"
                );
            })
            .finally(function () {
                if (submitButton) {
                    submitButton.disabled = false;
                    if (isInputButton) {
                        submitButton.value = originalText || "Salvar endereço";
                    } else {
                        submitButton.textContent = originalText || "Salvar endereço";
                    }
                }
                delete addressForm.dataset.submitting;
                addressForm.removeAttribute("aria-busy");
            });
    });
})();
