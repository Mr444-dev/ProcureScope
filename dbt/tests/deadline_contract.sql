-- Reject both false positives and silent loss of eligible records.
with expected as (
    select notice_key from {{ ref('stg_source_notices') }}
    where publication_date <= deadline and deadline >= current_date
), reported as (
    select notice_key from {{ ref('mart_upcoming_deadlines') }}
)
select * from expected full outer join reported using (notice_key)
where expected.notice_key is null or reported.notice_key is null
