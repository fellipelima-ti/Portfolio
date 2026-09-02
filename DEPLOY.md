# 🚀 Publicar o portfólio

## Vercel (recomendado)

O projeto já está configurado para a Vercel. Se ainda não fez o primeiro deploy:

1. Instale e faça login: `npx vercel login`
2. Na pasta do projeto, rode: `npx vercel --yes`
3. Seu site ficará em um endereço como `portifolio-fellipe-xxx.vercel.app`

**Domínio principal:** após o primeiro deploy, a Vercel define um alias estável (ex: `portifolio-fellipe-tawny.vercel.app`). Você pode alterar o domínio em [vercel.com](https://vercel.com) → projeto → Settings → Domains.

**Deploy automático:** o projeto foi vinculado ao repositório GitHub. Novos pushes na branch principal disparam um novo deploy automaticamente.

---

## Netlify (alternativa)

### Método mais fácil: Arrastar e soltar

1. Acesse **[app.netlify.com/drop](https://app.netlify.com/drop)**
2. Arraste a pasta **portifolio fellipe** inteira para a área indicada
3. Aguarde o deploy (alguns segundos)
4. Pronto! Uma URL será gerada (ex: `random-name-123.netlify.app`)

---

## Dica: Personalizar a URL

Depois do deploy, você pode alterar o nome do site:
1. No painel Netlify, vá em **Site settings** → **Domain management**
2. Clique em **Options** ao lado do domínio
3. Edite para algo como `fellipe-lima.netlify.app`

---

## ⚠️ Após publicar

1. ~~**Meta tags** – substituir `SEU-SITE.netlify.app` pela URL real nas tags `og:image`, `og:url`, `twitter:image` e `canonical`.~~ ✅ Já atualizado para `https://fellipedev.vercel.app/`. Se o domínio mudar, atualize essas 4 tags no `index.html`.

2. **Footer** – Atualize o link "Ver código deste portfólio" para o repositório do portfólio (se criar um).

3. **Links "Ver demo"** – TechStore, PetAgenda e ERP Oficina ainda não têm deploy próprio; assim que publicar cada um, adicione o botão "Demo" no card do projeto (`index.html`, seção `#projetos`).
