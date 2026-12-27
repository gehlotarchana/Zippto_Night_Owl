-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
SELECT COUNT(*) AS delivered_orders
FROM orders_delivered;

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked.
SELECT
    city,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank
FROM v_order_economics
WHERE since_launch = TRUE
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3: Share of orders since launch that are night orders (%).
SELECT
    ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_order_share_pct,
    SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders
FROM v_order_economics
WHERE since_launch = TRUE;

-- Q4: Average order value (GMV) of night and day orders since launch.
SELECT
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS hour_band,
    ROUND(AVG(gmv), 2) AS avg_order_value_gmv
FROM v_order_economics
WHERE since_launch = TRUE
GROUP BY is_night;

-- Q5: On-time % (delivered within promised minutes) for night and day since launch.
SELECT
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS hour_band,
    ROUND(100.0 * SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct
FROM v_order_economics
WHERE since_launch = TRUE
GROUP BY is_night;

-- Q6: Contribution margin per order for night and day since launch
-- (includes fixed night store cost of INR 2,300/store/night for all night-enabled stores,
-- even store-nights with zero orders).
WITH night_store_cost AS (
    SELECT COUNT(*) * 2300.00 AS total_night_store_cost
    FROM stores s
    CROSS JOIN generate_series('2026-09-28'::date, '2026-11-22'::date, '1 day'::interval) d
    WHERE s.night_enabled = TRUE
),
summary AS (
    SELECT
        is_night,
        COUNT(*) AS orders,
        SUM(net_revenue - rider_cost_per_order - packaging_cost) AS variable_cm
    FROM v_order_economics
    WHERE since_launch = TRUE
    GROUP BY is_night
)
SELECT
    CASE WHEN s.is_night THEN 'Night' ELSE 'Day' END AS hour_band,
    s.orders,
    ROUND(
        (s.variable_cm - CASE WHEN s.is_night THEN n.total_night_store_cost ELSE 0 END) / s.orders,
        2
    ) AS contribution_margin_per_order
FROM summary s
CROSS JOIN night_store_cost n;

-- Q7: Which city has the most negative contribution margin per night order?
WITH city_store_cost AS (
    SELECT
        s.city,
        COUNT(*) * 2300.00 AS store_cost
    FROM stores s
    CROSS JOIN generate_series('2026-09-28'::date, '2026-11-22'::date, '1 day'::interval) d
    WHERE s.night_enabled = TRUE
    GROUP BY s.city
),
city_night_orders AS (
    SELECT
        city,
        COUNT(*) AS orders,
        SUM(net_revenue - rider_cost_per_order - packaging_cost) AS variable_cm
    FROM v_order_economics
    WHERE since_launch = TRUE AND is_night = TRUE
    GROUP BY city
)
SELECT
    o.city,
    o.orders,
    ROUND((o.variable_cm - c.store_cost) / o.orders, 2) AS cm_per_night_order
FROM city_night_orders o
JOIN city_store_cost c ON o.city = c.city
ORDER BY cm_per_night_order ASC;

-- Q8: Night repeat rate (% of customers with 1+ night order who placed 2 or more).
WITH cust_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM v_order_economics
    WHERE since_launch = TRUE AND is_night = TRUE
    GROUP BY customer_id
)
SELECT
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    COUNT(*) AS total_night_customers
FROM cust_night_orders;

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day since launch.
SELECT
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS hour_band,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct,
    ROUND(SUM(refund_amount), 2) AS total_refunded_gmv,
    ROUND(SUM(gmv), 2) AS total_gmv
FROM v_order_economics
WHERE since_launch = TRUE
GROUP BY is_night;

-- Q10 & Q11: Logged during Python cleaning of raw orders.csv
-- Q10 (Duplicate order rows removed): 3,702
-- Q11 (Raw rows stamped in UTC):      102,224

-- Q12: Experiment — night orders per assigned user (free_delivery vs control) & % lift.
WITH exp_metrics AS (
    SELECT
        e.experiment_group,
        COUNT(DISTINCT e.customer_id) AS assigned_users,
        COUNT(o.order_id) AS night_orders,
        COUNT(o.order_id)::numeric / COUNT(DISTINCT e.customer_id) AS orders_per_user
    FROM experiment_assignment e
    LEFT JOIN v_order_economics o
        ON e.customer_id = o.customer_id
       AND o.since_launch = TRUE
       AND o.is_night = TRUE
    GROUP BY e.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    night_orders,
    ROUND(orders_per_user, 4) AS orders_per_assigned_user,
    ROUND(
        100.0 * (
            MAX(CASE WHEN experiment_group = 'free_delivery' THEN orders_per_user END) OVER ()
            - MAX(CASE WHEN experiment_group = 'control' THEN orders_per_user END) OVER ()
        ) / MAX(CASE WHEN experiment_group = 'control' THEN orders_per_user END) OVER (),
        2
    ) AS lift_pct
FROM exp_metrics
ORDER BY experiment_group DESC;
