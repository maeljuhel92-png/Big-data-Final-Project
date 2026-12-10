select * from {{ ref('gold_pole_by_circuit') }} where pole_wins > eligible_races
