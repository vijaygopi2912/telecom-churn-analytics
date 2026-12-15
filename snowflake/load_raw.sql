-- EXAMPLE ONLY: not yet run on Snowflake.
-- Every column is text, the same as the local build. dbt sets the types in staging.
create database if not exists telecom;
create schema if not exists telecom.raw;
create schema if not exists telecom.analytics;
create warehouse if not exists learning_wh warehouse_size = 'XSMALL' auto_suspend = 60 auto_resume = true;

use schema telecom.raw;
create or replace table customers (customer_id varchar, signup_date varchar, cancel_date varchar, emirate varchar, contract_type varchar, payment_method varchar);
create or replace table plans (plan_id varchar, plan_name varchar, product varchar, monthly_fee_aed varchar, typical_data_gb varchar);
create or replace table bills (bill_id varchar, customer_id varchar, bill_month varchar, plan_id varchar, amount_aed varchar, due_date varchar);
create or replace table payments (bill_id varchar, paid_date varchar, amount_aed varchar);
create or replace table usage (customer_id varchar, usage_month varchar, data_gb varchar, voice_minutes varchar, outage_minutes varchar);
create or replace table complaints (complaint_id varchar, customer_id varchar, opened_date varchar, resolved_date varchar, category varchar);
create or replace table offers (offer_id varchar, customer_id varchar, offer_date varchar, offer_type varchar, credit_aed varchar, accepted varchar);
