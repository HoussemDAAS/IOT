# Instructions de Generation du PDF

## Prerequis

### 1. Installer Pandoc
Telecharger depuis : https://pandoc.org/installing.html

### 2. Installer MiKTeX (XeLaTeX)
Telecharger depuis : https://miktex.org/download

### 3. Installer Mermaid CLI
```cmd
npm install -g @mermaid-js/mermaid-cli
```

---

## Etapes de Generation

### Etape 1 : Generer les diagrammes SVG

Ouvrir CMD dans le dossier `iot_object_detection_mqtt` et executer :

```cmd
cd docs

mmdc -i mermaid/architecture.mmd -o mermaid-images/architecture.svg -b transparent

mmdc -i mermaid/data-flow.mmd -o mermaid-images/data-flow.svg -b transparent

mmdc -i mermaid/command-flow.mmd -o mermaid-images/command-flow.svg -b transparent

mmdc -i mermaid/detection-pipeline.mmd -o mermaid-images/detection-pipeline.svg -b transparent
```

### Etape 2 : Generer le PDF

Executer deux fois pour la table des matieres :

```cmd
pandoc README-PDF.md -o documentation.pdf --pdf-engine=xelatex --include-in-header=header.tex --resource-path=.:mermaid-images --toc --toc-depth=3 --number-sections

pandoc README-PDF.md -o documentation.pdf --pdf-engine=xelatex --include-in-header=header.tex --resource-path=.:mermaid-images --toc --toc-depth=3 --number-sections
```

---

## Resultat

Le fichier `documentation.pdf` sera genere dans le dossier `docs/`.

---

## Notes

- Utiliser CMD (pas PowerShell) pour les commandes
- Executer Pandoc deux fois pour resoudre les references
- Les SVG doivent etre generes AVANT le PDF
