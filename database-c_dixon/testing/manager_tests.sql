SET ROLE manager;

#should work
SELECT * FROM customer;

UPDATE customer
SET first_name = 'TEST'
WHERE customer_id = 1;

#should work too
INSERT INTO rental (
    rental_date,
    inventory_id,
    customer_id,
    staff_id
)
VALUES (
    NOW(),
    1,
    1,
    1
);

#should fail
DELETE FROM customer;

#exit USER
RESET ROLE;