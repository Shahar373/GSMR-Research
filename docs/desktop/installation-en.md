# Installing GSMR Analyzer 0.1.0 on Windows

Desktop Preview. The application works offline and only on synthetic data that it generates itself. It does not receive radio and does not show real traffic.

## Requirements

- Windows 10 (version 1809 or later) or Windows 11, 64-bit.
- About 250 MB of free disk space.
- Python, Git and Docker are not needed.

## Download

1. Sign in to GitHub and open the Actions run that the pull request links to.
2. Scroll to Artifacts and download one of these files:
   - `GSMR-Analyzer-Setup-0.1.0-win64.exe`, the installer (recommended).
   - `GSMR-Analyzer-0.1.0-win64-portable.zip`, the portable version.
3. GitHub keeps the files for 90 days.

## Check the file (recommended)

`SHA256SUMS.txt` is on the same page. Open PowerShell in the download folder and run:

```powershell
Get-FileHash .\GSMR-Analyzer-Setup-0.1.0-win64.exe -Algorithm SHA256
```

The value must be the same as in the file. If it differs, delete the download and try again.

## Install

1. Double-click the installer.
2. **The files are not digitally signed**, so Windows may show "Windows protected your PC". If the SHA-256 value matches, choose **More info**, then **Run anyway**. A computer managed by an organisation may block this; ask its administrator.
3. Choose English or Hebrew and follow the steps. The application is installed for the current user and needs no administrator rights.
4. Open GSMR Analyzer from the Start menu.

## Portable version

1. Right-click the ZIP file and choose **Extract All**. Do not start the application from inside the ZIP file.
2. Start `GSMR-Analyzer.exe` in the extracted folder.
3. Data is kept in the folder `data` beside the application, so extract to a place where you may write, such as the desktop, not `Program Files`.

## First steps

1. The simulation starts at once. The **עברית** button in the toolbar changes the language without a restart.
2. Click a row in the event table. The **Message inspector** explains it at three depths: Simple, Advanced and Expert.
3. Choose another scenario from the list in the toolbar, for example **Temporary coverage loss**.
4. Press **Record**, wait a little, and press it again to finish. **Experiments** opens the history, where you can replay an experiment or compare two.
5. Panels can be dragged, detached and closed. **View > Restore default layout** brings the original arrangement back.
6. The first list in the toolbar selects the operating mode. The badge at the other end always says where the data comes from.

| Mode | What to do |
|---|---|
| SIMULATION | Choose a scenario and press **Start** |
| LAB LIVE | Press **Connect**, then **Start test producer** above the table. Fictional frames arrive through a file, as they would from a laboratory program. |
| REPLAY | Choose an experiment and open it |
| LIVE RF | Empty in this version. It has no driver for radio hardware and shows nothing else instead. |

## Where the data is

- Installed version: `%LOCALAPPDATA%\GSMRAnalyzer`
- Portable version: the folder `data` beside the application

To make a backup, close the application and copy the folder.

## Update and remove

- Update: run the new installer. Your experiments stay.
- Remove: **Settings > Apps > GSMR Analyzer > Uninstall**. Your experiments are not deleted. Delete the data folder if you do not want them.
- Portable version: delete the folder.

## If something does not work

- **"Already running"**: another window of the application is open. Close it and try again.
- **The window does not open**: look at `application.log` in the data folder and attach it to your report. It contains folder names of your computer, so read it before you send it.
- **Damaged history**: the application moves the damaged file aside (`history.sqlite3.damaged-...`) and starts a new one.
- **Self-test**: this command runs an automatic tour and saves screenshots and a report:

```powershell
& "$env:LOCALAPPDATA\Programs\GSMR Analyzer\GSMR-Analyzer.exe" --self-test "$env:USERPROFILE\Desktop\gsmr-selftest"
```
