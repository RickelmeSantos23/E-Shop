# Migração de papéis para Perguntas e Opiniões

As tabelas `product_questions`, `product_opinions` e `product_answers` são criadas por `db.create_all()` quando o aplicativo inicia. A coluna `user.role` é uma alteração em uma tabela existente e **não** é adicionada por `db.create_all()`.

Faça backup do banco SQLite antes de atualizar o código ou executar a migração. No PowerShell, na raiz do repositório:

```powershell
Copy-Item .\instance\ecommerce.db .\instance\ecommerce.db.backup
.\venv\Scripts\python.exe -m app.migrations.add_user_role
```

O comando de migração é aditivo e idempotente: adiciona `role VARCHAR(16) NOT NULL DEFAULT 'customer'` somente quando a coluna ainda não existe. Ele não remove nem reescreve contas existentes. O script encerra com erro se o arquivo ou a tabela `user` não existir.

Depois que a aplicação inicializar e criar as novas tabelas, promova uma conta existente a administradora por e-mail:

```powershell
.\venv\Scripts\python.exe -m flask --app run.py promote-admin conta@exemplo.com
```

Esse comando é local e explícito. Não há cadastro público de administradores. Administradores podem publicar ou editar uma única resposta oficial por pergunta.
