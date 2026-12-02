# Book Work Clock

A small, privacy-friendly Windows 11 desktop application that tracks time spent on books in Microsoft Word and supported PDF viewers.

## First version (MVP)

- Add, edit, and archive books, each linked to a local Word or PDF document (.doc, .docx, .docm, .pdf).
- Automatically start/resume tracking when the matching Word or PDF document is in front and the computer is active.
- Automatically switch between registered books.
- Prompt after **60 seconds (1 minute)** without mouse **or keyboard** activity.
- Prompt when switching away from Word; choose **Keep tracking**, **Pause**, **Stop**, or **Pause + don't ask again**.
- Optional automatic-tracking checkbox; manually restart with **Start / Resume**.
- Track sessions in a local SQLite database, with dates, start/end times, and duration.
- Keep historical time when a book is removed (archived), and show recent time entries.
- Run in the Windows notification area when the main window is closed.

## Automatic 2026 Israeli tax profile and editable annual expenses (v0.3.9)

Use **Tax Profile — 2026 annual turnover & editable expenses** on the main
dashboard to edit a single annual self-employed tax profile. Initial values
reflect the scenario discussed with the user: Israeli woman aged 48, three
children aged 16, 14, and 9, self-employed-only income in tax year 2026,
annual business turnover **₪200,000**, **0 annual deductible expenses**,
**8.75 income-tax credit points**, and VAT **18%**. These are estimates,
NOT confirmed tax-return facts. The default is that turnover excludes VAT
and already includes the tracked book invoices; both assumptions can be
changed via checkboxes. No actual book history or existing payments are
changed during migration.

**Annual deductible expenses defaults to ₪0.** When the real annual business
expenses are known, open Tax Profile, edit the amount and Save. This updates
annual estimated taxable profit and automatically recalculates income tax,
National Insurance, health contributions, book net amounts and net/hour.
The full annual expense amount is **not** subtracted from each book again.
If a cost is separately entered on a particular book, do not also include
it in the annual expense total: that would double-count it.

For ILS books, the Payment/earnings dialog now uses the annual statutory
2026 income-tax brackets and the National Insurance Institute's
self-employed rates and 52% deductible National Insurance adjustment.
The screen no longer requires manual guessed income-tax or insurance
percentages for ILS. It shows invoice including VAT, VAT portion, before-VAT
revenue, additional income tax, additional National Insurance, additional
health insurance, net, gross/hour and net/hour. An illustrative ₪5,900
invoice including 18% VAT and zero expenses leaves approximately **₪3,219
net** under the baseline scenario, with some assumptions discussed below.
Exact estimates may differ by rounding and actual tax circumstances.

**Important limitations:**
- This is an **incremental annual-income estimate**, not an accountant's
  tax computation or statement of the exact legal amount owed.
- Self-employed-only activity and continuous contributor status are assumed.
  Employee salary, other income, special National Insurance status, voluntary
  pension/education-fund contributions, additional credits, VAT input tax,
  payments versus tax-year accounting, and social-insurance monthly
  reconciliation are not modeled.
- Annual baseline turnover may already include the tracked books. Use the
  **already includes book payments** checkbox accordingly; avoid double
  counting. If books are included in the baseline, marginal income tax on a
  selected book compares current annual profit with annual profit without
  that book. If the books are not included, it adds the book income to the
  baseline. Different books' marginal estimates do not necessarily sum to
  the actual annual assessment.
- The 2026 rates are stored inside the application, as verified for this
  tax year; they do **not** update live when law or personal circumstances
  change. Calculations for other years should not reuse these 2026 rules
  without updating them.
- Non-ILS books retain the previous manual tax-rate estimate. For migrated
  books whose existing payments had an unknown VAT basis, the app still
  asks you to confirm whether VAT is included before showing an estimate.

Official sources:
- Israel Tax Authority 2026 income tax brackets:
  https://www.gov.il/BlobFolder/dynamiccollectorresultitem/employers-info-300326-1/he/IncomeTax_IncomeTaxEmployersInfo_employers-info-300326-1.pdf
- National Insurance Institute 2026 self-employed contributions:
  https://www.btl.gov.il/insurance/national%20insurance/type_list/self_employed/pages/rates.aspx
- National Insurance Institute 52% annual contribution-base adjustment:
  https://www.btl.gov.il/insurance/national%20insurance/type_list/self_employed/pages/hishov.dmey.bituach.aspx

## Book income, VAT and estimated take-home pay (v0.3.8)

