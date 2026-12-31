# Run the robot in UiPath Studio

1. Start the bank app:  `python app.py`  (keep it running, open http://localhost:5000)
2. UiPath Studio -> **Start -> Process** -> name it `DeepfakeKYC` -> language **VB**, compatibility **Windows** -> Create.
3. Close the empty Main.xaml tab in Studio. In File Explorer, open the new project folder
   (Studio: Project panel -> right-click project -> *Open in File Explorer*) and **replace its `Main.xaml`
   with the `Main.xaml` from this folder**. Back in Studio, open Main.xaml.
4. Press **Run** (F5). Output panel should say "Deepfake KYC robot started. Threshold = 0.5".
5. In the browser submit a transfer >= 50,000 with an audio file. Within ~3 s the robot logs
   `Txn ... risk=0.89 -> FREEZE`, the page shows **Frozen - step-up MFA**, the /fraud dashboard shows the alert.
   `audit_log.csv` appears in the project folder.

Change the threshold: select the root Sequence -> Variables panel -> `threshold` (default 0.5).
Change the bank app address: variable `baseUrl`.

## If Studio complains
* **Main.xaml won't open / "invalid workflow"**: build it by hand using `../UiPath_Workflow_Guide.md`
  (same logic, ~10 activities). The hand-built version is what you'd demo anyway.
* **Invoke Code error mentioning a missing reference**: in Studio, Manage Packages -> make sure `UiPath.System.Activities` is installed/updated.
* **"Bank app not reachable"** in Output: app.py isn't running, or baseUrl is wrong.
