<p align="center">
  <a href="CONTRIBUTING.pt-BR.md"><img src="docs/images/lang/pt.svg" alt="Português" height="32"></a>
  <a href="CONTRIBUTING.md"><img src="docs/images/lang/en-on.svg" alt="English" height="32"></a>
</p>

# Contributing

Thanks for helping! Bug reports, ideas and pull requests are all welcome.

## Ground rules
- **Never commit real data**: employee names, IDs, salaries, credentials or screenshots of real reports. Use the fictional data in `sample/`.
- Keep the visual free of company-specific names or logic; everything must be configurable.
- Keep `src/orgModel.ts` free of Power BI and DOM imports so it stays easy to test.
- Render text from data with `.text()` (never as HTML) and keep the list of accepted image sources strict.

## Workflow
1. Fork and create a branch (`feature/short-name`).
2. `npm install`, then `npm start` to try changes in the Power BI developer visual. No Node? Push your branch and download the `.pbiviz` from the **Build visual** run.
3. `npm run package` must succeed — the workflow runs it on every pull request.
4. Open a pull request describing the change; for visual changes add a screenshot made with the sample data.

## Ideas that would be welcome
Unit tests for `buildForest`, horizontal layout, "assistant" nodes, Power BI tooltips, dark theme / high contrast, export to image, more languages.

## Reporting bugs
Include the Power BI version (Desktop or Service), what you dropped into each field and, when possible, a small fictional dataset that reproduces the problem. For security issues see [SECURITY.md](SECURITY.md).
