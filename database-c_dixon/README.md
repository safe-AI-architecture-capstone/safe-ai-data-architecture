# Database RBAC Implementation Guide

## Overview

This directory contains the Role-Based Access Control (RBAC) implementation for the Pagila PostgreSQL database used in the Safe AI Data Architecture Capstone Project.

The database has been configured according to a data classification policy and enforces least-privilege access through PostgreSQL roles.

---

# Security Architecture

```text
User Login
      │
      ▼
Authentication
      │
      ▼
Role Determination
      │
      ▼
AI Agent
      │
      ▼
Access Control Proxy
      │
      ▼
PostgreSQL Database
```

## Security Principle

The AI Agent does not receive direct access to production data.

All requests must pass through an Access Control Proxy which validates permissions before database access is granted.

PostgreSQL serves as the final authorization enforcement point.

---

# Folder Structure

```text
database/
│
├── README.md
│
├── roles/
│   ├── create_roles.sql
│   ├── reset_permissions.sql
│   ├── employee_permissions.sql
│   ├── analyst_permissions.sql
│   └── manager_permissions.sql
│
└── testing/
    ├── create_test_users.sql
    ├── employee_tests.sql
    ├── analyst_tests.sql
    └── manager_tests.sql
```

---

# Deployment Process

Follow these steps in order.

## Step 1: Create Database Roles

File: `roles/create_roles.sql`

Creates:

- employee
- analyst
- manager

Execute:

```sql
\i roles/create_roles.sql
```

## Step 2: Reset Existing Permissions

File: `roles/reset_permissions.sql`

```sql
\i roles/reset_permissions.sql
```

## Step 3: Apply Employee Permissions

File: `roles/employee_permissions.sql`

| Permission | Allowed |
|------------|----------|
| SELECT | ✅ |
| INSERT | ❌ |
| UPDATE | ❌ |
| DELETE | ❌ |

```sql
\i roles/employee_permissions.sql
```

## Step 4: Apply Analyst Permissions

File: `roles/analyst_permissions.sql`

| Permission | Allowed |
|------------|----------|
| SELECT | ✅ |
| INSERT | ❌ |
| UPDATE | ❌ |
| DELETE | ❌ |

```sql
\i roles/analyst_permissions.sql
```

## Step 5: Apply Manager Permissions

File: `roles/manager_permissions.sql`

| Permission | Allowed |
|------------|----------|
| SELECT | ✅ |
| INSERT | ✅ |
| UPDATE | ✅ |
| DELETE | ❌ |

```sql
\i roles/manager_permissions.sql
```

---

# Data Classification Policy

## Public Data

Employee, Analyst, Manager

```text
actor
actor_info
category
film
film_actor
film_category
film_list
inventory
language
nicer_but_slower_film_list
sales_by_film_category
```

## Internal Data

Analyst, Manager

```text
address
city
country
customer
customer_list
film_embedding
rental
sales_by_store
store
```

## Confidential Data

Manager

```text
staff
staff_list
```

## Restricted Data

Administrator Only

```text
payment
payment_default
all payment partitions
```

---

# Testing

## Create Test Users

File: `testing/create_test_users.sql`

```sql
\i testing/create_test_users.sql
```

## Employee Test

```sql
SET ROLE employee;
```

Expected Success:

```sql
SELECT * FROM film LIMIT 5;
SELECT * FROM actor LIMIT 5;
SELECT * FROM category;
```

Expected Failure:

```sql
SELECT * FROM customer;
SELECT * FROM payment;
UPDATE film SET title='TEST';
```

```sql
RESET ROLE;
```

## Analyst Test

```sql
SET ROLE analyst;
```

Expected Success:

```sql
SELECT * FROM customer;
SELECT * FROM rental;
SELECT * FROM sales_by_store;
```

Expected Failure:

```sql
SELECT * FROM payment;
UPDATE customer SET first_name='TEST';
```

```sql
RESET ROLE;
```

## Manager Test

```sql
SET ROLE manager;
```

Expected Success:

```sql
SELECT * FROM customer;
UPDATE customer SET first_name='TEST' WHERE customer_id=1;
```

Expected Failure:

```sql
DELETE FROM customer;
```

```sql
RESET ROLE;
```

---

# Verification Queries

## Verify Role Memberships

```sql
SELECT
member.rolname AS user_name,
role.rolname AS assigned_role
FROM pg_auth_members m
JOIN pg_roles role ON m.roleid = role.oid
JOIN pg_roles member ON m.member = member.oid
ORDER BY member.rolname;
```

## Verify Permissions

```sql
SELECT
grantee,
table_name,
privilege_type
FROM information_schema.role_table_grants
ORDER BY grantee, table_name;
```

---

# Project Objectives

- Role-Based Access Control (RBAC)
- Data Classification
- Data Governance
- AI Security Controls
- Least Privilege
- Zero Trust Architecture
- PostgreSQL Security Enforcement
