{%- set approved_columns = var('warehouse_projection_columns') -%}
{%- if approved_columns is string or approved_columns is mapping or approved_columns is not sequence or not approved_columns -%}
  {{ exceptions.raise_compiler_error('warehouse_projection_columns must be a non-empty list') }}
{%- endif -%}
{%- set names = [] -%}
{%- for column in approved_columns -%}
  {%- if column is not string or not modules.re.fullmatch('[a-z][a-z0-9_]{0,62}', column) or column in names -%}
    {{ exceptions.raise_compiler_error('warehouse_projection_columns contains an invalid or repeated name') }}
  {%- endif -%}
  {%- do names.append(column) -%}
{%- endfor -%}

select
{% for column in names -%}
    {{ adapter.quote(column) }}{{ ',' if not loop.last }}
{% endfor -%}
from {{ source('reviewed_warehouse', 'warehouse_input') }}
