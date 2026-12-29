# E-Shop

Aplicação de e-commerce **demonstrativa e não comercial** desenvolvida com **Python, Flask, SQLite, HTML5, CSS3, JavaScript vanilla e Jinja2**. O projeto simula o fluxo completo de uma loja virtual — vitrine, catálogo, produto, seleção de cor em sessão, carrinho, endereços salvos, checkout e histórico de pedidos — sem gateways de pagamento nem integrações logísticas reais.

> **Aviso demonstrativo:** ambiente de estudo e demonstração. Pedidos são registros locais no SQLite com *snapshots* congelados; não há cobrança, contratação de transportadora, envio real ou baixa de estoque.

## Estado atual e funcionalidades

- **Vitrine e catálogo:** busca, categorias, banners com contador, seção *Monte seu setup* (*Para jogar*, *Para ouvir*, *Para digitar*), faixa de ofertas demonstrativas (sem urgência artificial), mídias em `4:3` (`object-fit: contain`) e atalhos diretos para `#opinioes` e `#perguntas` nos cards.
- **Navegação e filtros:** barra principal com indicador *pill* em Roxo sólido (artefato `.nav-pill-droplet` removido e estado ativo em **Início** preservado após filtros), filtros laterais recolhíveis no desktop (`Collapse` / `Expand`), acordeões acessíveis, cartão contextual flutuante, *sliders* sincronizados com URL/campos e *skeleton screen* com feixe sólido (zero degradês).
- **Busca estável (commit `b9867b8`):** a digitação em `#productSearch` / `#mobileProductSearch` não oculta a grade nem derruba a altura do documento durante o filtro, e `scroll-padding-top: 160px` foi movido do `html` para `scroll-margin-top` nas seções com `id` (além de `body { overflow-x: clip }`), evitando que a página suba sozinha ao digitar.
- **Seleção de cor (*swatches*):** bolinhas acessíveis (`<input type="radio">`) com classes CSS sólidas em `app/products/variants.py`, persistidas em chave isolada `session["cart_colors"]` sem alterar `session["cart"]`, o esquema SQLite ou *snapshots* antigos.
- **Opiniões e perguntas:** ordenação e média de opiniões calculada em tempo real (não vinculadas a compra verificada); perguntas com filtros e respostas oficiais de administradores.
- **Autenticação e conta:** tela de login em dois painéis com botão acessível de mostrar/ocultar senha, cadastro, logout, troca e remoção anonimizada de conta com proteção CSRF e preservação do carrinho na sessão.
- **Carrinho, endereços e checkout:** validação de estoque, cupons demonstrativos (comparação em UTC), consulta de CEP via ViaCEP com fallback manual, seleção de DDI e opções ilustrativas de frete e pagamento.
- **Pedidos e comprovante:** *snapshots* imutáveis de itens, valores e endereço em **Compras** (5 mais recentes) e **Histórico** (todos), selo verde de confirmação demonstrativa, recibo deslizante com botão **Concluir** e linha do tempo ilustrativa de entrega em 5 etapas.
- **Identidade visual e acessibilidade:**
  - **100% cores sólidas** (0 ocorrências de `gradient` em `app/static/css/*.css`): Roxo sólido (`#6A2BD9` / `#A78BFA`) em ações principais e `:focus-visible`, Azul-Marinho (`#142440`) na estrutura, Branco/Cinza/Grafite neutros, Verde sólido (`#047857` claro / `#10B981` escuro) para valores financeiros e confirmações, e Vermelho para erros/alertas.
  - **Temas claro/escuro (`data-theme`):** alternância compartilhada em todas as 11 páginas com `#themeToggle` via `app/static/js/theme-toggle.js` (eclipse em porcelana).
  - **Movimento reduzido:** respeito estrito a `@media (prefers-reduced-motion: reduce)` em todos os fluxos animados (`home.css`, `product.css`, `cart.css`, `auth.css` e `orders.css`).

