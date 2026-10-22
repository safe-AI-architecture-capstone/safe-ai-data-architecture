GRANT USAGE ON SCHEMA public TO manager;

GRANT SELECT ON ALL TABLES IN SCHEMA public
TO manager;

GRANT INSERT, UPDATE ON

customer,
inventory,
rental,
store

TO manager;