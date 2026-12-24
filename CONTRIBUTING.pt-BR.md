<p align="center">
  <a href="CONTRIBUTING.pt-BR.md"><img src="docs/images/lang/pt-on.svg" alt="Português" height="32"></a>
  <a href="CONTRIBUTING.md"><img src="docs/images/lang/en.svg" alt="English" height="32"></a>
</p>

# Contribuindo

Obrigado por ajudar! Relatos de bugs, ideias e pull requests são bem-vindos.

## Regras básicas
- **Nunca envie dados reais**: nomes de colaboradores, matrículas, salários, credenciais ou capturas de tela de relatórios reais. Use os dados fictícios de `sample/`.
- Mantenha o visual livre de nomes ou regras específicas de uma empresa; tudo deve ser configurável.
- Mantenha o `src/orgModel.ts` sem imports do Power BI e do DOM, para continuar fácil de testar.
- Exiba textos dos dados com `.text()` (nunca como HTML) e mantenha rígida a lista de origens de imagem aceitas.

## Fluxo
1. Faça um fork e crie uma branch (`feature/nome-curto`).
2. `npm install` e depois `npm start` para testar no visual de desenvolvimento do Power BI. Sem Node? Envie a branch e baixe o `.pbiviz` da execução do **Build visual**.
3. `npm run package` precisa passar — o workflow o executa em todo pull request.
4. Abra um pull request descrevendo a mudança; para mudanças visuais, inclua uma captura feita com os dados de exemplo.

## Ideias bem-vindas
Testes unitários do `buildForest`, layout horizontal, nós "assistentes", tooltips do Power BI, tema escuro / alto contraste, exportar como imagem, mais idiomas.

## Reportando bugs
Informe a versão do Power BI (Desktop ou Serviço), o que foi colocado em cada campo e, se possível, um pequeno conjunto de dados fictício que reproduza o problema. Para questões de segurança, veja o [SECURITY.md](SECURITY.pt-BR.md).