Choose an **active** book and click **Payment / earnings**. Enter the booked
payment, its currency, whether the entered amount **includes VAT** or
**excludes VAT**, and the VAT rate (defaults to **18%** for Israel).
For a payment of **₪5,900 including 18% VAT**, the breakdown is
**₪5,000 revenue excluding VAT** plus **₪900 VAT**. The same calculations
also work when entering ₪5,000 *before* VAT.

Enter separately:
- estimated effective **income-tax percentage**;
- estimated **National Insurance + health-insurance percentage**;
- **deductible work expenses** (entered before VAT);
- optional **other cash deductions** (subtracted after tax).

The application estimates income tax and National Insurance as the entered
percentages of the income after deductible work expenses (never below zero).
It then calculates **estimated net income = revenue excluding VAT minus
expenses, estimated income tax, estimated National Insurance, and other
deductions**. Net earnings per hour are estimated net divided by tracked
hours, including manual time entries. These are transparent *per-book*
cash-flow estimates, not an Israeli personal tax calculation. Progressive
tax brackets, salaried income, personal allowances, input-VAT credits,
National Insurance ceilings, and the eventual annual assessment are NOT
modeled. Consult an accountant for effective rates applicable to your
circumstances. A zero rate is allowed when explicitly entered, but is not
assumed for migrated payments.

The dashboard shows the selected book's gross invoice amount, VAT component,
revenue before tax, estimated deductions, net and net/hour, plus a brief
**all-books overview**. Click **All books — income, tax and net report** for
a scrollable per-book table and totals including **archived** books. Totals
are grouped by currency; **USD, EUR, GBP and ILS are never added together**
without conversion. Books without confirmed VAT and tax settings are listed
as **not configured** and excluded from financial totals; this avoids
silently assuming that old saved payment figures include or exclude VAT.
The original saved payment amount and all time history remain unchanged.

Each book currently has **one total agreed/received payment amount**, not
a ledger of partial invoices or bank deposits. Enter the total for the book,
not one installment, or the cash-flow summary will be incomplete.

## One-minute inactivity threshold (v0.3.7)

To avoid interruption prompts while reading or reviewing documents, the idle
threshold is now **60 seconds**, up from 15 seconds. Mouse and keyboard
activity both reset the timer. Other behavior, including the prompt on
switching away from a registered document, is unchanged.

## Active and archived books; explicit keep-tracking choice (v0.3.6)

The book list now has **Active** and **Archive** tabs. Use
**Send to archive** to hide an active book without deleting its history or
payment settings. Select an archived book and choose **Return selected book to
Active** to restore the exact record and its previous sessions. Archived books
are excluded from automatic detection and from the interruption dialog.

When interrupted, the on-top dialog displays a **single-choice radio button
for every active book**, with the currently tracked book preselected. Choose
a book and click **Keep tracking selected book** to direct the running timer
to that book. The timer saves the previous book's captured period before
switching, ensuring that time is not counted twice. Only one book can
accumulate time at once. **Pause**, **Stop** and **Pause + don't ask again**
remain available.

The chosen book is respected while the original foreground window remains
active. Normal automatic document matching resumes after you switch windows
and return to an identifiable Word/PDF document. Closing the popup without
selecting an action pauses the timer rather than silently billing more time.

The migration also prevents an old Word path from being reintroduced into a
book after the user removes that path while a PDF remains attached.

## Book restoration and editable history (v0.3.5)

**All captured time entries are editable**, including those originally recorded
automatically. Select a history row and use **Edit selected time** to change the
book, start/end dates and times, or note. **Delete selected time** removes either
automatic or manual records after confirmation. An automatic record retains its
original type after editing and is labeled **Automatic (edited)**. Active sessions
are paused before they can be corrected or deleted. Corrections and deletions
immediately update per-book totals and effective hourly earnings.

**Remove book** hides it from the active list, but keeps its sessions and
payment values. Adding a book with the **same title or an associated document**
restores the archived record and all its original history. Attempting to create
a second active book with an existing title/document shows a clear message to
edit the existing book instead. Ambiguous matches between multiple archived
books require disambiguation, rather than silently mixing their time histories.

The **history table follows the selected book**, updating when the book
selection changes. The full matching history (not just the most recent 300
entries) is available, with a minimum display height of five visible rows.
With no active book selected, history may show entries from all books.

This migration adds an `edited_at` field to existing session rows without
erasing old entries. Before making extensive historical corrections, back up
`%LOCALAPPDATA%\\BookWorkClock\\work_clock.sqlite3` while the app is closed.

## Word and PDF for one book (v0.3.4)

