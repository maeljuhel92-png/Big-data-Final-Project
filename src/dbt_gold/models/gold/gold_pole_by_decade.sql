{{ config(materialized='external', location=gold('gold_pole_by_decade')) }}
select decade,
       count(*) as eligible_races,
       sum(pole_won) as pole_wins,
       round(sum(pole_won) * 1.0 / count(*), 4) as win_rate
from {{ ref('fct_pole_races') }}
group by decade
order by decade
