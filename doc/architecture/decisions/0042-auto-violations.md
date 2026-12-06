# 42. Auto Violations

Date: 2026-12-06

## Status

Accepted

## Context

Distrochooser has a strict policy to ignore several sites not desired to be crawled. Some bots ignore that.

## Decision

Based on a given `EntryPointChoice` configured in `AUTO_VIOLATION_CREATE`, an invalidated `Violation` is crated when a bot hits one of these pages directly.

The `Violation` is createda as invalidated to prevent auto blocking the wrong people.

## Consequences

Bots with other entry points might slip throught.
Bots with spoofed UA might slip throught as a IP storing requires privacy policy changes.
The invalidation must be reviewed by hand.
There are no early imports in the `settings.py`, therefore names bust be used.

```
AUTO_VIOLATION_CREATE = ["CONTACT", "PRIVACY"]
```