A book can now be associated with a **Word document, a PDF document, or
both**. In **Add book** or **Edit**, choose files independently in the
**Word document** and **PDF document** fields. At least one is required.
When either registered file is active, the timer counts toward the **same
book**, including in its work history and effective hourly earnings.

Existing single-document books are migrated to a separate `book_documents`
table automatically, without discarding recorded sessions or payment data.
Removing a file association does **not** delete work history. Detection is
still based on foreground application/window title; it does not read
document contents.

## Windows runtime packaging repair (v0.3.3)

v0.3.2 and older used a self-extracting `--onefile` executable. A Windows
machine may report "Failed to load Python DLL" in a temporary `_MEI...`
folder, caused by missing/extracted runtime dependencies, security software,
or an incomplete extraction. This error is not evidence that Python needs to
be installed separately.

Starting in **v0.3.3**, CI builds an `--onedir` application folder, bundles
the `python312.dll` and Qt dependencies within the installation directory,
checks that the DLL exists and smoke-tests the executable startup before
publishing. The Inno installer installs the complete folder. Do not copy only
the new EXE out of the folder: install using `BookWorkClock-Setup.exe`.

If the existing v0.3.2 EXE fails before it can check for updates, install the
v0.3.3 setup manually from GitHub Releases once. Exit any old background
instance before installing. Your database remains at
`%LOCALAPPDATA%\\BookWorkClock\\work_clock.sqlite3`, outside the
program folder, so it is preserved across installation.

If a DLL load failure persists, inspect Windows Security Protection History
for quarantined files and verify Windows 11 x64 compatibility; share the
result before disabling any security protections.

## Windows 11 installer (recommended)

No Python installation is required for end users. The Windows build workflow
packages the Python interpreter and all dependencies inside `BookWorkClock.exe`,
then creates `BookWorkClock-Setup.exe` with Inno Setup.

1. Open **GitHub → Actions → Build Windows installer**.
2. Choose the latest successful run and download the **BookWorkClock-Windows** artifact.
3. Extract it and run **BookWorkClock-Setup.exe**.
4. In the installer, keep **Start Book Work Clock in the background when Windows starts**
   selected (enabled by default). This uses the current-user Windows Run entry and
   does **not** need administrator permissions.
5. Launch the app from Start menu or desktop. Thereafter it will start in the
   system tray when you sign in to Windows.

The main window also has a **Start minimized with Windows** checkbox, allowing
you to enable or disable automatic startup whenever you like.

**Note:** This release workflow produces build artifacts, not a public signed
installer. Windows SmartScreen may warn because the executable is unsigned.
Only install binaries from your own trusted GitHub Actions run.

## Manual work time entries

Below the session history, use **+ Add manual time** to select a book,
set start/end date-times, and optionally enter a note. Select a **Manual** entry
in the history and click **Edit manual time** or **Remove manual time**.
Both automatic and manually recorded entries can be edited or deleted in v0.3.5.
All time, including manual entries, is counted in book totals.
Old databases are migrated automatically while retaining existing records.

## Book payments and effective hourly earnings

Select a book and click **Payment / earnings** for the VAT-inclusive
and VAT-exclusive income, estimated deductions, and net per-hour calculator
described above. Automatic and manual sessions both count. When there are
zero tracked hours the hourly rate shows "N/A". Entries are stored locally
in the application's SQLite database.

## Desktop launcher, single instance, and updates (v0.3)

The installer now **always creates a desktop shortcut**, even if the app is
configured to start automatically with Windows. Startup launches it hidden in
the tray. Double-clicking the desktop shortcut opens the existing running
dashboard (never a second timer) and checks for updates. If the app was not
running, the shortcut launches it and then checks for updates.

Updates are checked against the latest **published GitHub Release** without
authentication. You must make the GitHub repository **public** for this
feature to work. No GitHub token is required, requested, or saved by v0.3.1.

When a newer release contains `BookWorkClock-Setup.exe`, the app asks for
confirmation, downloads the installer, verifies the SHA-256 digest from GitHub,
installs it and relaunches the app. Existing local data remains in
`%LOCALAPPDATA%\\BookWorkClock`. Closing the launcher doesn't create a second
timer: it signals the running background instance.

If you previously used v0.3.0 and saved a GitHub token, v0.3.1 no longer
reads it; you can remove the old `BookWorkClock-GitHub-Readonly` credential
in **Windows Credential Manager** and revoke the token in GitHub.

### Publishing an update (automatic)

When code is committed to `main`, GitHub Actions automatically builds the
Windows executable and installer. If the application version is newer than any
existing release, the workflow publishes a tagged GitHub Release with
`BookWorkClock-Setup.exe`. You no longer need to press **Run workflow**.

