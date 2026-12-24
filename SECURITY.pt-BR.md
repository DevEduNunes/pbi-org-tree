<p align="center">
  <a href="SECURITY.pt-BR.md"><img src="docs/images/lang/pt-on.svg" alt="Português" height="32"></a>
  <a href="SECURITY.md"><img src="docs/images/lang/en.svg" alt="English" height="32"></a>
</p>

# Política de Segurança

## Versões suportadas
Apenas a versão mais recente recebe correções.

## Reportando uma vulnerabilidade
Por favor, **não abra uma issue pública** para um problema de segurança.

Use o relato privado do GitHub: **Security → Report a vulnerability** neste repositório. Se a opção não estiver disponível, abra uma issue com o título "Security contact request" **sem nenhum detalhe**, e um mantenedor entrará em contato em particular.

Inclua o que encontrou, como reproduzir e o impacto. Você deve receber uma confirmação em poucos dias.

## O que o visual faz (e não faz)
- Roda dentro do sandbox de visuais do Power BI; sem chamadas de rede próprias, sem telemetria, nenhum dado sai do relatório.
- Exibe textos vindos dos dados como texto puro (nunca HTML).
- Só salva um arquivo quando você clica em **Export team**: um CSV montado com dados que o relatório já entregou ao visual, salvo pelo serviço de download do Power BI (privilégio `ExportContent`, opcional). Células que começam com `=`, `+`, `-` ou `@` recebem uma aspa no início para evitar injeção de fórmula em planilhas.
- Aceita como imagem só links `https://` e dados PNG/JPEG/GIF/WebP. O navegador requisita os links de imagem, como faz com qualquer imagem.

## Para quem contribui
Nunca envie dados reais de colaboradores, credenciais nem capturas de tela de relatórios reais. As atualizações automáticas de dependências ficam com o Dependabot; o workflow de build roda com permissões somente de leitura.
