# CQ Microbiológico

Aplicação Streamlit para acompanhar lotes semente, culturas F1/F2, validade e controles.

## Executar no Windows

No PowerShell, dentro da pasta do projeto:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m streamlit run app.py
```

O navegador abre o app localmente. Sem configuração extra, ele usa `lab_micro.db`
na pasta do projeto. O banco local não é enviado ao GitHub.

## Publicar como site

GitHub Pages não executa aplicações Streamlit. Para ter um link acessível pela
internet, use o Streamlit Community Cloud com um PostgreSQL hospedado.

1. Crie um banco PostgreSQL (por exemplo, no Neon) e copie a URL de conexão.
2. Crie no GitHub o repositório público `lab-micro-cq-app`.
3. Na pasta do projeto, envie o código para o repositório novo:

   ```powershell
   git add .
   git status
   git commit -m "Preparar app CQ Micro para publicação"
   git branch -M main
   git remote add origin https://github.com/Caiobe/lab-micro-cq-app.git
   git push -u origin main
   ```

   Confira o `git status` antes do commit: arquivos `.db`, `venv` e segredos
   devem estar ignorados.
4. No <https://share.streamlit.io>, entre com GitHub e crie um app apontando
   para `Caiobe/lab-micro-cq-app`, branch `main`, arquivo `app.py`.
5. Em **App settings → Secrets**, configure:

   ```toml
   DATABASE_URL = "postgresql://usuario:senha@host/banco?sslmode=require"
   ```

O app cria as tabelas automaticamente no PostgreSQL. O banco hospedado começa
vazio; os dados do `lab_micro.db` local não são migrados.

## Importante sobre acesso público

O site não exige senha: qualquer pessoa com o link poderá consultar, cadastrar
e descartar registros. Não use dados confidenciais ou reais de laboratório
nesse modo aberto. O código e o banco local também não devem conter senhas nem
informações privadas.
