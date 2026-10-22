CREATE USER employee_test
WITH PASSWORD 'Employee123';

GRANT employee TO employee_test;



CREATE USER analyst_test
WITH PASSWORD 'Analyst123';

GRANT analyst TO analyst_test;



CREATE USER manager_test
WITH PASSWORD 'Manager123';

GRANT manager TO manager_test;