"""@bruin
name: ingestion.trips
type: python
image: python:3.11
connection: duckdb-default

materialization:
  type: table
  strategy: append

columns:
  - name: pickup_datetime
    type: TIMESTAMP
    description: The pickup datetime of the trip
  - name: dropoff_datetime
    type: TIMESTAMP
    description: The dropoff datetime of the trip
  - name: trip_distance
    type: FLOAT
    description: The distance of the trip
  - name: trip_duration
    type: FLOAT
    description: The duration of the trip
  - name: trip_fare
    type: FLOAT
    description: The fare of the trip
  - name: trip_tip
    type: FLOAT
    description: The tip of the trip
  - name: trip_taxi
    type: FLOAT
    description: The taxi of the trip
  - name: trip_total
    type: FLOAT
    description: The total of the trip
  - name: trip_payment_type
    type: VARCHAR
    description: The payment type of the trip
  - name: extracted_at
    type: TIMESTAMP
    description: The timestamp of extraction
@bruin"""

import os
import json
import pandas as pd
from datetime import datetime

def materialize():
    # Read environment variables Bruin provides
    start_date = os.environ.get("BRUIN_START_DATE")
    end_date = os.environ.get("BRUIN_END_DATE")
    bruin_vars = json.loads(os.environ.get("BRUIN_VARS", "{}"))
    taxi_types = bruin_vars.get("taxi_types", ["yellow", "green"])

    if not start_date or not end_date:
        return pd.DataFrame()

    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")

    # Generate the months to fetch based on date window
    months_to_fetch = set()
    current = start_dt
    while current <= end_dt:
        months_to_fetch.add((current.year, current.month))
        # increment month
        if current.month == 12:
            current = current.replace(year=current.year+1, month=1)
        else:
            current = current.replace(month=current.month+1)

    all_dfs = []
    
    for year, month in months_to_fetch:
        for taxi in taxi_types:
            url = f"https://d37ci6vzurychx.cloudfront.net/trip-data/{taxi}_tripdata_{year}-{month:02d}.parquet"
            try:
                df = pd.read_parquet(url)

                if taxi == "yellow":
                    df = df.rename(columns={
                        "tpep_pickup_datetime": "pickup_datetime",
                        "tpep_dropoff_datetime": "dropoff_datetime",
                        "fare_amount": "trip_fare",
                        "tip_amount": "trip_tip",
                        "mta_tax": "trip_taxi",
                        "total_amount": "trip_total",
                        "payment_type": "trip_payment_type"
                    })
                elif taxi == "green":
                    df = df.rename(columns={
                        "lpep_pickup_datetime": "pickup_datetime",
                        "lpep_dropoff_datetime": "dropoff_datetime",
                        "fare_amount": "trip_fare",
                        "tip_amount": "trip_tip",
                        "mta_tax": "trip_taxi",
                        "total_amount": "trip_total",
                        "payment_type": "trip_payment_type"
                    })
                
                # Check for needed columns
                expected_cols = ["pickup_datetime", "dropoff_datetime", "trip_distance", "trip_fare", "trip_tip", "trip_total", "trip_taxi", "trip_payment_type"]
                for col in expected_cols:
                    if col not in df.columns:
                        df[col] = pd.NA

                # Calculate trip_duration in minutes (FLOAT)
                df["pickup_datetime"] = pd.to_datetime(df["pickup_datetime"])
                df["dropoff_datetime"] = pd.to_datetime(df["dropoff_datetime"])
                df["trip_duration"] = (df["dropoff_datetime"] - df["pickup_datetime"]).dt.total_seconds() / 60.0

                # Ensure payment_type is string/varchar
                df["trip_payment_type"] = df["trip_payment_type"].astype(str)

                # Append to list
                cols_to_keep = expected_cols + ["trip_duration"]
                all_dfs.append(df[cols_to_keep])
            except Exception as e:
                print(f"Failed to load {url}: {e}")

    if not all_dfs:
         return pd.DataFrame(columns=["pickup_datetime", "dropoff_datetime", "trip_distance", "trip_duration", "trip_fare", "trip_tip", "trip_taxi", "trip_total", "trip_payment_type", "extracted_at"])

    final_df = pd.concat(all_dfs, ignore_index=True)

    # Filter with start and end datetimes
    start_time = pd.to_datetime(os.environ.get("BRUIN_START_DATETIME"))
    end_time = pd.to_datetime(os.environ.get("BRUIN_END_DATETIME"))
    
    if pd.notnull(start_time) and pd.notnull(end_time):
         if start_time.tzinfo and final_df["pickup_datetime"].dt.tz is None:
              start_time = start_time.tz_localize(None)
              end_time = end_time.tz_localize(None)
         elif start_time.tzinfo is None and final_df["pickup_datetime"].dt.tz is not None:
              start_time = start_time.tz_localize("UTC")
              end_time = end_time.tz_localize("UTC")

         final_df = final_df[(final_df["pickup_datetime"] >= start_time) & (final_df["pickup_datetime"] < end_time)]

    final_df["extracted_at"] = pd.Timestamp.utcnow().tz_localize(None)
    
    return final_df
