{{ config(materialized='external', location=gold('gold_pole_by_circuit')) }}
select circuitId, circuit_name, country,
       count(*) as eligible_races,
       sum(pole_won) as pole_wins,
       round(sum(pole_won) * 1.0 / count(*), 4) as win_rate
from {{ ref('fct_pole_races') }}
group by circuitId, circuit_name, country
order by eligible_races desc
