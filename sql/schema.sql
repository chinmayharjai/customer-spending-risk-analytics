-- Customer Spending & Risk Analytics — schema
-- Transactional model for retail banking spend analysis.

DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id      INTEGER PRIMARY KEY,
    signup_date      DATE        NOT NULL,
    age              INTEGER     NOT NULL,
    city             VARCHAR(64) NOT NULL,
    segment          VARCHAR(16) NOT NULL   -- retail | affluent | corporate
);

CREATE TABLE transactions (
    txn_id           BIGINT       PRIMARY KEY,
    customer_id      INTEGER      NOT NULL REFERENCES customers(customer_id),
    txn_date         DATE         NOT NULL,
    amount           NUMERIC(12,2) NOT NULL,
    category         VARCHAR(32)  NOT NULL,  -- groceries, travel, ...
    channel          VARCHAR(16)  NOT NULL,  -- pos, online, atm, upi
    is_flagged       SMALLINT     NOT NULL DEFAULT 0  -- fraud/AML flag
);

CREATE INDEX idx_txn_customer ON transactions(customer_id);
CREATE INDEX idx_txn_date     ON transactions(txn_date);
