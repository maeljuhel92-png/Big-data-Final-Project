{{ config(materialized='external', location=gold('fct_pole_races')) }}
with poles as (
    select raceId,
           count(*) as pole_entries,
           max(case when position = 1 then 1 else 0 end) as pole_won
    from {{ silver('results') }}
    where grid = 1
    group by raceId
)
select ra.raceId, ra.year, (ra.year // 10) * 10 as decade,
       ra.circuitId, c.name as circuit_name, c.country,
       p.pole_entries, p.pole_won
from poles p
join {{ silver('races') }} ra on ra.raceId = p.raceId
join {{ silver('circuits') }} c on c.circuitId = ra.circuitId
where ra.year <= 2024
