# Convenciones de Documentacion

Ultima actualizacion: 03/12/2026

Este documento define el formato recomendado para mantener uniformidad en todos los archivos `.md` de `docs/`.

## 1. Estructura base

Cada documento debe seguir, cuando aplique, esta estructura:

1. Titulo (`# ...`) claro y sin emojis.
2. Objetivo o alcance (`## Objetivo`).
3. Contenido principal en secciones numeradas o por bloques funcionales.
4. Pasos de uso o validacion (si es guia operativa).
5. Referencias o enlaces relacionados.

## 2. Titulos y secciones

- Usar `#`, `##`, `###` en orden jerarquico.
- Evitar estilos visuales decorativos (ASCII art, separadores excesivos).
- Evitar prefijos con iconos en cabeceras.
- Mantener nombres cortos y descriptivos.

## 3. Bloques de codigo

- Usar bloques fenced con lenguaje:
  - `powershell` para comandos Windows.
  - `bash` para comandos shell genericos.
  - `python` para ejemplos de codigo.
  - `text` para salidas esperadas o URLs.
- No envolver documentos completos en bloques ` ```markdown `.
- Incluir solo comandos validos en el repo actual.

## 4. Tono y redaccion

- Mantener un tono directo, claro y consistente.
- En documentacion de usuario, priorizar lenguaje funcional y evitar requisitos o detalles de administracion que el usuario web no necesita.
- En documentacion tecnica, usar la terminologia estable del proyecto:
  - `trading_engine/`
  - `scenarios/BacktestWeb/`
  - `launch_strategy()`
  - `ejecutar_backtest()`
- Evitar lenguaje ambiguo o excesivamente promocional.

## 5. Enlaces y rutas

- Preferir enlaces relativos dentro de `docs/`.
- Verificar que los enlaces apunten a archivos existentes.
- Usar rutas reales del proyecto (evitar rutas antiguas o movidas).

## 6. Documentos historicos

Cuando un archivo sea historico (snapshot, plan viejo, resumen cerrado), incluir al inicio:

```markdown
> Documento historico (fecha/contexto).
> Ver estado actual en `docs/ARCHITECTURE.md`.
```

## 7. Plantillas recomendadas

### 7.1 Guia operativa

```markdown
# Titulo de la guia

## Objetivo
...

## Requisitos
...

## Pasos
1. ...
2. ...

## Validacion
...

## Problemas frecuentes
...
```

### 7.2 Diagnostico/Fix

```markdown
# Titulo del diagnostico o fix

## Problema
...

## Causa raiz
...

## Solucion aplicada
...

## Validacion
...

## Conclusion
...
```

## 8. Clasificacion por audiencia

Cada documento debe identificarse como uno de estos dos tipos:

- **Usuario**: documentacion funcional orientada exclusivamente a operar la interfaz web. En el modelo actual, el documento principal visible al usuario normal es `docs/User/MANUAL_USUARIO_TRADINGCORE.md`, complementado por las ayudas contextuales de la UI.
- **Admin / tecnica**: README tecnico, arquitectura, API, guias tecnicas, planes, resumenes, diagnosticos, manual operativo y meta-documentacion. Es visible solo para administradores desde el explorador web.

Esta clasificacion debe mantenerse alineada con:

- `scenarios/BacktestWeb/file_handler.py` (`DOCS_ALLOWED_FOR_USER` e `is_docs_path_allowed`);
- `docs/README.md`;
- los tests de autorizacion documental por rol.

## 9. Definition of Done documental

Todo cambio funcional debe revisar, antes de darse por cerrado, si requiere actualizar ayuda contextual, documentacion de usuario, documentacion tecnica y/o tests. Checklist de referencia:

```text
[ ] Codigo implementado
[ ] Tests añadidos o actualizados
[ ] Tests existentes superados
[ ] Ayuda contextual añadida si tiene interfaz
[ ] Manual de usuario actualizado
[ ] Documentacion admin/tecnica actualizada si procede
[ ] Documento vivo de impacto funcional actualizado (`docs/Summaries/IMPACTO_FUNCIONAL_EVOLUCION_TRADINGCORE.md`)
[ ] README actualizado si cambia arquitectura
[ ] Verificacion funcional realizada
[ ] Commit realizado
[ ] Tag/checkpoint cuando corresponda
```

## 10. Archivos canonicos de referencia

- Manual de usuario vigente: `docs/User/MANUAL_USUARIO_TRADINGCORE.md`
- Arquitectura vigente y referencia canonica tecnica: `docs/ARCHITECTURE.md`
- Navegacion general: `docs/README.md`

## 11. Desarrollo incremental y continuidad

La planificación canónica está en [ROADMAP.md](../Plans/ROADMAP.md). Trabajar por incrementos pequeños y útiles con ID estable; acordar alcance y aceptación antes de implementar. Registrar pausa y próxima acción, dependencias y estado de despliegue; cambiar prioridades sin perder trabajo pendiente. Actualizar [handoff](../PROJECT_HANDOFF.md), plan e impacto funcional al cerrar o pausar; arquitectura si cambian contratos. Revisar ayudas y manual de usuario cuando proceda. Validar en ENVY antes de considerar producción; commit, merge, tag y push requieren autorización cuando corresponda. Ningún cambio de documentación altera por sí solo permisos de acceso.
