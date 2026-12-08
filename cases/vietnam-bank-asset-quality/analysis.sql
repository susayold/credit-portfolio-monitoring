-- All analysis amounts are integer VND, preserving the precision of each PDF. This defines the comparison grain.
CREATE VIEW loan_quality AS
SELECT s.*,
       group1 + group2 + group3 + group4 + group5 AS five_groups,
       group3 + group4 + group5 AS npl,
       general_allowance + specific_allowance AS core_allowance,
       group1 + group2 + group3 + group4 + group5 + loans_outside_groups - gross_loans AS loan_gap,
       general_allowance + specific_allowance + other_allowance - total_allowance AS allowance_gap
FROM snapshots AS s;

-- Show structurally comparable metrics while preserving the reported gross balance.
CREATE VIEW trend_base AS
SELECT q.*,
       lag(as_of) OVER bank_period AS prior_as_of,
       lag(npl) OVER bank_period AS prior_npl,
       lag(five_groups) OVER bank_period AS prior_five_groups,
       lag(group2) OVER bank_period AS prior_group2
FROM loan_quality AS q
WINDOW bank_period AS (PARTITION BY ticker, comparison_scope ORDER BY as_of);

CREATE VIEW flow_check AS
SELECT f.*,
       opening + charge_net - utilisation + other_signed AS reconstructed,
       opening + charge_net - utilisation + other_signed - closing AS residual
FROM provision_flows AS f;
