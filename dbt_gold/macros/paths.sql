{% macro bucket() %}{{ env_var('LAB_BUCKET_NAME', env_var('KUBERNETES_NAMESPACE')) }}{% endmacro %}
{% macro silver(table) %}read_parquet('s3://{{ bucket() }}/f1/silver/{{ table }}/data.parquet'){% endmacro %}
{% macro gold(name) %}s3://{{ bucket() }}/f1/gold/{{ name }}.parquet{% endmacro %}
