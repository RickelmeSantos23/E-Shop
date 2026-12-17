# E-Shop

Plataforma de e-commerce **demonstrativa** desenvolvida com **Python, Flask, SQLite, HTML5, CSS3, JavaScript vanilla e Jinja2**. O projeto simula o fluxo de uma loja virtual — do catálogo e detalhes do produto até endereços salvos, checkout e histórico de pedidos — sem gateways de pagamento ou integrações logísticas reais.

> **Status:** aplicação de estudo e demonstração. Pedidos são registros locais no SQLite; não há cobrança, contratação de transporte, envio real ou baixa de estoque.

## Funcionalidades atuais

- **Catálogo e detalhes do produto:** vitrine com banners, categorias, busca e filtros, imagens de produto exibidas por inteiro e páginas individuais com disponibilidade, perguntas, respostas administrativas e opiniões.
- **Opiniões:** ordenação por mais recentes, maior nota ou menor nota; média e quantidade calculadas no momento da exibição. O site informa que não são avaliações de compra verificada.
- **Perguntas e respostas:** usuários autenticados podem publicar e gerenciar as próprias perguntas, com filtros e contagens de respondidas e aguardando resposta nas páginas do produto e da conta; administradores podem publicar ou editar respostas oficiais.
- **Autenticação e segurança:** cadastro, login e logout com senhas protegidas por hash, proteção CSRF e isolamento de dados por usuário.
- **Carrinho e cupons:** carrinho em sessão, validação do estoque disponível e cupons demonstrativos com datas comparadas em UTC. Os totais são atualizados sem recarregar a página.
- **Endereços salvos:** gerenciamento de endereços restrito à conta autenticada e seleção no checkout. Editar ou remover um endereço não altera os snapshots dos pedidos já registrados.
- **Checkout demonstrativo:** validação e salvamento assíncrono do endereço, seleção de DDI, consulta de CEP pelo ViaCEP com possibilidade de preenchimento manual, além de opções ilustrativas de frete e pagamento.
- **Pedidos:** confirmação explícita cria registros locais com snapshots de itens, valores e endereço. Compras e Histórico dão acesso ao comprovante demonstrativo com os detalhes congelados do pedido; mudanças posteriores em produtos ou endereços não alteram esses snapshots.
- **Conta:** Compras mostra os cinco pedidos mais recentes; Histórico lista todos os pedidos da conta em ordem cronológica decrescente. Ambas as telas permitem abrir o comprovante demonstrativo, além de oferecer as áreas de perguntas, opiniões e endereços.
- **Interface:** temas claro/escuro (`data-theme`), layout responsivo e paleta baseada em roxo para marca/ações, azul na estrutura, tons neutros para leitura e branco ou verde para valores financeiros. Ícones de interface usam SVG.

## Tecnologias

- **Backend:** Python e Flask.
- **Banco de dados:** SQLite com Flask-SQLAlchemy.
- **Autenticação:** Flask-Login e Flask-Bcrypt.
- **Formulários e segurança:** Flask-WTF e proteção CSRF.
- **Frontend:** Jinja2, HTML5, CSS3 e JavaScript vanilla.
- **Testes:** `unittest` (30 testes automatizados).
- **Consulta de CEP:** ViaCEP; não há integração com transportadoras.

## Como executar localmente

### 1. Pré-requisitos

- Python 3.10 ou superior.
- Git (opcional, para clonar o repositório).

### 2. Obter o projeto e criar o ambiente

Na pasta do projeto — a mesma que contém `run.py` — execute: 

```bash
python -m venv venv
```

Ative o ambiente virtual. No Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

No macOS/Linux:

```bash
source venv/bin/activate
```

Instale as dependências:

```bash
python -m pip install -r requirements.txt
```

### 3. Configurar as variáveis de ambiente

Copie `.env.example` para `.env` e substitua o valor de `SECRET_KEY` por uma chave aleatória. Uma forma de gerar a chave é:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Mantenha essa chave apenas no arquivo `.env`, que não deve ser enviado ao GitHub. `FLASK_DEBUG=true` pode ser usado durante o desenvolvimento local; não ative o modo de depuração em um servidor público.

### 4. Cadastrar os produtos demonstrativos

O banco SQLite e as tabelas são criados na primeira inicialização. Os cupons de demonstração também são cadastrados automaticamente. Para inserir os produtos iniciais, execute uma vez:

```bash
python -m app.products.seed
```

### 5. Iniciar a aplicação

```bash
python run.py
```

Abra `http://127.0.0.1:5000` no navegador. Crie uma conta pela própria tela de cadastro para testar o login e o checkout.

### Testes automatizados

Com o ambiente virtual ativado, execute:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"
```

### Validar o pedido demonstrativo no navegador

1. Entre na conta, adicione um produto ao carrinho e acesse **Finalizar compra**.
2. Salve um endereço, selecione uma entrega e uma forma de pagamento demonstrativas.
3. Clique em **Concluir pedido demonstrativo**.
4. Confira o registro em **Minha conta > Compras**, abra o comprovante demonstrativo e consulte a listagem completa em **Histórico**.

O fluxo não cobra, não contrata transportadora, não envia produtos e não baixa o estoque.

## Estrutura do projeto

```text
app/
├── auth/          # Cadastro, login, logout, formulário e modelo de usuário
├── cart/          # Operações do carrinho
├── checkout/      # Endereço, cupons, frete demonstrativo e validações
├── orders/        # Snapshots de pedidos demonstrativos e telas da conta
├── products/      # Modelo, rotas e carga inicial de produtos
├── static/        # CSS, JavaScript e imagens
└── templates/     # Templates Jinja2
config.py          # Configurações e leitura do .env
run.py             # Inicialização local do Flask
requirements.txt   # Dependências Python
.env.example       # Modelo de variáveis de ambiente
```

## Limitações conhecidas

- O frete, os cupons, os pagamentos e os pedidos são demonstrativos. Não há integração com transportadoras ou gateways como Mercado Pago, nem cobranças, envios ou baixa de estoque.
- As opiniões e respectivas médias refletem os registros da aplicação; não há verificação de compra associada.
- A newsletter ainda não envia nem armazena inscrições.
- A conta oferece gerenciamento de endereços, perguntas, opiniões e pedidos, mas não inclui configurações de perfil além desses fluxos.
- Alguns links de redes sociais e dados de contato do rodapé ainda são provisórios e precisam ser substituídos pelos destinos oficiais.

## Cuidados ao publicar

O repositório não deve conter `.env`, `instance/ecommerce.db`, ambientes virtuais, arquivos `__pycache__` ou dados de usuários. O `.gitignore` já exclui esses itens. Antes do primeiro envio, confira os arquivos listados pelo comando `git status`.

Este projeto é uma aplicação de estudo e demonstração. Antes de usá-lo em produção, será necessário revisar a configuração de segurança, o tratamento de erros, o ciclo de pedidos, pagamentos, estoque e implantação.
