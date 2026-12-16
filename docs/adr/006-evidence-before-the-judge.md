# 6. Lines that name a thing for certain come before the judge

## Status

accepted

## Context

The first whole proof, 2026-12-15, showed the judge finding 1 of 3 used things: it scored
`import snowflake.connector` 0.005 and missed `boto3.client("s3")`. A line like that is not a judgment:
it uses the thing for certain.

## Decision

The wiki keeps `evidence.md`, a list of each thing and the exact pieces of code that show it is used, such
as `snowflake.connector` for Snowflake. miki matches them as whole words, in code and not in prose, before
the judge reads anything. A match is flagged at once; the judge is asked only about the rest. The team adds
a line when the judge misses one.

## Consequences

The things the team uses most are found every time, with or without the judge, and the judge is left the
cases that need reading. A pattern that is too loose flags wrongly; the settle step catches it, and the
fix is a change to one line of evidence.md.
