@echo off
echo Compilation du rapport PFE ESTIA...
cd /d %~dp0
pdflatex -interaction=nonstopmode rapport_pfe.tex
bibtex rapport_pfe
pdflatex -interaction=nonstopmode rapport_pfe.tex
pdflatex -interaction=nonstopmode rapport_pfe.tex
echo.
echo Compilation terminee.
echo Ouvrir: rapport_pfe.pdf
pause
