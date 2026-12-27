# Site da Ayla Carvalho

Portfólio estático: HTML e CSS puros, gerado por um script Python e publicado de graça no GitHub Pages.

```
config.toml         nome, descrição, texto "Sobre", contato e nomes das seções
obras.csv           obras em 3D e pinturas (com data)
participacoes.csv   participações especiais
desenhos/           fotos originais das obras
build.py            gera o site na pasta _site/
modelo.html         esqueleto da página
assets/             estilo (cores, fontes), script da galeria e fontes
.github/            publicação automática
```

---

## 1. Publicar pela primeira vez (uns 10 minutos)

1. **Crie a organização.** No GitHub: sua foto → *Your organizations* → *New organization* → plano **Free**.
   Nome sugerido: `aylacarvalho`. O nome vira o endereço: `https://aylacarvalho.github.io`.
2. **Crie o repositório** dentro da organização com o nome **exatamente** `aylacarvalho.github.io`
   (troque pelo nome da organização que você escolheu). Marque **Public**, sem README.
3. **Suba os arquivos.** Opção A (git, recomendada):
   ```bash
   cd ayla-site
   git init -b main
   git add .
   git commit -m "Primeira versão do site"
   git remote add origin https://github.com/aylacarvalho/aylacarvalho.github.io.git
   git push -u origin main
   ```
   Opção B (só navegador): *Add file → Upload files* e arraste todo o conteúdo da pasta.
   A pasta `.github` costuma ficar oculta no Mac; se ela não subir, crie no site o arquivo
   `.github/workflows/publicar.yml` (*Add file → Create new file*) e cole o conteúdo dele.
4. **Ative o Pages.** No repositório: *Settings → Pages → Build and deployment → Source:* **GitHub Actions**.
5. Abra a aba **Actions**, espere o "Publicar site" ficar verde (1 a 2 minutos) e acesse o endereço.

---

## 2. Manutenção do dia a dia

O site tem quatro seções: **Obras em 3D**, **Pinturas**, **Participações especiais** e **Sobre**.
Só duas planilhas mudam no dia a dia:

| Planilha | Seção | Colunas |
|---|---|---|
| `obras.csv` | Obras em 3D e Pinturas | `arquivo, tipo, titulo, tecnica, data, descricao` |
| `participacoes.csv` | Participações especiais | `data, onde, descricao, link, imagem` |

### Adicionar uma obra (3D ou pintura)
1. Abra a pasta `desenhos/` no GitHub → *Add file → Upload files* → envie a foto
   (nome simples, sem espaço nem acento: `gato-azul.jpg`).
2. Abra `obras.csv` → ícone de lápis → acrescente uma linha em qualquer posição:
   ```
   gato-azul.jpg,3D,Gato azul,Caneta 3D,26/11/2026,Uma frase curta sobre a peça.
   quadro-sol.jpg,pintura,Sol,Guache sobre papel,11/2026,
   ```
   - **tipo**: `3D` ou `pintura`. Define em qual seção a obra aparece.
   - **tecnica**: texto livre (ex.: Caneta 3D, Impressão 3D colorida, Guache, Acrílica).
   - **data**: `26/11/2026`, `11/2026` ou só `2026`. Pode ficar vazia.
   - **titulo** e **descricao**: opcionais. A descrição aparece quando a obra é ampliada.
   - Se um texto tiver vírgula, coloque entre aspas: `"Arlo, de novo"`.
3. *Commit changes*. Em 1 a 2 minutos o site está atualizado (acompanhe na aba *Actions*).

- **Ordem:** automática, da obra mais recente para a mais antiga. Obras sem data vão para o fim.
- **Seção vazia:** mostra "Em breve…". O texto pode ser trocado no `config.toml`.
- **Remover:** apague a linha do CSV. A foto pode continuar na pasta.

### Adicionar um livro ilustrado
Cada página do livro é uma foto e uma linha em `obras.csv`, todas com tipo `livro` e o **mesmo título**.
A ordem das linhas é a ordem das páginas, e a primeira linha é a capa:
```
meu-livro-01.jpg,livro,Meu livro,Livro ilustrado,12/2026,"Frase curta sobre o livro."
meu-livro-02.jpg,livro,Meu livro,,,
meu-livro-03.jpg,livro,Meu livro,,,
```
A seção "Livros ilustrados" aparece sozinha quando existe pelo menos um livro.
Ao tocar na capa, o visitante folheia as páginas.

### Adicionar uma participação especial
Acrescente uma linha em `participacoes.csv`:
```
07/11/2026,A Coisa Tá Preta,"Ilustração de capa da matéria …",https://link-da-materia,pintura-capa.jpg
```
- **imagem** (opcional): nome de uma foto que já está em `desenhos/`. Não precisa subir de novo.
- **link** (opcional): vira o botão "Ver no site".

### A pintura de capa
Quando tiver a foto: envie para `desenhos/` como `pintura-capa.jpg`, acrescente a linha da obra em
`obras.csv` (tipo `pintura`) e escreva `pintura-capa.jpg` na coluna **imagem** da participação.

### Trocar textos
Edite `config.toml`: nome, descrição do topo, texto "Sobre", nomes das seções e o "Fale conosco"
(número de WhatsApp, mensagem pronta e, se quiser, um e-mail). O número não aparece escrito no site;
para esconder o botão, deixe `whatsapp = ""`.

### Fotos boas
- Fundo liso e luz do dia, sem flash. Mande "como documento" no WhatsApp para não perder qualidade.
- Recorte antes de enviar, deixando a peça ocupar a maior parte da foto.
- O script reduz e comprime sozinho, então pode enviar a foto original.

## 3. Rodar na sua máquina (opcional)

```bash
pip install -r requirements.txt
python build.py --ver     # gera e abre em http://localhost:8000
```
O script avisa quando uma linha do CSV não tem a foto correspondente ou quando uma data não foi reconhecida.

## 4. Mudar o visual
As cores ficam no começo de `assets/estilo.css` (`--lilas`, `--lilas-escuro`, `--fio`...).
Fontes: Archivo Black e DM Sans, ambas de licença livre (OFL), já incluídas em `assets/fontes/`.

## 5. Domínio próprio (opcional, pago)
Compre o domínio (ex.: em registro.br) e configure em *Settings → Pages → Custom domain*.
Depois preencha `endereco` no `config.toml`.
