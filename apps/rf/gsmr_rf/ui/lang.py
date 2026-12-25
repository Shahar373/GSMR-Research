"""Texts of the window. Messages of the engine are in ``gsmr_rf.texts``."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

TEXTS = {
    "app.title": ("GSMR RF Measurement", "GSMR מדידת RF"),
    "source": ("Source", "מקור"),
    "source.LIVE RF": ("LIVE RF (SDRplay)", "LIVE RF: מדידה חיה (SDRplay)"),
    "source.SIMULATION": ("SIMULATION", "SIMULATION: הדמיה"),
    "source.REPLAY": ("REPLAY", "REPLAY: ניגון הקלטה"),
    "badge.live": ("LIVE RF · measured, not calibrated (dBFS)", "LIVE RF · נתונים מדודים, ללא כיול (dBFS)"),
    "badge.sim": ("SIMULATION · not measured", "SIMULATION · הדמיה, לא נמדד"),
    "badge.replay": ("REPLAY · recorded from {origin}", "REPLAY · הוקלט מתוך {origin}"),
    "badge.none": ("{source} · no current data", "{source} · אין נתונים עדכניים"),
    "stale": ("NO CURRENT DATA · last picture {time}", "אין נתונים עדכניים · התמונה האחרונה {time}"),
    "state.STOPPED": ("Stopped", "עצור"),
    "state.STARTING": ("Starting ...", "מתחיל..."),
    "state.STREAMING": ("Running", "פועל"),
    "state.RECONNECTING": ("Connection lost, searching. Attempt {n}", "החיבור אבד, מחפש. ניסיון {n}"),
    "state.ERROR": ("Not started, see the message", "לא הופעל, ראו את ההודעה"),
    "device": ("Device", "מכשיר"),
    "device.first": ("First free device", "המכשיר הפנוי הראשון"),
    "device.refresh": ("Search for devices", "חיפוש מכשירים"),
    "device.none": ("No device found", "לא נמצא מכשיר"),
    "device.unsupported": ("not supported", "לא נתמך"),
    "file.choose": ("Choose a recording ...", "בחירת הקלטה..."),
    "start": ("Start", "התחל"),
    "stop": ("Stop", "עצור"),
    "receiver": ("Receiver", "מקלט"),
    "center": ("Centre frequency", "תדר מרכזי"),
    "rate": ("Sample rate", "קצב דגימה"),
    "rate.tip": ("Resolution of the converter at this rate: {bits} bits", "רזולוציית הממיר בקצב הזה: {bits} סיביות"),
    "bandwidth": ("Filter bandwidth", "רוחב המסנן"),
    "bandwidth.auto": ("Automatic", "אוטומטי"),
    "lna": ("LNA state", "מצב LNA"),
    "ifgr": ("IF gain reduction", "הנחתת IF"),
    "agc": ("AGC", "AGC"),
    "agc.OFF": ("Off (manual gain)", "כבוי (הגבר ידני)"),
    "agc.5HZ": ("On, slow (5 Hz)", "פועל, איטי (5 Hz)"),
    "agc.50HZ": ("On, medium (50 Hz)", "פועל, בינוני (50 Hz)"),
    "agc.100HZ": ("On, fast (100 Hz)", "פועל, מהיר (100 Hz)"),
    "setpoint": ("AGC target", "יעד ה-AGC"),
    "ppm": ("Frequency correction", "תיקון תדר"),
    "notch.rf": ("AM/FM broadcast notch", "מסנן חסימה לשידורי AM/FM"),
    "notch.dab": ("DAB notch", "מסנן חסימה ל-DAB"),
    "analysis": ("Analysis", "עיבוד"),
    "fft": ("FFT size", "גודל FFT"),
    "window": ("Window", "חלון"),
    "averages": ("Averaging (frames)", "מיצוע (תמונות)"),
    "overlap": ("Overlap", "חפיפה"),
    "display": ("Display", "תצוגה"),
    "hold": ("Peak hold", "החזקת שיא"),
    "hold.reset": ("Reset", "איפוס"),
    "reference": ("Top level", "רמה עליונה"),
    "range": ("Level range", "טווח עוצמות"),
    "auto.level": ("Fit levels", "התאמת עוצמות"),
    "cursors": ("Cursors A and B", "סמנים A ו-B"),
    "cursors.limit": ("Peak and bandwidth only between A and B", "שיא ורוחב פס רק בין A ל-B"),
    "measurements": ("Measurements", "מדידות"),
    "m.rbw": ("Resolution bandwidth", "רוחב פס הרזולוציה"),
    "m.noise": ("Noise floor per bin", "רצפת רעש לתא"),
    "m.density": ("Noise density", "צפיפות הרעש"),
    "m.total": ("Total power", "הספק כולל"),
    "m.peak": ("Highest peak", "השיא הגבוה ביותר"),
    "m.level": ("Level of the peak", "עוצמת השיא"),
    "m.snr": ("Peak above noise", "השיא מעל הרעש"),
    "m.obw": ("Occupied bandwidth (99 %)", "רוחב פס תפוס (99%)"),
    "m.obw.none": ("no clear signal", "אין אות ברור"),
    "m.gain": ("Gain reduction IF / LNA state", "הנחתת IF / מצב LNA"),
    "m.system": ("System gain (from the API)", "הגבר המערכת (לפי ה-API)"),
    "m.flags": ("Warnings", "אזהרות"),
    "flag.overload": ("overload", "עומס יתר"),
    "flag.clipping": ("clipping", "קיטום"),
    "flag.incomplete": ("samples missing", "חסרות דגימות"),
    "flag.none": ("none", "אין"),
    "c.a": ("Cursor A", "סמן A"),
    "c.b": ("Cursor B", "סמן B"),
    "c.delta": ("B − A", "B − A"),
    "c.power": ("Power between A and B", "הספק בין A ל-B"),
    "c.off": ("switch the cursors on", "יש להפעיל את הסמנים"),
    "markers": ("Markers", "סמני תדר"),
    "marker.hint": ("Double-click in the spectrum to add a marker (up to 8).", "לחיצה כפולה בספקטרום מוסיפה סמן תדר (עד 8)."),
    "marker.peak": ("Marker at the peak", "סמן בשיא"),
    "marker.clear": ("Remove all", "הסרת הכול"),
    "marker.outside": ("outside the range", "מחוץ לטווח"),
    "performance": ("Performance", "ביצועים"),
    "p.rate": ("Measured sample rate", "קצב דגימה נמדד"),
    "p.received": ("Samples received", "דגימות שהתקבלו"),
    "p.lost": ("Lost: before the program / buffer full", "אבדו: לפני התוכנה / מאגר מלא"),
    "p.skipped": ("Not analysed / tuner settling", "לא עובדו / התייצבות המקלט"),
    "p.buffer": ("Buffer: now / highest", "מאגר: כעת / שיא"),
    "p.callback": ("Hardware callback: mean / highest", "קריאת החומרה: ממוצע / שיא"),
    "p.work": ("Work per frame: mean / 95 % / highest", "עיבוד תמונה: ממוצע / 95% / שיא"),
    "p.latency": ("Latency: mean / highest", "השהיה: ממוצע / שיא"),
    "p.frames": ("Frames per second / shown", "תמונות בשנייה / מוצגות"),
    "p.cpu": ("Processor: engine / window", "מעבד: מנוע / חלון"),
    "p.memory": ("Memory: engine / window", "זיכרון: מנוע / חלון"),
    "p.driver": ("Driver", "דרייבר"),
    "messages": ("Messages", "הודעות"),
    "tab.measure": ("Measure", "מדידה"),
    "tab.system": ("System", "מערכת"),
    "axis.level": ("Level (dBFS)", "עוצמה (dBFS)"),
    "axis.frequency": ("Frequency (MHz)", "תדר (MHz)"),
    "axis.time": ("Seconds ago", "שניות אחורה"),
    "menu.file": ("File", "קובץ"),
    "menu.view": ("View", "תצוגה"),
    "menu.help": ("Help", "עזרה"),
    "record": ("Record spectra ...", "הקלטת ספקטרום..."),
    "record.stop": ("Stop recording", "עצירת ההקלטה"),
    "recording": ("Recording", "מקליט"),
    "export.csv": ("Save spectrum as CSV ...", "שמירת הספקטרום כ-CSV..."),
    "export.report": ("Save diagnostic report ...", "שמירת דוח אבחון..."),
    "export.picture": ("Save picture ...", "שמירת תמונה..."),
    "quit": ("Exit", "יציאה"),
    "language": ("עברית", "English"),
    "about": ("About", "אודות"),
    "about.text": (
        "General-purpose, receive-only spectrum measurement for SDRplay RSP1B.<br><br>Levels are dBFS, relative to the full scale of the converter. They are not dBm and not calibrated. Samples are not stored, and nothing is decoded.<br><br>The SDRplay API is a separate product of SDRplay Limited. This program is not connected with SDRplay.",
        "מדידת ספקטרום כללית, בקליטה בלבד, עבור SDRplay RSP1B.<br><br>העוצמות הן ב-dBFS, ביחס לסקאלה המלאה של הממיר. הן אינן dBm ואינן מכוילות. הדגימות אינן נשמרות, ושום תוכן אינו מפוענח.<br><br>ה-API של SDRplay הוא מוצר נפרד של SDRplay Limited. התוכנה הזו אינה קשורה לחברה."),
    "failed.save": ("The file could not be saved: {error}", "שמירת הקובץ נכשלה: {error}"),
    "no.frame": ("There is no spectrum yet.", "עדיין אין ספקטרום."),
}  # fmt: skip


class Translator(QObject):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.language = "en"

    def __call__(self, key: str, **values) -> str:
        text = TEXTS[key][self.language == "he"]
        return text.format(**values) if values else text

    def set(self, language: str) -> None:
        if language in ("en", "he") and language != self.language:
            self.language = language
            self.changed.emit()


tr = Translator()
