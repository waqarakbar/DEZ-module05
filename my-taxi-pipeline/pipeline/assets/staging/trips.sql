/* @bruin

name: staging.trips
type: duckdb.sql

depends:
  - ingestion.trips
  - ingestion.payment_lookup

materialization:
  type: table
  strategy: time_interval
  incremental_key: pickup_datetime
  time_granularity: timestamp

columns:
  - name: trip_id
    type: VARCHAR
    description: Unique identifier for the trip
    primary_key: true
    nullable: false
    checks:
      - name: not_null
      - name: unique
  - name: pickup_datetime
    type: TIMESTAMP
    description: The pickup datetime of the trip
    checks:
      - name: not_null
  - name: dropoff_datetime
    type: TIMESTAMP
    description: The dropoff datetime of the trip
    checks:
      - name: not_null
  - name: trip_distance
    type: FLOAT
    description: The distance of the trip
    checks:
      - name: non_negative
  - name: trip_duration
    type: FLOAT
    description: The duration of the trip
  - name: trip_fare
    type: FLOAT
    description: The fare of the trip
  - name: trip_tip
    type: FLOAT
    description: The tip of the trip
    checks:
      - name: non_negative
  - name: trip_taxi
    type: FLOAT
    description: The taxi of the trip
  - name: trip_total
    type: FLOAT
    description: The total amount of the trip
  - name: payment_type_name
    type: VARCHAR
    description: The decoded payment type of the trip

custom_checks:
  - name: ensure_dropoff_after_pickup
    description: Dropoff must happen after pickup
    query: |
      SELECT count(*)
      FROM staging.trips
      WHERE dropoff_datetime < pickup_datetime
    value: 0

@bruin */

SELECT 
    MD5(CAST(t.pickup_datetime AS VARCHAR) || CAST(t.dropoff_datetime AS VARCHAR) || CAST(t.trip_distance AS VARCHAR)) AS trip_id,
    t.pickup_datetime,
    t.dropoff_datetime,
    t.trip_distance,
    t.trip_duration,
    t.trip_fare,
    t.trip_tip,
    t.trip_taxi,
    t.trip_total,
    COALESCE(p.payment_type_name, 'unknown') AS payment_type_name
FROM ingestion.trips t
LEFT JOIN ingestion.payment_lookup p ON t.trip_payment_type = p.payment_type_id
WHERE t.pickup_datetime >= '{{ start_datetime }}'
  AND t.pickup_datetime < '{{ end_datetime }}'
