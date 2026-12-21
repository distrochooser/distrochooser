# 44. variants

Date: 2026-12-21

## Status

Accepted

## Context

Some Distributions have editions, which have a different focus.

To cover them, there are multiple approaches possible:

1. Separate Choosables: 

- Easiest
- Redundant mapping
- Bloats matrix

2. Variants

- More complex
- Related models `ChoosableMeta`, `Assignment` need a `variant` flag, to identify for what it is ued. Also, there must be an "all" mode.
- Less mapping

## Decision

Following models retrieve a variant flag:

- `ChoosableMeta` 
- `Assignment`
- `Choosable`

If a `Choosable` has a set of variants defined, when calling `get_choosables()` of the `ResultListWidgets` they are getting "split" using `Choosable.derive_variants()`:

- Copy of the model instance (which will never be saved!)
- Set of the `virtual_variant` flag, which is a property, not a field, to allow the `Choosable` to identify that it's a variant
- Setting of a `catalogue_id` to make that unique


## Consequences

- `ChoosableMeta` are now also controlling the coloring, therefore `bg_color` and `fg_color`are only properties now.
- Outgoing links still refer to the "original" choosable, rather than it's variants. The variant info will be lost for now.
- `get_choosables` used `choosable.pk`, which is now not unique-ish in this scope. This methoid was moved to the `catalogue_id`, which is unique even for the variant choosables.