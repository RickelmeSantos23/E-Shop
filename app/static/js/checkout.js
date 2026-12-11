(function () {
    "use strict";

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
        if (field) {
            field.value = value || "";
        }
    }

    var initialPostalCode = onlyDigits(postalCode.value);
    if (/^\d{8}$/.test(initialPostalCode)) {
        postalCode.setAttribute("data-last-lookup", initialPostalCode);
    }

    function restoreLookupButton() {
        if (lookupButton) {
            lookupButton.disabled = false;
            lookupButton.textContent = "Verificar CEP";
        }
    }

    function lookupPostalCode(forceLookup) {
        var postalCodeValue = onlyDigits(postalCode.value);

        if (!postalCodeValue) {
            showStatus("", "");
            return;
        }

        if (!/^\d{8}$/.test(postalCodeValue)) {
            showStatus("O CEP precisa ter 8 números. Você também pode preencher o endereço manualmente.", "error");
            return;
        }

        if (!forceLookup && postalCode.getAttribute("data-last-lookup") === postalCodeValue) {
            return;
        }

        if (currentRequest) {
            currentRequest.abort();
            currentRequest = null;
            restoreLookupButton();
        }

        var request = new XMLHttpRequest();
        currentRequest = request;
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
                restoreLookupButton();
                showStatus("Falha na conexão com o serviço de CEP. Preencha o endereço manualmente.", "error");
            }
        };

        request.ontimeout = function () {
            if (currentRequest === request) {
                currentRequest = null;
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

    if (lookupButton) {
        lookupButton.addEventListener("click", function () {
            lookupPostalCode(true);
        });
    }
})();
