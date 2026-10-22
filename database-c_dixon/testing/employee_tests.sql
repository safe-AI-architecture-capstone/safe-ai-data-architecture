SET ROLE employee;
#should work
SELECT * FROM film LIMIT 5;

SELECT * FROM actor LIMIT 5;

SELECT * FROM category;

#should fail
SELECT * FROM customer;

SELECT * FROM payment;

UPDATE film
SET title = 'TEST';
#exit_role


RESET ROLE;