## Tecnologias

- **Backend:** Python e Flask.
- **Banco de dados:** SQLite com Flask-SQLAlchemy.
- **Autenticação:** Flask-Login e Flask-Bcrypt.
- **Formulários e segurança:** Flask-WTF e proteção CSRF.
- **Frontend:** Jinja2, HTML5, CSS3 e JavaScript vanilla.
- **Testes:** `unittest` (**46 testes automatizados**).
- **Consulta de CEP:** ViaCEP (sem integração com transportadoras ou gateways de pagamento).

## Como executar localmente

### 1. Pré-requisitos

- Python 3.10 ou superior.
- Git (opcional, para clonar o repositório).

### 2. Criar o ambiente virtual e instalar dependências

Na raiz do projeto (a mesma pasta que contém `run.py`):

```bash
python -m venv venv
```

Ative o ambiente virtual:

```powershell
# Windows PowerShell
.\venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source venv/bin/activate
```

Instale as dependências:

```bash
python -m pip install -r requirements.txt
```

### 3. Configurar as variáveis de ambiente

Copie `.env.example` para `.env` e defina uma `SECRET_KEY` aleatória:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Não publique `.env`. `FLASK_DEBUG=true` deve ser usado apenas localmente.

### 4. Popular os produtos demonstrativos

O banco SQLite e os cupons demonstrativos são criados na primeira inicialização. Para inserir os produtos iniciais, execute uma vez:

```bash
python -m app.products.seed
```

### 5. Iniciar a aplicação

```bash
python run.py
```

Acesse `http://127.0.0.1:5000`. Crie uma conta pela tela de cadastro para testar login, checkout e comprovantes.

### 6. Testes automatizados

```powershell
venv\Scripts\python.exe -m unittest discover -s tests -q
```

Estado validado após o commit `b9867b8`: **46 testes passando**.

### 7. Validar o fluxo demonstrativo no navegador

1. Entre na conta, escolha um produto e sua cor, adicione ao carrinho e acesse **Finalizar compra**.
2. Salve um endereço e selecione entrega e pagamento demonstrativos.
3. Clique em **Concluir pedido demonstrativo** (o redirecionamento permanece em `/conta/compras`).
4. Abra o comprovante demonstrativo em **Compras** ou **Histórico** e confira o selo de confirmação, o recibo deslizante, a linha do tempo simulada e o botão **Concluir**.

## Revisão dos avisos demonstrativos (auditoria)

O caráter demonstrativo precisa continuar claro em todo o fluxo, mas a auditoria encontrou **repetição excessiva** em alguns templates e **ausência** em outros:

| Arquivo | Ocorrências | Diagnóstico / sugestão futura |
|---|---|---|
| `app/templates/auth/home.html` | 20 | Repete o aviso na barra superior, 3× no hero, faixa `.promo-strip`, seção de confiança e rodapé. Pode manter apenas barra superior, selo de oferta e rodapé. |
| `app/templates/auth/orders/detail.html` | 19 | Repete em título, cabeçalho, selo, status, entrega, 5 etapas da linha do tempo, totais, disclaimer e rodapé. Pode centralizar no cabeçalho + nota única da linha do tempo + rodapé. |
| `app/templates/auth/orders/list.html` | 12 | Repete em todos os cards e totais. Pode manter 1 aviso no topo + selo discreto por card + rodapé. |
| `app/templates/auth/checkout/address.html` | 11 | Repete em cada subtítulo de entrega/pagamento/cupom. Pode consolidar em 1 faixa clara no resumo e manter o aviso no botão final. |
| `app/templates/auth/products/detail.html` | 6 | Equilíbrio aceitável (barra superior, rótulo do preço e rodapé). |
| `app/templates/auth/login.html` | 5 | Equilíbrio aceitável (selo no painel, nota do cartão e rodapé). |
| `app/templates/auth/cart.html` | 4 | Alinhado (barra superior e rodapé, sem `"sem juros"`). |
| `app/templates/auth/feedback/account.html` / `answer.html` | 1 cada | Suficiente. |
| `app/templates/auth/addresses/form.html` e `list.html` | 0 | Sem aviso; basta manter o rodapé coerente caso deseje padronizar. |
| `app/templates/auth/register.html` | 0 | Sem aviso; vale incluir uma nota discreta equivalente à do `login.html`. |

