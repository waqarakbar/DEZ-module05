/* @bruin

name: reports.trips_report
type: duckdb.sql

depends:
  - staging.trips

materialization:
  type: table
  strategy: time_interval
  incremental_key: report_date
  time_granularity: date

columns:
  - name: report_date
    type: DATE
    description: The date of the report
    primary_key: true
  - name: payment_type_name
    type: VARCHAR
    description: The payment type
    primary_key: true
  - name: total_trips
    type: BIGINT
    description: The total number of trips for the payment type on the given date
    checks:
      - name: non_negative
  - name: total_distance
    type: FLOAT
    description: Total distance travelled
  - name: total_fare
    type: FLOAT
    description: Total fare amount
  - name: total_tip
    type: FLOAT
    description: Total tip amount

@bruin */

SELECT 
    CAST(pickup_datetime AS DATE) AS report_date,
    payment_type_name,
    COUNT(*) AS total_trips,
    SUM(trip_distance) AS total_distance,
    SUM(trip_fare) AS total_fare,
    SUM(trip_tip) AS total_tip
FROM staging.trips
WHERE pickup_datetime >= '{{ start_datetime }}'
  AND pickup_datetime < '{{ end_datetime }}'
GROUP BY 
    CAST(pickup_datetime AS DATE),
    payment_type_name
