SET ROLE analyst;
#should work
SELECT * FROM customer LIMIT 5;

SELECT * FROM rental LIMIT 5;

SELECT * FROM sales_by_store;

#should fail
SELECT * FROM payment;

SELECT * FROM staff;

UPDATE customer
SET first_name = 'TEST';

RESET ROLE;
