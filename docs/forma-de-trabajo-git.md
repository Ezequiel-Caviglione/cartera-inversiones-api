# Forma de trabajo con Git

Este documento describe el flujo para proponer cambios de forma clara y revisable. `main` es la rama estable; los cambios se integran mediante Pull Requests.

## 1. Crear una rama

Partí de `main` actualizado y usá una rama corta con un prefijo que indique el tipo de cambio:

```bash
git switch main
git pull --ff-only
git switch -c docs/actualizar-guia-git
```

Prefijos permitidos:

- `feat/`: nueva funcionalidad.
- `fix/`: corrección.
- `docs/`: documentación.
- `chore/`: mantenimiento.

Usá nombres en minúsculas, separados por guiones y enfocados en un único cambio.

## 2. Guardar cambios en commits

Hacé commits pequeños y coherentes. Usá Conventional Commits con el formato:

```text
tipo: descripción breve en imperativo y minúsculas
```

Tipos habituales: `feat`, `fix`, `docs`, `test`, `refactor` y `chore`.

Ejemplos:

```text
docs: documentar el flujo de pull requests
feat: agregar consulta de operaciones
fix: validar el identificador de activo
```

Antes de confirmar un cambio, revisá qué vas a incluir:

```bash
git status
git diff
git diff --cached
```

No agregues secretos, credenciales ni datos personales o financieros reales al repositorio.

## 3. Abrir un Pull Request

Publicá la rama y abrí un Pull Request con destino `main`:

```bash
git push -u origin docs/actualizar-guia-git
```

En la descripción del Pull Request incluí el propósito, los cambios principales y las verificaciones realizadas. Revisá el diff completo y atendé los comentarios antes de integrar.

Antes de solicitar revisión, ejecutá las verificaciones pertinentes al cambio y confirmá que no haya archivos o datos sensibles incluidos. No se presupone que haya CI o protecciones de rama configuradas.

## 4. Integrar y limpiar

Una vez aprobado, integrá el Pull Request en `main` usando la opción de merge disponible en GitHub. Luego actualizá la copia local y eliminá la rama ya integrada:

```bash
git switch main
git pull --ff-only
git branch -d docs/actualizar-guia-git
```
