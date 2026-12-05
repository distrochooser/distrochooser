# 41. glossary

Date: 2026-12-05

## Status

Accepted

## Context

Some terms are confusing for the user.

## Decision

Users need a feature do describe words/ terms they are not familiar with. Therefore, `LanguageTranslation` uses the new `Glossary` model to inject descriptions to a small popup into the UI. The `Glossary` moidel has it's own key/ value pair and is extended by links. The links are managed similar to the `ChoosableMeta.Website` as a comma-separated list. Therefore, links are shimmed using the `getExternalLink` functionality.

## Consequences

Facettes use a `noclick` prop here as otherwise the facette gets selected when the user clicks on the glossary link.