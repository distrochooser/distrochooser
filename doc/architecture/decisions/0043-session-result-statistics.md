# 43. session result statistics

Date: 2026-12-13

## Status

Accepted

## Context

The databases stores a set of `FacetteSelections` per `Session`, which represent the final state of the session itself.

Intermediate session and statistical information if the user e. g. "refines" answers are getting lost.

## Decision

Add a `SessionResult` entity, which is created per call of `get_choosables` of the `ResultListWidget`, therefore per display of result. 

A `Session` can have multiple `SessionResults`.

The `SessionResult` stored the amount of `Choosables` with at least one assignment and the given `FacetteSelections` at this moment.

## Consequences

The `v6_statistics` call was extended to feature average data on this fields. The average base is her the amount of `SessionResults`, not `Session`, as these might not be acknowledged.