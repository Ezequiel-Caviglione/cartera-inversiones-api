# Cartera de Inversiones Repository Setup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Preparar el repositorio público `cartera-inversiones-api` con documentación inicial sobre el proyecto y el flujo de trabajo con Git.

**Architecture:** Repositorio documental mínimo, sin código ni dependencias de aplicación. `README.md` presenta el proyecto y enlaza a la guía Git.

**Tech Stack:** Git, GitHub CLI (`gh`) si está instalado y autenticado, Markdown.

## Global Constraints

- El repositorio de GitHub se llamará `cartera-inversiones-api` y será público.
- El trabajo se organizará en ramas cortas y Pull Requests hacia `main`.
- Los mensajes de commit seguirán Conventional Commits.
- Esta etapa no implementa endpoints, no elige framework y no diseña el modelo de datos.

---

## File Structure

- `README.md` — introducción del portfolio/API, alcance provisional y enlaces a documentación.
- `docs/forma-de-trabajo-git.md` — flujo Git de uso diario, nombres de ramas, formato de commits, Pull Requests y merge.
- `docs/superpowers/specs/2026-12-05-cartera-inversiones-repo-design.md` — diseño aprobado; conservar las ediciones hechas por el usuario.

## Task 1: Crear el README y la guía Git

**Files:**
- Create: `README.md`
- Create: `docs/forma-de-trabajo-git.md`
- Modify: `docs/superpowers/specs/2026-12-05-cartera-inversiones-repo-design.md` (solo si hace falta corregir errores de numeración, sin revertir cambios del usuario)

- [ ] Escribir `README.md` en español con nombre, propósito como API de seguimiento de cartera ficticia, estado inicial documental, alcance actual y enlaces relativos a la guía Git y al diseño aprobado.
- [ ] Escribir `docs/forma-de-trabajo-git.md` como instrucciones ejecutables con estas convenciones:
  - `main` es la rama estable; los cambios se hacen en ramas `feat/`, `fix/`, `docs/` o `chore/` con nombres cortos en minúsculas separados por guiones.
  - Actualizar `main` y crear la rama de trabajo desde ella.
  - Commits atómicos con formato `tipo: descripción` en imperativo y minúsculas; tipos documentados: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`.
  - Antes de publicar: revisar diff, ejecutar las verificaciones pertinentes y confirmar que no se incluyeron secretos ni datos reales.
  - Publicar la rama y abrir Pull Request a `main`, describiendo propósito, cambios y verificación; revisar el diff y resolver observaciones antes del merge.
  - Tras el merge, actualizar `main` y borrar la rama integrada.
- [ ] Revisar manualmente enlaces Markdown y confirmar que la guía no presuponga CI o protecciones de rama aún no configuradas.

## Task 2: Publicar el repositorio en GitHub

**Files:**
- Modify: configuración Git local en el árbol del proyecto (remoto `origin`; rama `main`)

- [ ] Revisar el estado y el historial (`git status`, `git diff`, `git log --oneline -10`) para preservar los cambios existentes del usuario.
- [ ] Asegurar que la rama local se llama `main`.
- [ ] Crear un commit Conventional Commits con los documentos iniciales y los cambios del spec aprobados.
- [ ] Verificar la autenticación de GitHub CLI con `gh auth status`. Si `gh` no está disponible o no hay sesión, detener la publicación y solicitar al usuario que complete autenticación; no incluir credenciales en archivos ni comandos registrados.
- [ ] Crear un repositorio público llamado `cartera-inversiones-api`, añadirlo como `origin` y publicar la rama `main` con `gh repo create cartera-inversiones-api --public --source . --remote origin --push`.
- [ ] Verificar el remoto con `git remote -v` y confirmar el repo publicado con `gh repo view --json nameWithOwner,url,visibility`.

## Final Verification

- [ ] `git status --short` muestra el árbol limpio.
- [ ] `git log --oneline -5` muestra commits con formato Conventional Commits.
- [ ] El README y la guía Git están en GitHub y los enlaces relativos apuntan a archivos existentes.
- [ ] `gh repo view --json nameWithOwner,url,visibility` confirma nombre `cartera-inversiones-api` y visibilidad `PUBLIC`.
