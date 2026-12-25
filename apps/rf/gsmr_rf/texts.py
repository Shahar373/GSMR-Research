"""Texts in English and Hebrew. ``explain`` turns a notification into what happened and what to do about it."""

from __future__ import annotations

from .api import Notification

_LRI, _PDI = "\u2066", "\u2069"  # keep names, numbers and paths in their own direction inside Hebrew

MESSAGES = {
    "RUNTIME_MISSING": (
        "The SDRplay API is not installed on this computer. Download the Windows version 3.15 from https://www.sdrplay.com/api/, install it, restart the computer and try again. This program does not include it, because its licence does not allow that.",
        "ה-API של SDRplay לא מותקן במחשב הזה. יש להוריד את גרסה 3.15 ל-Windows מהאתר https://www.sdrplay.com/api/, להתקין, להפעיל מחדש את המחשב ולנסות שוב. התוכנה הזו אינה כוללת אותו, כי הרישיון שלו אינו מתיר זאת."),
    "RUNTIME_LOAD_FAILED": (
        "The SDRplay library was found but could not be loaded: {path}. Install the 64-bit API 3.15 again.",
        "הספרייה של SDRplay נמצאה אבל לא נטענה: {path}. יש להתקין מחדש את ה-API בגרסה 3.15, ‏64 סיביות."),
    "API_VERSION": (
        "SDRplay API {found} is installed, but this program was written for {needed}. Install version {needed} from https://www.sdrplay.com/api/.",
        "מותקנת גרסה {found} של ה-API של SDRplay, אבל התוכנה נכתבה לגרסה {needed}. יש להתקין את גרסה {needed} מהאתר https://www.sdrplay.com/api/."),
    "SERVICE_NOT_RESPONDING": (
        "The SDRplay API service does not answer. Open services.msc, restart the SDRplay API service, or restart the computer.",
        "השירות של SDRplay אינו מגיב. יש לפתוח את services.msc ולהפעיל מחדש את שירות ה-API של SDRplay, או להפעיל מחדש את המחשב."),
    "NO_DEVICE": (
        "No free SDRplay device was found. Check the USB cable, close other SDR programs (SDRuno, SDRconnect), wait a few seconds and try again.",
        "לא נמצא מכשיר SDRplay פנוי. יש לבדוק את כבל ה-USB, לסגור תוכנות SDR אחרות (SDRuno, SDRconnect), לחכות כמה שניות ולנסות שוב."),
    "DEVICE_NOT_FOUND": (
        "The chosen device {serial} is not available. Connect it, or close the program that uses it. Another device is not used in its place.",
        "המכשיר שנבחר, {serial}, אינו זמין. יש לחבר אותו או לסגור את התוכנה שמשתמשת בו. מכשיר אחר לא יופעל במקומו."),
    "DEVICE_NOT_READY": (
        "The device is connected but not ready yet. Wait ten seconds and try again. If this continues, connect it again.",
        "המכשיר מחובר אבל עדיין לא מוכן. יש לחכות עשר שניות ולנסות שוב. אם זה נמשך, יש לנתק ולחבר אותו מחדש."),
    "DEVICE_UNSUPPORTED": (
        "The connected device is an {model}. This version supports the RSP1B, and the RSP1A without a test.",
        "המכשיר המחובר הוא {model}. הגרסה הזו תומכת ב-RSP1B, וגם ב-RSP1A אך ללא בדיקה."),
    "DEVICE_BUSY": (
        "The device could not be reserved. Another program probably uses it. Close SDRuno and SDRconnect and try again.",
        "לא ניתן היה לתפוס את המכשיר. כנראה תוכנה אחרת משתמשת בו. יש לסגור את SDRuno ואת SDRconnect ולנסות שוב."),
    "INIT_FAILED": (
        "The receiver could not be started. Disconnect the USB cable, wait ten seconds, connect it again and retry.",
        "הפעלת המקלט נכשלה. יש לנתק את כבל ה-USB, לחכות עשר שניות, לחבר מחדש ולנסות שוב."),
    "DEVICE_FAILURE": (
        "The SDRplay API reported an error. Try again. If this continues, restart the SDRplay API service.",
        "ה-API של SDRplay דיווח על שגיאה. יש לנסות שוב. אם זה נמשך, יש להפעיל מחדש את השירות של SDRplay."),
    "DEVICE_LOST": (
        "The connection to the receiver was lost {device}. Nothing is measured now. The program keeps looking for the same device.",
        "החיבור למקלט אבד {device}. כרגע לא נמדד דבר. התוכנה ממשיכה לחפש את אותו מכשיר."),
    "RECONNECTED": ("The receiver is connected again and measures. Attempts: {attempts}.", "המקלט מחובר שוב ומודד. מספר ניסיונות: {attempts}."),
    "UPDATE_FAILED": ("The receiver refused the change. The earlier setting is still in use.", "המקלט דחה את השינוי. ההגדרה הקודמת עדיין בתוקף."),
    "BAD_SETTING": ("A setting is not possible: {setting} = {value}.", "הגדרה לא אפשרית: {setting} = {value}."),
    "SETTINGS_ADJUSTED": ("Some settings were changed to values that the receiver accepts: {settings}.", "חלק מההגדרות שונו לערכים שהמקלט מקבל: {settings}."),
    "OVERLOAD": (
        "The input is overloaded, so the levels are wrong. Reduce the gain (higher LNA state or more IF gain reduction).",
        "הכניסה בעומס יתר, ולכן העוצמות שגויות. יש להקטין את ההגבר (מצב LNA גבוה יותר או הנחתת IF גדולה יותר)."),
    "OVERLOAD_ENDED": ("The overload has ended.", "עומס היתר הסתיים."),
    "BUFFER_OVERFLOW": (
        "{samples} samples were dropped, because the computer was too slow. Choose a lower sample rate or close other programs.",
        "{samples} דגימות נזרקו, כי המחשב לא עמד בקצב. יש לבחור קצב דגימה נמוך יותר או לסגור תוכנות אחרות."),
    "CALLBACK_FAILED": ("An internal error in receiving samples: {detail}.", "שגיאה פנימית בקבלת הדגימות: {detail}."),
    "ANALYSIS_FAILED": ("An internal error in the analysis. Details are in the log file.", "שגיאה פנימית בעיבוד. הפרטים בקובץ היומן."),
    "ENGINE_LOST": (
        "The measurement engine stopped unexpectedly. The window is not affected. Press Start to run it again.",
        "מנוע המדידה נעצר באופן לא צפוי. החלון לא נפגע. יש ללחוץ על התחל כדי להפעיל אותו שוב."),
    "RECORDING_SAVED": ("The recording was saved: {path}. Spectra: {frames}, left out: {left_out}.", "ההקלטה נשמרה: {path}. ספקטרומים: {frames}, הושמטו: {left_out}."),
    "RECORDING_FAILED": ("The recording failed or reached its size limit: {path}.", "ההקלטה נכשלה או הגיעה למגבלת הגודל: {path}."),
    "REPLAY_FILE": ("The file cannot be replayed: {path}.", "אי אפשר לנגן את הקובץ: {path}."),
    "REPLAY_END": ("The recording has ended.", "ההקלטה הסתיימה."),
}  # fmt: skip


def explain(n: Notification, language: str = "en") -> str:
    english, hebrew = MESSAGES.get(n.code, (n.code, n.code))
    template = hebrew if language == "he" else english
    values = {k: f"{_LRI}{v}{_PDI}" if language == "he" and v != "" else v for k, v in n.params.items()}

    class Missing(dict):
        def __missing__(self, key):
            return "?"

    return template.format_map(Missing(values)).replace("  ", " ").replace(" .", ".")
