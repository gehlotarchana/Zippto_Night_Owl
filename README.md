
# Zippto Night Owl — Profitability & Experiment Analysis

An end-to-end data analytics project evaluating **Zippto Night Owl** (`00:00–03:59 IST`), covering raw data cleaning and auditing in **Python**, unit economics and 12 business questions in **PostgreSQL**, statistical A/B test validation in **Python**, and an interactive **Power BI** dashboard.

---

## Executive Summary

* **Unit Economics:** Night orders (`00:00–03:59 IST`) are unprofitable across all 4 cities after allocating fixed night store overhead (`₹2,300/store/night`), with **Hyderabad (`₹-52.14`/order)** and **Gurugram (`₹-50.65`/order)** losing the most.
* **Demand Quality:** **`85.72%`** of night customers (`7,687 / 8,968`) placed 2 or more night orders since launch, though night refund rates are **50% higher** (`2.72%` vs. `1.81%` during the day).
* **Free-Delivery Experiment:** Blanket free delivery lifted order frequency by **`+14.85%`** overall, but had **no significant impact on conversion or AOV**, **destroyed `₹12.48` of variable margin per user (`-30.96%`)**, and decayed from **`+36.57%` in Week 1** to **`-0.03%` by Week 8**.
* **Recommendation:** End blanket free delivery, pause night hours in Hyderabad and Gurugram, and keep Bengaluru (`₹-1.77`/order) and Mumbai (`₹-9.41`/order) open under margin-optimization targets.

---

## Repository Contents

| File | Description |
| :--- | :--- |
| `01_clean_data.py` | Cleans raw `orders.csv` (removes `3,702` duplicate rows, converts `102,224` UTC timestamps to IST, filters test rows, and handles `-R` refund suffixes). |
| `02_answer_12_questions.sql` | PostgreSQL queries answering all 12 business questions (`Q1–Q12`), plus optional `orders_raw` audit queries for `Q10` and `Q11`. |
| `03_experiment_analysis.py` | A/B test readout including SRM/Chi-Square randomization checks, p-values, 95% confidence intervals, and Week 1–8 novelty effect tracking. |
| `m4_weekly_lift.png` | Chart showing weekly % lift decay for the `free_delivery` experiment vs. `control`. |
| `Zippto_Night_Owl.pbix` | Interactive Power BI dashboard connected to PostgreSQL (`v_order_economics`). |
| `Zippto_Night_Owl.pdf` | Exported PDF snapshot of the Power BI dashboard (included since public tenant embed codes are admin-restricted). |
| `CFO_Memo_and_AI_Judgment.pdf` | 1-page CFO decision memo (`M6`) and AI Judgment & Verification write-up (`M7`). |

---

## Key Verified Results

### Contribution Margin per Night Order (Since Launch: 28 Sep – 22 Nov 2026)
| City | Night Orders | CM / Night Order |
| :--- | :---: | :---: |
| **Hyderabad** | 5,061 | **₹-52.14** |
| **Gurugram** | 5,239 | **₹-50.65** |
| **Mumbai** | 8,973 | **₹-9.41** |
| **Bengaluru** | 10,070 | **₹-1.77** |

### A/B Experiment Readout (`free_delivery` vs. `control`)
* **SRM Check:** `21,098` vs. `20,902` ($\chi^2 = 0.9147$, $p = 0.3389$) — **Passed**
* **City Balance Check:** $\chi^2 = 2.4062$, $p = 0.4925$ — **Passed**
* **Conversion Rate:** `21.53%` vs. `21.18%` (`+1.67%`, $p = 0.377$) — Not significant
* **Frequency (orders/user):** `0.7467` vs. `0.6501` (**`+14.85%`**, $p = 1.66 \times 10^{-10}$) — Significant
* **AOV (GMV/night order):** `₹475.54` vs. `₹474.54` (`+0.21%`, $p = 0.707$) — Not significant
* **Variable Margin / user:** `₹27.82` vs. `₹40.30` (**`-₹12.48` / `-30.96%`**, $p = 5.50 \times 10^{-48}$) — Significant (Worse)

---

## Tools & Tech Stack
* **Data Cleaning & Statistics:** Python (`pandas`, `numpy`, `scipy`, `matplotlib`)
* **Data Modeling & SQL:** PostgreSQL (`pgAdmin`)
* **Visualization:** Power BI Desktop & Power BI Service (DAX)