Neste `README.md`, o aviso foi consolidado no topo e nas seções de validação/limitações para evitar redundância.

## Estrutura do projeto

Árvore real conferida na raiz do repositório:

```text
app/
├── admin/         # Pacote vazio (__init__.py) — reservado / sem imports ativos
├── auth/          # Cadastro, login, logout, comandos CLI, formulários e modelo User
├── cart/          # Operações do carrinho em sessão (cart + cart_colors)
├── checkout/      # Endereço, cupons, frete demonstrativo, seed e validações
├── main/          # Pacote vazio (__init__.py) — reservado / sem imports ativos
├── migrations/    # Script add_user_role.py
├── orders/        # Modelos Order/OrderItem, serviços de snapshot e telas da conta
├── payments/      # Pacote vazio (__init__.py) — reservado / sem imports ativos
├── products/      # Modelos, rotas, serviços, seed e variantes de cor (variants.py)
├── static/
│   ├── css/       # auth.css, cart.css, checkout.css, feedback.css, home.css, orders.css, product.css, style.css*
│   ├── images/
│   │   ├── icons/     # 7 PNGs não referenciados*
│   │   └── produtos/  # Imagens reais dos 4 produtos seeded
│   └── js/        # cart.js, checkout*.js, home.js, theme-toggle.js
├── templates/
│   └── auth/      # Contém todos os templates Jinja2 (home, cart, login, register, products, checkout, orders, addresses, feedback, partials)
├── __init__.py    # Factory create_app() e rota "/"
└── extensions.py  # Instâncias Flask (db, bcrypt, csrf, login_manager)
docs/
└── product-feedback-migration.md
tests/
├── test_account_management.py
├── test_catalog_filters.py
├── test_checkout_demonstrations.py
└── test_product_feedback.py
config.py          # Configurações e leitura do .env
run.py             # Inicialização local do Flask
requirements.txt   # Dependências Python
.env.example       # Modelo de variáveis de ambiente
```

### Itens legados e oportunidades de limpeza (sem alterar o núcleo agora)

- **`app/static/css/style.css`:** sem nenhuma referência nos templates atuais; candidato a arquivamento ou remoção após confirmação visual.
- **`app/static/images/icons/*.png` (7 arquivos):** sem referências em HTML/CSS (os ícones de interface atuais usam SVG inline).
- **`app/admin/`, `app/main/`, `app/payments/`:** pacotes vazios apenas com `__init__.py`, sem imports em `app/__init__.py` ou `run.py`; podem ser removidos ou preenchidos em uma frente futura.
- **Organização de `app/templates/auth/`:** hoje concentra também páginas públicas e de conta (`home.html`, `cart.html`, `products/`, `orders/`, `checkout/`, `addresses/`, `feedback/`). Eventual reorganização deve ser feita em PR isolada atualizando os `render_template(...)` correspondentes.

## Limitações conhecidas

- Frete, cupons, pagamentos, rastreamento e pedidos são exclusivamente demonstrativos.
- As opiniões não possuem vínculo de compra verificada.
- A newsletter ainda não envia nem armazena inscrições.
- Links de redes sociais e contato no rodapé são provisórios.

## Cuidados ao publicar

Mantenha fora do repositório: `.env`, `instance/ecommerce.db`, `venv/`, `__pycache__/` e dados pessoais (já cobertos pelo `.gitignore`). Antes de publicar ou evoluir para produção, revise segurança, tratamento de erros, integrações reais de pagamento/frete, estoque e implantação.
