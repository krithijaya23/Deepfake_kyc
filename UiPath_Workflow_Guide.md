# UiPath workflow – build guide (Step 4 & 5 of the synopsis)

Build in **UiPath Studio (Community Edition is free)** → New Project → **Process** (Windows or Cross-platform).
`uipath_sim.py` does exactly the same thing in Python, so you can compare behaviour.

## What the robot does
Poll the bank app → read each pending transaction's AI risk score → apply threshold →
**risky:** freeze + trigger step-up MFA + alert fraud team + log case, **else:** approve. Every decision is written to `audit_log.csv`.

## 1. Config (Data Scope or a `Config.xlsx` → Settings sheet)
| Name | Value |
|---|---|
| BaseURL | `http://localhost:5000` |
| RiskThreshold | `0.5` |
| PollSeconds | `3` |
| AuditFile | `audit_log.csv` |
| FraudTeamEmail | *(optional)* |

## 2. Variables (Main.xaml)
`pendingJson` (String) · `pending` (JArray, Newtonsoft.Json.Linq) · `item` (JToken) · `risk` (Double) · `decision` (String) · `body` (String)

## 3. Activities (in order)
1. **While** `True`
   1. **HTTP Request** (package `UiPath.Web.Activities`) – Method `GET`, URL `Config("BaseURL").ToString + "/api/pending"`, Accept `JSON` → Response Content into `pendingJson`
   2. **Assign** `pending = Newtonsoft.Json.Linq.JArray.Parse(pendingJson)`
   3. **For Each** `item` in `pending`
      1. **Assign** `risk = CDbl(item("risk_score"))`
      2. **If** `risk >= CDbl(Config("RiskThreshold"))` → Then `decision = "FREEZE"` / Else `decision = "APPROVE"`
      3. **Assign** `body = "{""action"":""" + decision + """,""threshold"":" + Config("RiskThreshold").ToString + ",""risk_score"":" + risk.ToString("0.0000") + ",""reason"":""Deepfake voice suspected""}"`
      4. **HTTP Request** – Method `POST`, URL `Config("BaseURL").ToString + "/api/decision/" + item("id").ToString`, Body `body`, Body format `application/json`
         → this freezes the transaction, triggers the step-up MFA (OTP) and raises the fraud alert in the bank app.
      5. **If** `decision = "FREEZE"` → **Send SMTP Mail Message** to `FraudTeamEmail` (subject "Deepfake KYC alert – " + `item("id")`; body: customer, amount, risk). Optional.
      6. **Append Line** → file `Config("AuditFile")`, text:
         `DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "," + item("id").ToString + "," + item("customer").ToString + "," + item("amount").ToString + "," + risk.ToString + "," + Config("RiskThreshold").ToString + "," + decision`
      7. **Log Message** (Info): `"Txn " + item("id").ToString + " risk " + risk.ToString + " -> " + decision`
   4. **Delay** `TimeSpan.FromSeconds(CDbl(Config("PollSeconds")))`
2. Wrap the loop body in **Try Catch** → on exception, Log Message (Error) and continue.

## 4. Run
1. `python app.py` → open http://localhost:5000
2. Press **Run** in Studio.
3. Submit a transfer with a *fake* sample → within ~3 s the page shows **Frozen – step-up MFA**; the fraud dashboard shows the alert.
4. Submit a *genuine* sample → **Approved**.

## Mapping to the synopsis
| Synopsis | Where |
|---|---|
| Step 4 – send score to UiPath, apply threshold | `GET /api/pending` + **If risk ≥ RiskThreshold** |
| Step 5 – freeze, step-up MFA, alert, log | `POST /api/decision` (FREEZE) + email + `audit_log.csv` |
| Step 5 – otherwise approve | `POST /api/decision` (APPROVE) |