For a new version, increment **both** `APP_VERSION` in `updater.py` and
`MyAppVersion` in `installer/BookWorkClock.iss` (for example from
`0.3.2` to `0.3.3`). The release is created automatically after the
Windows build succeeds. Updates are deliberately **not** published when
only the code changes without a version bump, avoiding mismatched versions.

The application checks for published updates when you launch it using the
desktop icon, whether it was closed or already running in the system tray.
When a newer version is found, you can approve the download, installation,
and application restart. Startup at Windows sign-in stays in the background
without interrupting you. The separate **Check GitHub for updates** button
can be used any time.

The application is unsigned and must be tested on Windows; GitHub CI verifies
that the executable and installer build, but does not prove the updater works
correctly in a user's Windows session.

## Developer install on Windows 11

1. Download/clone the repository and open PowerShell in its folder.
2. Install Python 3.11+ from python.org, if it is not already installed.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

4. Launch:

   ```powershell
   python book_work_clock.py
   ```

If PowerShell refuses activation, you can avoid activation entirely:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe book_work_clock.py
```

## How to use

1. Choose **Add book**, browse to its Word document, and give the book a name.
2. Open a Word document in Microsoft Word (desktop app, **WINWORD.EXE**), or a registered PDF in Adobe Acrobat, Foxit, SumatraPDF, Microsoft Edge, Chrome, or Firefox.
3. Bring the matching document to the foreground and type, scroll, or move the mouse; the app starts tracking automatically.
4. If you're interrupted, respond to the prompt or use the Pause/Stop buttons.
5. Select **Pause + don't ask again** (or uncheck automatic tracking) to suppress tracking until you manually press **Start / Resume**.
6. The recent periods and book totals are available in the main window.

## Data and privacy

The app stores data only on the computer in:
`%LOCALAPPDATA%\BookWorkClock\work_clock.sqlite3`

It reads the foreground window's title and process name, and Windows' last keyboard/mouse input timestamp. **It does not record keystrokes, document content, or screenshots.** Nothing is uploaded.

The database persists across restarts. Each running period is committed approximately once per second. Back up this database to preserve your history.

## Optional: build an EXE on Windows

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --windowed --name BookWorkClock book_work_clock.py
```

The output is in `dist\BookWorkClock.exe`.

## Current limitations / next improvements

- Tested execution on Windows 11 is still needed; development was performed remotely without a Windows GUI.
- Matching uses the foreground window title, process name, and registered document filename (with or without Word extension). Different application title formats may require enhancements. For PDFs opened in a browser, the PDF filename including `.pdf` must appear at the beginning of the tab/window title; an unrelated website is not tracked.
- Tracking is **activity/foreground detection**, not proof of writing or actual document edits. Reading and thinking can also be counted at your choice.
- A paused or stopped session is recorded as one or more time segments. Both automatic and manual entries are editable, but there is not yet a separate pause-event log or CSV/Excel export.
- When the user chooses *Keep tracking* outside Word, time continues until the registered Word window returns or the timer is manually paused/stopped. Subsequent foreground switches while outside Word are not repeatedly prompted.
- The desktop interface has been refreshed but does **not yet exactly reproduce the earlier design concept** (sidebar, large summary cards, charts). It needs further UI work and real-world testing for focus changes, sleep/wake, idle prompt timing, clock accuracy and window title variations.

## Foreground detection and interruption changes (v0.3.2)

- Recognizes supported desktop PDF readers and PDF files in Edge/Chrome/Firefox.
- Improved Word title matching with or without file extension and with app suffixes.
- Displays a **Detection** diagnostic under the status label. While using a document,
  it shows the matched book; if a title isn't recognized, it shows the foreground
  application's process name and document title, so the matching rule can be fixed.
- Paused tracking resumes on renewed keyboard/mouse input while a registered document
  is foreground, or when switching back to it; automatic tracking must be enabled.
- Interruption choices are now presented using an **always-on-top dialog**, even when
  Book Work Clock is minimized in the tray.
- Choosing **Keep tracking** prevents repeated prompts until normal activity resumes.
- The app still does **not inspect** PDF/Word content. Work time is inferred from the
  foreground window and keyboard/mouse activity; tests on the target Windows 11 device
  are recommended before trusting billed time.

## Planned improvements

- Better book identification through Microsoft Word automation and multiple documents per book.
- Per-book dashboard with daily/weekly/monthly summaries and export to CSV.
- Explicit pause/resume event log and editing **automatically** tracked historical entries.
- Configurable idle threshold, better desktop notifications, and a closer match to the design mockup.
