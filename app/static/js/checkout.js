(function () {
    "use strict";

    var completeOrderForm = document.getElementById("checkoutCompleteOrderForm");
    if (completeOrderForm) {
        completeOrderForm.addEventListener("submit", function (event) {
            if (completeOrderForm.dataset.submitting === "true") {
                event.preventDefault();
                return;
            }

            var completeButton = completeOrderForm.querySelector('button[type="submit"]');
            completeOrderForm.dataset.submitting = "true";
            if (completeButton) {
                completeButton.disabled = true;
                completeButton.textContent = "Registrando pedido...";
            }
        });
    }

    var postalCode = document.getElementById("postal_code");
    var status = document.getElementById("cepLookupStatus");
    var lookupButton = document.getElementById("lookupPostalCode");

    if (!postalCode || !status || typeof XMLHttpRequest === "undefined") {
        return;
    }

    var street = document.getElementById("street");
    var neighborhood = document.getElementById("neighborhood");
    var city = document.getElementById("city");
    var state = document.getElementById("state");
    var currentRequest = null;
    var currentRequestPostalCode = null;
    var addressFields = [street, neighborhood, city, state];

    addressFields.forEach(function (field) {
        if (field) {
            field.addEventListener("input", function () {
                field.setAttribute("data-user-edited", "true");
            });
        }
    });

    function onlyDigits(value) {
        return (value || "").replace(/\D/g, "");
    }

    function showStatus(message, type) {
        status.textContent = message;
        status.className = "checkout-cep-status";
        if (type) {
            status.classList.add("is-" + type);
        }
    }

    function fillField(field, value) {
        if (field && field.getAttribute("data-user-edited") !== "true") {
            field.value = value || "";
        }
    }

    function restoreLookupButton() {
        if (lookupButton) {
            lookupButton.disabled = false;
            lookupButton.textContent = "Verificar CEP";
        }
    }

    function cancelCurrentRequest() {
        if (!currentRequest) {
            return;
        }

        var request = currentRequest;
        currentRequest = null;
        currentRequestPostalCode = null;
        request.abort();
        restoreLookupButton();
    }

    var initialPostalCode = onlyDigits(postalCode.value);

    function lookupPostalCode(forceLookup) {
        var postalCodeValue = onlyDigits(postalCode.value);

        if (!postalCodeValue) {
            cancelCurrentRequest();
            showStatus("", "");
            return;
        }

        if (!/^\d{8}$/.test(postalCodeValue)) {
            cancelCurrentRequest();
            showStatus("O CEP precisa ter 8 números. Você também pode preencher o endereço manualmente.", "error");
            return;
        }

        if (currentRequest && currentRequestPostalCode === postalCodeValue) {
            return;
        }

        if (postalCode.getAttribute("data-last-lookup") === postalCodeValue) {
            return;
        }

        if (!forceLookup && initialPostalCode === postalCodeValue) {
            return;
        }

        if (currentRequest) {
            cancelCurrentRequest();
        }

        var request = new XMLHttpRequest();
        currentRequest = request;
        currentRequestPostalCode = postalCodeValue;
        if (lookupButton) {
            lookupButton.disabled = true;
            lookupButton.textContent = "Consultando...";
        }
        showStatus("Consultando CEP...", "loading");

        request.open("GET", "https://viacep.com.br/ws/" + postalCodeValue + "/json/", true);
        request.timeout = 8000;

        request.onreadystatechange = function () {
            if (request.readyState !== 4 || currentRequest !== request) {
                return;
            }

            currentRequest = null;
            currentRequestPostalCode = null;
            restoreLookupButton();

            if (request.status < 200 || request.status >= 300) {
                showStatus("Não foi possível consultar o CEP agora. Preencha o endereço manualmente.", "error");
                return;
            }

            var addressData;
            try {
                addressData = JSON.parse(request.responseText);
            } catch (error) {
                showStatus("A consulta não retornou dados válidos. Preencha o endereço manualmente.", "error");
                return;
            }

            if (!addressData || addressData.erro) {
                showStatus("CEP não encontrado. Confira o número ou preencha o endereço manualmente.", "error");
                return;
            }

            fillField(street, addressData.logradouro);
            fillField(neighborhood, addressData.bairro);
            fillField(city, addressData.localidade);
            fillField(state, addressData.uf);
            postalCode.setAttribute("data-last-lookup", postalCodeValue);

            showStatus("Endereço localizado. Confira os dados e informe o número e o complemento, se houver.", "success");
        };

        request.onerror = function () {
            if (currentRequest === request) {
                currentRequest = null;
                currentRequestPostalCode = null;
                restoreLookupButton();
                showStatus("Falha na conexão com o serviço de CEP. Preencha o endereço manualmente.", "error");
            }
        };

        request.ontimeout = function () {
            if (currentRequest === request) {
                currentRequest = null;
                currentRequestPostalCode = null;
                restoreLookupButton();
                showStatus("A consulta demorou demais. Você pode preencher o endereço manualmente.", "error");
            }
        };

        request.onabort = function () {
            if (currentRequest === request) {
                currentRequest = null;
            }
        };

        request.send();
    }

    postalCode.addEventListener("blur", function () {
        lookupPostalCode(false);
    });

    postalCode.addEventListener("input", function () {
        if (currentRequest && currentRequestPostalCode !== onlyDigits(postalCode.value)) {
            cancelCurrentRequest();
            showStatus("", "");
        }
    });

    if (lookupButton) {
        lookupButton.addEventListener("click", function () {
            lookupPostalCode(true);
        });
    }
})();
