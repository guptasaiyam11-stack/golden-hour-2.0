# Complete 21-Step Dual-Website Local Demonstration Walkthrough

1. Start all 3 services (`.\scripts\start-all.ps1` or `./scripts/start-all.sh`).
2. Open **Website 1 (Main Platform)** at **http://localhost:5173** in Browser Tab 1.
3. Open **Website 2 (Hospital Portal)** at **http://localhost:5174** in Browser Tab 2.
4. On Website 1, click **Launch Demo** -> sign in as **Ambulance / Paramedic**.
5. Click **Register Emergency** -> click **Load Fictional Winter Fog Case** (or enter manually/by voice).
6. Select required facilities (`EMERGENCY`, `TRAUMA_CARE`, `ICU`).
7. Keep 3 matching hospitals selected (`HOSP-A`, `HOSP-B`, `HOSP-C`), set timeout to 45s, and submit to dispatch parallel referrals.
8. Switch to **Browser Tab 2 (Website 2 – Hospital Portal at :5174)**.
9. Sign in as **HOSP-A** -> open **Referral Inbox**.
10. View the incoming emergency referral from Tab 1.
11. Enter rejection reason `"All trauma bays occupied"` -> click **Reject (with Reason)**.
12. Click **Switch Hospital / Logout** -> sign in as **HOSP-B** -> open **Referral Inbox**.
13. Click **Accept Referral** on HOSP-B. *(Leave HOSP-C unanswered so timeout + automatic fallback triggers after 45s or when triggered.)*
14. Switch back to **Browser Tab 1 (Website 1 at :5173)** -> switch to **Emergency Dispatcher** and open the emergency.
15. Confirm Website 1 automatically displays **HOSP-A = REJECTED**, **HOSP-B = ACCEPTED**, and **HOSP-C = PENDING/TIMED_OUT** (plus any fallback hospital!).
16. Click **Confirm & Select Hospital** on **HOSP-B**, then click **Submit Digital Handover**.
17. Return to **Browser Tab 2 (HOSP-B on Website 2)** -> open **Patient Handovers**.
18. Verify the structured patient handover and ambulance ETA arrived.
19. Click **Set: Team Ready** and **Confirm Handover Receipt**.
20. Click **Mark Patient Received**.
21. Return to **Browser Tab 1 (Website 1)** -> confirm emergency status updated to **HANDOVER RECEIVED** and open the **Family Tracking Link** & **Analytics**!
