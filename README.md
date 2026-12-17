# E-Shop

Projeto de uma loja virtual de tecnologia desenvolvido com Flask, Python, SQLite, HTML, CSS e JavaScript. A interface tem foco em catálogo de produtos, experiência responsiva e um fluxo demonstrativo de carrinho e checkout.

> **Status:** projeto em desenvolvimento, com recursos demonstrativos. Pedidos são registros locais no SQLite; não há cobrança, transporte ou envio real.

## Funcionalidades atuais

- Vitrine pública com banners, categorias, busca e filtros de produtos.
- Páginas individuais de produtos, com informações e disponibilidade.
- Cadastro, login e logout, com senhas protegidas por hash.
- Proteção CSRF nos formulários enviados por POST.
- Carrinho de compras em sessão, com validação do estoque disponível e atualização automática de quantidades e totais.
- Aplicação de cupons demonstrativos no carrinho e no checkout, com atualização do resumo sem recarregar a página.
- Menu de conta com identificação do usuário, Compras recentes, Histórico e saída; Perguntas e Opiniões continuam sinalizadas como “Em breve”.
- Checkout para usuários autenticados, com validação e salvamento do endereço utilizado na compra.
- Consulta de CEP pelo ViaCEP, com possibilidade de preenchimento manual.
- Opções de frete ilustrativas, sem consulta a transportadoras.
- Seleção demonstrativa de PIX, cartão de crédito ou débito, ou boleto, sem coleta de dados financeiros ou cobrança.
- Confirmação explícita do pedido demonstrativo, com snapshots de itens, valores e endereço no SQLite; o carrinho e o estado do checkout são limpos somente após o registro.
- Compras mostra os cinco pedidos mais recentes; Histórico lista todos os pedidos da conta em ordem cronológica decrescente.
- Tema claro/escuro e ajustes para telas menores.

## Tecnologias

- **Backend:** Python e Flask.
- **Banco de dados:** SQLite com Flask-SQLAlchemy.
- **Autenticação:** Flask-Login e Flask-Bcrypt.
- **Formulários e segurança:** Flask-WTF e proteção CSRF.
- **Frontend:** Jinja2, HTML, CSS e JavaScript.
- **Consulta de CEP:** serviço externo ViaCEP.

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
python -m unittest discover -s tests -v
```

### Validar o pedido demonstrativo no navegador

1. Entre na conta, adicione um produto ao carrinho e acesse **Finalizar compra**.
2. Salve um endereço, selecione uma entrega e uma forma de pagamento demonstrativas.
3. Clique em **Concluir pedido demonstrativo**.
4. Confira o registro em **Minha conta > Compras** e a listagem completa em **Histórico**.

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

- O frete e os cupons são simulados para demonstração; não existe integração com transportadoras.
- Pagamento, frete e pedidos são demonstrativos. O checkout registra os dados localmente, mas não realiza cobranças, não contrata transportadoras, não envia produtos e não baixa o estoque. A integração com Mercado Pago não está ativa.
- A newsletter ainda não envia nem armazena inscrições.
- A área completa de Minha Conta e a interface para gerenciar vários endereços ainda não foram implementadas.
- Alguns links de redes sociais e dados de contato do rodapé ainda são provisórios e precisam ser substituídos pelos destinos oficiais.

## Cuidados ao publicar

O repositório não deve conter `.env`, `instance/ecommerce.db`, ambientes virtuais, arquivos `__pycache__` ou dados de usuários. O `.gitignore` já exclui esses itens. Antes do primeiro envio, confira os arquivos listados pelo comando `git status`.

Este projeto é uma aplicação de estudo e demonstração. Antes de usá-lo em produção, será necessário revisar a configuração de segurança, o tratamento de erros, o ciclo de pedidos, pagamentos, estoque e implantação.
